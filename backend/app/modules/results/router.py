from fastapi import APIRouter, Depends, Request
from app.core.i18n import ApiError, get_lang
from app.modules.results.recommend import build_recommendation
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import TestResult, UserAnswer, User
from app.schemas.schemas import (
    StatisticsResponse,
    TestResultSummary,
    TestResultDetail,
    QuestionResultDetail,
    TopicStat,
)

router = APIRouter(prefix="/results", tags=["Нәтижелер және статистика"])


@router.get("", response_model=StatisticsResponse)
def get_results_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(TestResult)
        .filter(TestResult.user_id == current_user.user_id)
        .order_by(TestResult.finished_at.desc())
        .all()
    )

    if not rows:
        return StatisticsResponse(
            completed_tests=0,
            average_percent=0.0,
            highest_percent=0.0,
            results_history=[],
        )

    percents = [float(r.percent) for r in rows]
    return StatisticsResponse(
        completed_tests=len(rows),
        average_percent=round(sum(percents) / len(percents), 1),
        highest_percent=round(max(percents), 1),
        results_history=[
            TestResultSummary(
                result_id=r.result_id,
                test_id=r.test_id,
                test_title=r.test.title if r.test else "—",
                score=r.score,
                max_score=r.max_score,
                percent=float(r.percent),
                duration_sec=r.duration_sec,
                finished_at=r.finished_at,
            )
            for r in rows
        ],
    )


def build_result_detail(result: TestResult, lang: str) -> TestResultDetail:
    """Нәтиже мәліметі: тіл бойынша ұсыныс, әлсіз тақырыптар және тақырып статистикасы."""
    test = result.test
    ua_by_q: dict[int, list[UserAnswer]] = {}
    for ua in result.user_answers:
        ua_by_q.setdefault(ua.question_id, []).append(ua)

    correct_count = 0
    wrong_count = 0
    details: list[QuestionResultDetail] = []
    stats: dict[str, list[int]] = {}

    for q in test.questions:
        uas = ua_by_q.get(q.question_id, [])
        correct_answers = [a for a in q.answers if a.is_correct]
        correct_text = ", ".join(a.answer_text for a in correct_answers) or "—"
        sim = None

        if q.question_type == "open":
            usr_txt = (uas[0].open_text if uas and uas[0].open_text else "")
            is_q_ok = bool(uas and uas[0].is_correct)
            earned = uas[0].earned_points if uas else 0
            sim = float(uas[0].similarity) if uas and uas[0].similarity is not None else None
        else:
            usr_txt = ", ".join(ua.answer.answer_text for ua in uas if ua.answer)
            earned = sum(ua.earned_points for ua in uas)
            is_q_ok = earned >= q.points and len(uas) > 0

        if is_q_ok:
            correct_count += 1
        else:
            wrong_count += 1
        topic = (q.topic or "").strip() or "—"
        st = stats.setdefault(topic, [0, 0])
        st[1] += 1
        st[0] += 1 if is_q_ok else 0

        details.append(QuestionResultDetail(
            question_id=q.question_id, order_no=q.order_no, question_text=q.question_text,
            question_type=q.question_type, points=q.points, earned_points=earned, is_correct=is_q_ok,
            user_answer_text=usr_txt, correct_answer_text=correct_text, explanation=q.explanation or "",
            source_fragment=q.source_fragment or "", source_page=q.source_page or "", topic=q.topic or "",
            bloom_level=q.bloom_level or "", similarity=sim,
        ))

    weak = [t for t, (c, n) in stats.items() if t != "—" and c < n]
    weak.sort(key=lambda t: stats[t][0] / stats[t][1])
    percent = float(result.percent)
    rec = build_recommendation(lang, test.title, percent, wrong_count, weak)
    return TestResultDetail(
        result_id=result.result_id, test_id=result.test_id, test_title=test.title, score=result.score,
        max_score=result.max_score, percent=percent, duration_sec=result.duration_sec,
        finished_at=result.finished_at, correct_count=correct_count, wrong_count=wrong_count,
        ai_recommendation=rec, weak_topics=weak[:5],
        topic_stats=[TopicStat(topic=t, correct=c, total=n) for t, (c, n) in stats.items() if t != "—"],
        question_details=details,
    )


@router.get("/{result_id}", response_model=TestResultDetail)
def get_result_detail(
    result_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lang = get_lang(request)
    result = (
        db.query(TestResult)
        .filter(TestResult.result_id == result_id, TestResult.user_id == current_user.user_id)
        .first()
    )
    if not result:
        raise ApiError(404, "result_not_found", lang)
    return build_result_detail(result, lang)
