from fastapi import APIRouter, Depends, Request, Response
from app.core.i18n import get_lang
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.modules.results.router import get_result_detail
from app.modules.pdf_report.generator import build_result_pdf
from app.modules.history_settings.router import log_history

router = APIRouter(prefix="/reports", tags=["PDF есеп"])


@router.get("/{result_id}/pdf")
def download_result_pdf(
    result_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    detail = get_result_detail(result_id=result_id, request=request, current_user=current_user, db=db)
    pdf_bytes = build_result_pdf(
        user_name=current_user.full_name,
        user_email=current_user.email,
        detail=detail,
        lang=get_lang(request),
    )
    log_history(db, current_user.user_id, "history.pdf_saved", {"title": detail.test_title})

    filename = f"edutest_report_{result_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
