import json
import re
from datetime import datetime
from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func
from app.core.i18n import ApiError, get_lang
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.core.access import accessible_tests_query
from app.models.models import Test, Question, Answer, User, TestShare, TestResult
from app.schemas.schemas import (
    TestSummary,
    TestDetail,
    TestUpdateRequest,
    QuestionOut,
    QuestionBase,
    AnswerOut,
    ShareCreateRequest,
    ShareOut,
    SharedResultOut,
)
from app.modules.history_settings.router import log_history
from app.modules.test_editor.docx_export import build_test_docx

router = APIRouter(prefix="/tests", tags=["Менің тесттерім және Тест редакторы"])


def _to_test_detail(test: Test) -> TestDetail:
    return TestDetail(
        test_id=test.test_id,
        material_id=test.material_id,
        material_name=test.material.file_name if test.material else None,
        title=test.title,
        difficulty=test.difficulty,
        language=test.language,
        question_count=test.question_count,
        time_limit_min=test.time_limit_min,
        created_at=test.created_at,
        topic=test.topic or "",
        questions=[
            QuestionOut(
                question_id=q.question_id,
                test_id=q.test_id,
                question_text=q.question_text,
                question_type=q.question_type,
                order_no=q.order_no,
                points=q.points,
                source_fragment=q.source_fragment or "",
                source_page=q.source_page or "",
                topic=q.topic or "",
                bloom_level=q.bloom_level or "",
                key_terms=q.key_terms or "",
                explanation=q.explanation or "",
                answers=[AnswerOut.model_validate(a) for a in q.answers],
            )
            for q in test.questions
        ],
    )


def _validate_questions(questions, lang: str) -> None:
    """Редактордан келген тестті сақтар алдында тексеру (жергілікті тілде түсінікті қате)."""
    if not questions:
        raise ApiError(422, "test_empty", lang)
    for n, q in enumerate(questions, start=1):
        if not q.question_text.strip():
            raise ApiError(422, "question_text_empty", lang, n=n)
        answers = [a for a in q.answers if a.answer_text.strip()]
        correct = sum(1 for a in answers if a.is_correct)
        if q.question_type == "open":
            if not answers or correct < 1:
                raise ApiError(422, "question_need_correct", lang, n=n)
            continue
        if len(answers) < 2:
            raise ApiError(422, "question_need_options", lang, n=n)
        if correct < 1:
            raise ApiError(422, "question_need_correct", lang, n=n)
        if q.question_type in ("single", "true_false") and correct != 1:
            raise ApiError(422, "question_single_one_correct", lang, n=n)


def _owned_test(db: Session, test_id: int, user: User, request: Request) -> Test:
    test = db.query(Test).filter(Test.test_id == test_id, Test.user_id == user.user_id).first()
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))
    return test


