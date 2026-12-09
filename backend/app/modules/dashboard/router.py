from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Test, Material, TestResult, History
from app.schemas.schemas import DashboardResponse, TestSummary, HistoryItemOut

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_tests = db.query(func.count(Test.test_id)).filter(Test.user_id == current_user.user_id).scalar() or 0
    total_materials = db.query(func.count(Material.material_id)).filter(Material.user_id == current_user.user_id).scalar() or 0
    completed_tests = db.query(func.count(TestResult.result_id)).filter(TestResult.user_id == current_user.user_id).scalar() or 0
    avg_pct = db.query(func.avg(TestResult.percent)).filter(TestResult.user_id == current_user.user_id).scalar()
    average_percent = round(float(avg_pct), 1) if avg_pct is not None else 0.0

    recent_tests_rows = (
        db.query(Test)
        .filter(Test.user_id == current_user.user_id)
        .order_by(Test.created_at.desc())
        .limit(5)
        .all()
    )
    recent_tests = [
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
        )
        for t in recent_tests_rows
    ]

    recent_history = (
        db.query(History)
        .filter(History.user_id == current_user.user_id)
        .order_by(History.created_at.desc())
        .limit(6)
        .all()
    )

    return DashboardResponse(
        total_tests=total_tests,
        total_materials=total_materials,
        completed_tests=completed_tests,
        average_percent=average_percent,
        recent_tests=recent_tests,
        recent_history=[HistoryItemOut.model_validate(h) for h in recent_history],
    )
