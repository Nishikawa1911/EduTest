from decimal import Decimal
from fastapi import APIRouter, Depends, Request
from app.core.i18n import ApiError, get_lang
from app.modules.testing.scoring import evaluate_open
from app.modules.results.router import build_result_detail
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.access import get_accessible_test
from app.core.security import get_current_user
from app.models.models import Test, TestResult, UserAnswer, User
from app.schemas.schemas import (
    TestForStudent,
    QuestionForStudent,
    AnswerForStudent,
    SubmitTestRequest,
    TestResultDetail,
    QuestionResultDetail,
)
from app.modules.history_settings.router import log_history

router = APIRouter(prefix="/testing", tags=["Тестілеу"])


@router.get("/{test_id}", response_model=TestForStudent)
def start_test(
    test_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = get_accessible_test(db, test_id, current_user)
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))

    return TestForStudent(
        test_id=test.test_id,
        material_id=test.material_id,
        material_name=test.material.file_name if test.material else None,
        title=test.title,
        difficulty=test.difficulty,
        language=test.language,
        question_count=len(test.questions),
        time_limit_min=test.time_limit_min,
        created_at=test.created_at,
        questions=[
            QuestionForStudent(
                question_id=q.question_id,
                question_text=q.question_text,
                question_type=q.question_type,
                order_no=q.order_no,
                points=q.points,
                answers=[AnswerForStudent.model_validate(a) for a in q.answers],
            )
            for q in test.questions
        ],
    )


@router.post("/{test_id}/submit", response_model=TestResultDetail)
def submit_test(
    test_id: int,
    payload: SubmitTestRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    test = get_accessible_test(db, test_id, current_user)
    if not test:
        raise ApiError(404, "test_not_found", get_lang(request))

    answers_map = {item.question_id: item for item in payload.answers}

    total_score = 0
    max_score = 0
    correct_count = 0
    wrong_count = 0

    result = TestResult(
        user_id=current_user.user_id,
        test_id=test.test_id,
        score=0,
        max_score=0,
        percent=Decimal("0.00"),
        duration_sec=payload.duration_sec,
        ai_recommendation="",
    )
    db.add(result)
    db.flush()

    for q in test.questions:
        max_score += q.points
        submitted = answers_map.get(q.question_id)
        selected_ids = submitted.selected_answer_ids if submitted else []
        open_text = (submitted.open_text or "").strip() if submitted else ""

        correct_answers = [a for a in q.answers if a.is_correct]
        correct_ids = {a.answer_id for a in correct_answers}
        correct_text = ", ".join(a.answer_text for a in correct_answers) or "—"

        earned = 0
        is_q_correct = False
        user_answer_text = ""

        if q.question_type in ("single", "true_false"):
            chosen_id = selected_ids[0] if selected_ids else None
            chosen_obj = next((a for a in q.answers if a.answer_id == chosen_id), None)
            if chosen_obj:
                user_answer_text = chosen_obj.answer_text
                if chosen_obj.answer_id in correct_ids:
                    is_q_correct = True
                    earned = q.points
            db.add(
                UserAnswer(
                    result_id=result.result_id,
                    question_id=q.question_id,
                    answer_id=chosen_id,
                    is_correct=is_q_correct,
                    earned_points=earned,
                )
            )

        elif q.question_type == "multiple":
            chosen_set = set(selected_ids)
            chosen_objs = [a for a in q.answers if a.answer_id in chosen_set]
            if chosen_objs:
                user_answer_text = ", ".join(a.answer_text for a in chosen_objs)
            if chosen_set == correct_ids and len(correct_ids) > 0:
                is_q_correct = True
                earned = q.points
            elif chosen_set and correct_ids:
                # Ішінара ұпай: дұрыс таңдалғандар − қате таңдалғандар (теріс болмайды)
                net = len(chosen_set & correct_ids) - len(chosen_set - correct_ids)
                earned = max(0, round(q.points * net / len(correct_ids)))
                is_q_correct = False

            if chosen_objs:
                for obj in chosen_objs:
                    db.add(
                        UserAnswer(
                            result_id=result.result_id,
                            question_id=q.question_id,
                            answer_id=obj.answer_id,
                            is_correct=obj.answer_id in correct_ids,
                            earned_points=earned if obj == chosen_objs[0] else 0,
                        )
                    )
            else:
                db.add(
                    UserAnswer(
                        result_id=result.result_id,
                        question_id=q.question_id,
                        answer_id=None,
                        is_correct=False,
                        earned_points=0,
                    )
                )

        else:  # open
            user_answer_text = open_text
            ref_text = correct_answers[0].answer_text if correct_answers else ""
            is_q_correct, earned, sim = evaluate_open(open_text, ref_text, q.key_terms or "", q.points)
            db.add(
                UserAnswer(
                    result_id=result.result_id,
                    question_id=q.question_id,
                    answer_id=None,
                    open_text=open_text,
                    similarity=sim,
                    is_correct=is_q_correct,
                    earned_points=earned,
                )
            )

        total_score += earned
        if is_q_correct:
            correct_count += 1
        else:
            wrong_count += 1

    percent = round((total_score / max_score) * 100, 2) if max_score > 0 else 0.0

    result.score = total_score
    result.max_score = max_score
    result.percent = Decimal(str(percent))
    db.commit()
    db.refresh(result)

    log_history(
        db,
        current_user.user_id,
        "history.test_finished",
        {"title": test.title, "percent": percent, "score": total_score, "max": max_score},
    )

    return build_result_detail(result, get_lang(request))