@router.get("", response_model=List[TestSummary])
def list_tests(
    scope: Literal["own", "shared", "all"] = "own",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """scope=own — өзі құрған тесттер (Менің тесттерім);
    scope=shared — басқалар бөліскен тесттер; scope=all — тапсыруға болатынның бәрі (Тестілеу)."""
    if scope == "own":
        query = db.query(Test).filter(Test.user_id == current_user.user_id)
    elif scope == "shared":
        shared_ids = db.query(TestShare.test_id).filter(TestShare.user_id == current_user.user_id)
        query = db.query(Test).filter(Test.test_id.in_(shared_ids), Test.user_id != current_user.user_id)
    else:
        query = accessible_tests_query(db, current_user)
    rows = query.order_by(Test.created_at.desc()).all()

    own_ids = [t.test_id for t in rows if t.user_id == current_user.user_id]
    share_counts = dict(
        db.query(TestShare.test_id, func.count(TestShare.share_id))
        .filter(TestShare.test_id.in_(own_ids))
        .group_by(TestShare.test_id)
        .all()
    ) if own_ids else {}

    return [
        TestSummary(
            test_id=t.test_id,
            material_id=t.material_id,
            material_name=t.material.file_name if t.material else None,
            title=t.title,
            difficulty=t.difficulty,
            language=t.language,
            question_count=t.question_count,
            time_limit_min=t.time_limit_min,
            created_at=t.created_at,
            is_owner=t.user_id == current_user.user_id,
            owner_name=t.user.full_name if t.user_id != current_user.user_id else None,
            owner_email=t.user.email if t.user_id != current_user.user_id else None,
            share_count=share_counts.get(t.test_id, 0),
        )
        for t in rows
    ]


# ---------- Экспорт / импорт ----------
EXPORT_FORMAT = "edutest.test"
EXPORT_VERSION = 1
MAX_IMPORT_BYTES = 2 * 1024 * 1024
MAX_IMPORT_QUESTIONS = 300


class _ImportedTest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    topic: Optional[str] = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    language: Literal["kk", "ru", "en"] = "kk"
    time_limit_min: int = Field(15, ge=1, le=180)
    questions: List[QuestionBase] = Field(..., max_length=MAX_IMPORT_QUESTIONS)


def _export_payload(test: Test) -> dict:
    return {
        "format": EXPORT_FORMAT,
        "version": EXPORT_VERSION,
        "exported_at": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "test": {
            "title": test.title,
            "topic": test.topic or "",
            "difficulty": test.difficulty,
            "language": test.language,
            "time_limit_min": test.time_limit_min,
            "questions": [
                {
                    "question_text": q.question_text,
                    "question_type": q.question_type,
                    "points": q.points,
                    "source_fragment": q.source_fragment or "",
                    "source_page": q.source_page or "",
                    "topic": q.topic or "",
                    "bloom_level": q.bloom_level or "",
                    "key_terms": q.key_terms or "",
                    "explanation": q.explanation or "",
                    "answers": [{"answer_text": a.answer_text, "is_correct": a.is_correct} for a in q.answers],
                }
                for q in test.questions
            ],
        },
    }


def _export_filename(title: str) -> str:
    slug = re.sub(r"[^\w\-]+", "_", title, flags=re.UNICODE).strip("_")[:60] or "test"
    return f"{slug}.edutest.json"


@router.get("/{test_id}/export")
def export_test(
    test_id: int,
    request: Request,
    format: Literal["docx", "json"] = "docx",
    answers: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Тестті жүктеу. Тек иесіне рұқсат.

    format=docx — Word құжаты (answers=true болса, соңында жауап кілті); format=json — импортқа арналған файл."""
    test = _owned_test(db, test_id, current_user, request)
    from urllib.parse import quote

    base = _export_filename(test.title).removesuffix(".edutest.json")
    log_history(db, current_user.user_id, "history.test_exported", {"title": test.title})
    if format == "json":
        filename = f"{base}.edutest.json"
        return JSONResponse(
            content=_export_payload(test),
            headers={"Content-Disposition": f"attachment; filename=\"test.edutest.json\"; filename*=UTF-8''{quote(filename)}"},
        )
    content = build_test_docx(test, get_lang(request), with_answers=answers)
    filename = f"{base}{'_kilt' if answers else ''}.docx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=\"test.docx\"; filename*=UTF-8''{quote(filename)}"},
    )


@router.post("/import", response_model=TestDetail, status_code=status.HTTP_201_CREATED)
async def import_test(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Экспортталған JSON файлынан жаңа тест құру (импорттаушы — жаңа тесттің иесі)."""
    lang = get_lang(request)
    raw = await file.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise ApiError(413, "import_too_large", lang)
    try:
        data = json.loads(raw.decode("utf-8-sig"))
        if isinstance(data, dict) and "test" in data:
            if data.get("format") not in (None, EXPORT_FORMAT):
                raise ValueError("format")
            data = data["test"]
        parsed = _ImportedTest.model_validate(data)
    except (ValueError, ValidationError, UnicodeDecodeError):
        raise ApiError(422, "import_invalid_file", lang)
    _validate_questions(parsed.questions, lang)

    test = Test(
        user_id=current_user.user_id,
        material_id=None,
        title=parsed.title.strip()[:200],
        topic=(parsed.topic or "")[:200],
        difficulty=parsed.difficulty,
        language=parsed.language,
        time_limit_min=parsed.time_limit_min,
        question_count=len(parsed.questions),
    )
    db.add(test)
    db.flush()
    for idx, q in enumerate(parsed.questions, start=1):
        new_q = Question(
            test_id=test.test_id,
            question_text=q.question_text.strip(),
            question_type=q.question_type,
            order_no=idx,
            points=min(100, max(1, q.points)),
            source_fragment=q.source_fragment or "",
            source_page=(q.source_page or "")[:40],
            topic=(q.topic or "")[:200],
            bloom_level=(q.bloom_level or "")[:20],
            key_terms=q.key_terms or "",
            explanation=q.explanation or "",
        )
        db.add(new_q)
        db.flush()
        for a in q.answers:
            if a.answer_text.strip():
                db.add(Answer(question_id=new_q.question_id, answer_text=a.answer_text.strip(), is_correct=a.is_correct))
    db.commit()
    db.refresh(test)
    log_history(db, current_user.user_id, "history.test_imported", {"title": test.title, "count": test.question_count})
    return _to_test_detail(test)


# ---------- Бөлісу (қолжетімділік) ----------
def _share_out(share: TestShare) -> ShareOut:
    return ShareOut(
        share_id=share.share_id,
        user_id=share.user_id,
        full_name=share.user.full_name,
        email=share.user.email,
        created_at=share.created_at,
    )


@router.get("/{test_id}/shares", response_model=List[ShareOut])
def list_shares(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = _owned_test(db, test_id, current_user, request)
    shares = db.query(TestShare).filter(TestShare.test_id == test.test_id).order_by(TestShare.created_at).all()
    return [_share_out(s) for s in shares]


@router.post("/{test_id}/shares", response_model=ShareOut, status_code=status.HTTP_201_CREATED)
def create_share(
    test_id: int,
    payload: ShareCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Тестті тіркелген пайдаланушыға email арқылы ашу: ол тестті «Тестілеу» бөлімінде көріп, тапсыра алады."""
    lang = get_lang(request)
    test = _owned_test(db, test_id, current_user, request)
    email = payload.email.strip().lower()
    target = db.query(User).filter(func.lower(User.email) == email).first()
    if not target:
        raise ApiError(404, "share_user_not_found", lang)
    if target.user_id == current_user.user_id:
        raise ApiError(400, "share_self", lang)
    exists = db.query(TestShare).filter(TestShare.test_id == test.test_id, TestShare.user_id == target.user_id).first()
    if exists:
        raise ApiError(409, "share_exists", lang)
    share = TestShare(test_id=test.test_id, user_id=target.user_id, shared_by=current_user.user_id)
    db.add(share)
    db.commit()
    db.refresh(share)
    log_history(db, current_user.user_id, "history.test_shared", {"title": test.title, "email": target.email})
    log_history(db, target.user_id, "history.test_received", {"title": test.title, "email": current_user.email})
    return _share_out(share)


@router.delete("/{test_id}/shares/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_share(
    test_id: int,
    user_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Иесі қолжетімділікті жабады; ал алушы өзін тізімнен шығара алады (user_id = өз id-і)."""
    lang = get_lang(request)
    test = db.query(Test).filter(Test.test_id == test_id).first()
    is_owner = bool(test) and test.user_id == current_user.user_id
    if not test or (not is_owner and user_id != current_user.user_id):
        raise ApiError(404, "test_not_found", lang)
    share = db.query(TestShare).filter(TestShare.test_id == test_id, TestShare.user_id == user_id).first()
    if not share:
        raise ApiError(404, "share_not_found", lang)
    email = share.user.email
    db.delete(share)
    db.commit()
    log_history(db, current_user.user_id, "history.test_unshared", {"title": test.title, "email": email})
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{test_id}/participants", response_model=List[SharedResultOut])
def list_participant_results(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Иесіне: тестті тапсырған барлық пайдаланушылардың нәтижелері (жаңасы бірінші)."""
    test = _owned_test(db, test_id, current_user, request)
    rows = (
        db.query(TestResult, User)
        .join(User, User.user_id == TestResult.user_id)
        .filter(TestResult.test_id == test.test_id)
        .order_by(TestResult.finished_at.desc())
        .all()
    )
    return [
        SharedResultOut(
            result_id=r.result_id,
            user_id=u.user_id,
            full_name=u.full_name,
            email=u.email,
            score=r.score,
            max_score=r.max_score,
            percent=float(r.percent),
            duration_sec=r.duration_sec,
            finished_at=r.finished_at,
        )
        for r, u in rows
    ]


@router.get("/{test_id}", response_model=TestDetail)
def get_test_detail(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = db.query(Test).filter(Test.test_id == test_id, Test.user_id == current_user.user_id).first()
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))
    return _to_test_detail(test)


@router.put("/{test_id}", response_model=TestDetail)
def update_test(
    test_id: int,
    request: Request,
    payload: TestUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = db.query(Test).filter(Test.test_id == test_id, Test.user_id == current_user.user_id).first()
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))

    if payload.title is not None:
        test.title = payload.title.strip()
    if payload.difficulty is not None:
        test.difficulty = payload.difficulty
    if payload.time_limit_min is not None:
        test.time_limit_min = payload.time_limit_min

    if payload.questions is not None:
        _validate_questions(payload.questions, get_lang(request))
        existing = {q.question_id: q for q in test.questions}
        keep_ids = {q.question_id for q in payload.questions if q.question_id in existing}
        # Нәтиже тарихы (user_answers) жоғалмауы үшін бар сұрақтар орнында жаңартылады, тек алынып тасталғандары өшіріледі
        for qid, old_q in existing.items():
            if qid not in keep_ids:
                db.delete(old_q)
        db.flush()

        for idx, q_in in enumerate(payload.questions, start=1):
            target = existing.get(q_in.question_id) if q_in.question_id in keep_ids else None
            if target is None:
                target = Question(test_id=test.test_id)
                db.add(target)
            target.question_text = q_in.question_text.strip()
            target.question_type = q_in.question_type
            target.order_no = idx
            target.points = max(1, q_in.points)
            target.source_fragment = q_in.source_fragment or ""
            target.source_page = q_in.source_page or ""
            target.topic = q_in.topic or ""
            target.bloom_level = q_in.bloom_level or ""
            target.key_terms = q_in.key_terms or ""
            target.explanation = q_in.explanation or ""
            db.flush()

            new_pairs = [(a.answer_text.strip(), a.is_correct) for a in q_in.answers if a.answer_text.strip()]
            old_pairs = [(a.answer_text, a.is_correct) for a in target.answers]
            if new_pairs != old_pairs:
                for a in list(target.answers):
                    db.delete(a)
                db.flush()
                for text, ok in new_pairs:
                    db.add(Answer(question_id=target.question_id, answer_text=text, is_correct=ok))
        test.question_count = len(payload.questions)

    db.commit()
    db.refresh(test)
    log_history(db, current_user.user_id, "history.test_edited", {"title": test.title, "count": test.question_count})
    return _to_test_detail(test)


@router.post("/{test_id}/duplicate", response_model=TestDetail, status_code=status.HTTP_201_CREATED)
def duplicate_test(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orig = db.query(Test).filter(Test.test_id == test_id, Test.user_id == current_user.user_id).first()
    if not orig:
        raise ApiError(404, "test_not_found", get_lang(request))

    copy_test = Test(
        user_id=current_user.user_id,
        material_id=orig.material_id,
        title=f"{orig.title} ({ {'kk': 'көшірме', 'ru': 'копия', 'en': 'copy'}[get_lang(request)] })"[:200],
        topic=orig.topic,
        difficulty=orig.difficulty,
        language=orig.language,
        question_count=orig.question_count,
        time_limit_min=orig.time_limit_min,
    )
    db.add(copy_test)
    db.flush()

    for q in orig.questions:
        new_q = Question(
            test_id=copy_test.test_id,
            question_text=q.question_text,
            question_type=q.question_type,
            order_no=q.order_no,
            points=q.points,
            source_fragment=q.source_fragment,
            source_page=q.source_page,
            topic=q.topic,
            bloom_level=q.bloom_level,
            key_terms=q.key_terms,
            explanation=q.explanation,
        )
        db.add(new_q)
        db.flush()
        for a in q.answers:
            db.add(Answer(question_id=new_q.question_id, answer_text=a.answer_text, is_correct=a.is_correct))

    db.commit()
    db.refresh(copy_test)
    log_history(db, current_user.user_id, "history.test_duplicated", {"title": copy_test.title})
    return _to_test_detail(copy_test)


@router.delete("/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_test(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = db.query(Test).filter(Test.test_id == test_id, Test.user_id == current_user.user_id).first()
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))
    title = test.title
    db.delete(test)
    db.commit()
    log_history(db, current_user.user_id, "history.test_deleted", {"title": title})
