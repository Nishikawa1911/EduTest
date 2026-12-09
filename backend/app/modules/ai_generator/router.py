"""AI тест генераторы: фондық тапсырма (job) + нақты прогресс + тақырыптар + бір сұрақты қайта генерациялау."""
import asyncio
import logging
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, get_db
from app.core.i18n import ApiError, get_lang, msg
from app.core.security import get_current_user
from app.models.models import Answer, GenerationJob, Material, Question, Test, User
from app.modules.ai_generator.analysis import build_analysis, find_topic_sentences
from app.modules.ai_generator.service import (
    GenerationError, generate_questions, regenerate_single_question,
)
from app.modules.history_settings.router import log_history
from app.schemas.schemas import (
    AnswerOut, GenerateTestRequest, GenerationJobOut, QuestionOut, RegenerateQuestionRequest,
)

router = APIRouter(prefix="/ai-generator", tags=["AI тест генераторы"])
log = logging.getLogger("edutest.ai")
_TASKS: set = set()   # create_task сілтемелерін сақтау (GC болмауы үшін)


def _own_material(db: Session, material_id: int, user: User, lang: str) -> Material:
    m = db.query(Material).filter(Material.material_id == material_id, Material.user_id == user.user_id).first()
    if not m:
        raise ApiError(404, "material_not_found", lang)
    return m


@router.get("/topics/{material_id}")
def material_topics(material_id: int, request: Request, current_user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    """Материалдан табылған тақырыптар (чип ретінде көрсетіледі) және материал тілі."""
    lang = get_lang(request)
    m = _own_material(db, material_id, current_user, lang)
    an = build_analysis(m.extracted_text or "")
    return {"topics": an.topics, "material_language": an.language, "sentences": len(an.sentences)}


def _set(db: Session, job_id: str, **fields):
    db.query(GenerationJob).filter(GenerationJob.job_id == job_id).update(
        {**fields, "updated_at": datetime.utcnow()}
    )
    db.commit()


async def _run_job(job_id: str, user_id: int, payload: dict):
    """Фондық генерация: әр кезең прогресті базаға жазады."""
    db = SessionLocal()
    try:
        def progress(stage: int, pct: int):
            _set(db, job_id, status="running", stage=stage, progress=min(pct, 99))

        _set(db, job_id, status="running", stage=1, progress=5)
        material = db.query(Material).filter(Material.material_id == payload["material_id"],
                                             Material.user_id == user_id).first()
        result = await generate_questions(
            text=material.extracted_text or "", topic=payload["topic"], question_count=payload["question_count"],
            difficulty=payload["difficulty"], language=payload["language"],
            question_types=payload["question_types"], progress=progress,
        )
        _set(db, job_id, stage=5, progress=96)
        base = material.file_name.rsplit(".", 1)[0]
        title = (payload["title"] or "").strip() or (payload["topic"].strip() or base)
        test = Test(user_id=user_id, material_id=material.material_id, title=title[:200],
                    difficulty=payload["difficulty"], language=payload["language"],
                    question_count=len(result.questions), time_limit_min=payload["time_limit_min"],
                    topic=payload["topic"][:200])
        db.add(test)
        db.flush()
        for qd in result.questions:
            q = Question(test_id=test.test_id, question_text=qd["question_text"], question_type=qd["question_type"],
                         order_no=qd["order_no"], points=qd["points"], source_fragment=qd["source_fragment"],
                         source_page=qd.get("source_page", ""), topic=qd.get("topic", ""),
                         bloom_level=qd.get("bloom_level", ""), key_terms=qd.get("key_terms", ""),
                         explanation=qd.get("explanation", ""))
            db.add(q)
            db.flush()
            for a in qd["answers"]:
                db.add(Answer(question_id=q.question_id, answer_text=a["answer_text"], is_correct=a["is_correct"]))
        db.commit()
        log_history(db, user_id, "history.ai_generated",
                    {"title": test.title, "count": len(result.questions), "mode": result.mode})
        _set(db, job_id, status="done", stage=5, progress=100, test_id=test.test_id,
             warning_code=",".join(result.warnings) or None)
    except GenerationError as exc:
        db.rollback()
        _set(db, job_id, status="failed", error_code=exc.code, progress=100)
    except Exception:
        db.rollback()
        log.exception("generation job failed")
        _set(db, job_id, status="failed", error_code="generation_failed", progress=100)
    finally:
        db.close()


@router.post("/generate", response_model=GenerationJobOut, status_code=status.HTTP_202_ACCEPTED)
async def start_generation(payload: GenerateTestRequest, request: Request,
                           current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lang = get_lang(request)
    material = _own_material(db, payload.material_id, current_user, lang)
    topic = (payload.topic or "").strip()
    # тез алдын ала тексеру: тақырып материалда жоқ болса — бірден нақты қате
    an = build_analysis(material.extracted_text or "")
    if len(an.sentences) < 3:
        raise ApiError(422, "material_too_short", lang)
    if topic and len(find_topic_sentences(an, topic)) < 2:
        raise ApiError(422, "topic_not_found", lang)

    job_id = str(uuid.uuid4())
    db.add(GenerationJob(job_id=job_id, user_id=current_user.user_id, status="queued", stage=1, progress=0))
    db.commit()
    data = payload.model_dump()
    data["topic"] = topic
    task = asyncio.create_task(_run_job(job_id, current_user.user_id, data))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return GenerationJobOut(job_id=job_id, status="queued", stage=1, progress=0)


@router.get("/jobs/{job_id}", response_model=GenerationJobOut)
def job_status(job_id: str, request: Request, current_user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    lang = get_lang(request)
    job = db.query(GenerationJob).filter(GenerationJob.job_id == job_id,
                                         GenerationJob.user_id == current_user.user_id).first()
    if not job:
        raise ApiError(404, "job_not_found", lang)
    # Сервер қайта қосылса/процесс құласа «running» күйінде қалған тапсырма мәңгі күтпеуі үшін
    if job.status in ("queued", "running") and (datetime.utcnow() - job.updated_at).total_seconds() > 300:
        job.status, job.error_code, job.progress = "failed", "generation_failed", 100
        db.commit()
    warnings = [{"code": c, "message": msg(c, lang)} for c in (job.warning_code or "").split(",") if c]
    return GenerationJobOut(
        job_id=job.job_id, status=job.status, stage=job.stage, progress=job.progress, test_id=job.test_id,
        error_code=job.error_code, error_message=msg(job.error_code, lang) if job.error_code else None,
        warnings=warnings,
    )


@router.post("/tests/{test_id}/regenerate-question", response_model=dict)
async def regenerate_question(test_id: int, payload: RegenerateQuestionRequest, request: Request,
                              current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Редакторда: ТЕК бір сұрақты қайта генерациялайды (қалғаны өзгермейді). Нәтиже сақталмайды — редактор өзі сақтайды."""
    lang = get_lang(request)
    test = db.query(Test).filter(Test.test_id == test_id, Test.user_id == current_user.user_id).first()
    if not test:
        raise ApiError(404, "test_not_found", lang)
    material = db.query(Material).filter(Material.material_id == test.material_id).first() if test.material_id else None
    if not material:
        raise ApiError(404, "material_not_found", lang)
    try:
        q = await regenerate_single_question(material.extracted_text or "", test.topic or "", test.difficulty,
                                             test.language, payload.question_type, payload.avoid_texts)
    except GenerationError as exc:
        raise ApiError(422, exc.code, lang)
    q.pop("order_no", None)
    return {k: v for k, v in q.items() if not k.startswith("_")}
