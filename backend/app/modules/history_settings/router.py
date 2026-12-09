import json
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import History, User
from app.schemas.schemas import HistoryItemOut

router = APIRouter(prefix="/history", tags=["Тарих"])


def log_history(db: Session, user_id: int, action: str, details="") -> None:
    """Пайдаланушы әрекетін History кестесіне тіркейді.

    action — тілге тәуелсіз код (мыс. "history.login"); details — dict немесе JSON-жол.
    Аударуды фронтенд i18n жасайды, сондықтан тіл ауысқанда тарих мәтіні де ауысады.
    """
    if isinstance(details, dict):
        details = json.dumps(details, ensure_ascii=False)
    entry = History(user_id=user_id, action=action, details=details)
    db.add(entry)
    db.commit()


@router.get("", response_model=List[HistoryItemOut])
def get_user_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(History)
        .filter(History.user_id == current_user.user_id)
        .order_by(History.created_at.desc())
        .limit(limit)
        .all()
    )
    return items
