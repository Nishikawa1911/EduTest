import io
import os
import uuid
from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from PIL import Image, UnidentifiedImageError
from app.core.config import settings
from app.core.i18n import ApiError, get_lang
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user, hash_password
from app.models.models import User, Test, Material, TestResult
from app.schemas.schemas import ProfileResponse, ProfileStats, ProfileUpdate, UserOut
from app.modules.history_settings.router import log_history

router = APIRouter(prefix="/profile", tags=["Профиль"])


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tests_created = db.query(func.count(Test.test_id)).filter(Test.user_id == current_user.user_id).scalar() or 0
    materials_uploaded = db.query(func.count(Material.material_id)).filter(Material.user_id == current_user.user_id).scalar() or 0
    tests_taken = db.query(func.count(TestResult.result_id)).filter(TestResult.user_id == current_user.user_id).scalar() or 0
    avg_pct = db.query(func.avg(TestResult.percent)).filter(TestResult.user_id == current_user.user_id).scalar()
    average_percent = round(float(avg_pct), 1) if avg_pct is not None else 0.0

    return ProfileResponse(
        user=UserOut.model_validate(current_user),
        stats=ProfileStats(
            tests_created=tests_created,
            materials_uploaded=materials_uploaded,
            tests_taken=tests_taken,
            average_percent=average_percent,
        ),
    )


@router.put("", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    if payload.email is not None and payload.email.lower().strip() != current_user.email:
        exists = db.query(User).filter(User.email == payload.email.lower().strip()).first()
        if exists:
            raise ApiError(status.HTTP_400_BAD_REQUEST, "email_in_use", get_lang(request))
        current_user.email = payload.email.lower().strip()

    if payload.new_password:
        current_user.password_hash = hash_password(payload.new_password)

    if payload.interface_lang is not None:
        current_user.interface_lang = payload.interface_lang

    db.commit()
    db.refresh(current_user)
    log_history(db, current_user.user_id, "history.profile_updated", {})
    return UserOut.model_validate(current_user)


# ---------------------------------------------------------------- аватар
AVATAR_MAX_MB = 2
AVATAR_EXT = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}
AVATAR_SIZE = 320


def avatar_dir() -> str:
    path = os.path.join(settings.UPLOAD_DIR, "avatars")
    os.makedirs(path, exist_ok=True)
    return path


def _remove_avatar_file(url: str | None) -> None:
    if url and url.startswith("/uploads/avatars/"):
        path = os.path.join(avatar_dir(), os.path.basename(url))
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


@router.post("/avatar", response_model=UserOut)
async def upload_avatar(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """JPG/PNG/WEBP, ≤2 МБ. Сурет Pillow арқылы шын ашылып тексеріледі, квадратқа кесіліп қайта кодталады
    (EXIF/метадеректер өшіріледі). Файл аты кездейсоқ — басқа пайдаланушы аватарына жол жоқ."""
    lang = get_lang(request)
    ext = os.path.splitext(file.filename or "")[1].lstrip(".").lower()
    if ext not in AVATAR_EXT:
        raise ApiError(400, "avatar_type_not_allowed", lang)
    data = await file.read(AVATAR_MAX_MB * 1024 * 1024 + 1)
    if len(data) > AVATAR_MAX_MB * 1024 * 1024:
        raise ApiError(400, "avatar_too_large", lang, mb=AVATAR_MAX_MB)
    try:
        img = Image.open(io.BytesIO(data))
        img.verify()
        img = Image.open(io.BytesIO(data))
        if (img.format or "").upper() not in ("JPEG", "PNG", "WEBP"):
            raise ValueError("format")
        img = img.convert("RGBA" if img.format in ("PNG", "WEBP") else "RGB")
    except (UnidentifiedImageError, ValueError, OSError, Image.DecompressionBombError):
        raise ApiError(400, "avatar_invalid_image", lang)

    w, h = img.size
    side = min(w, h)
    img = img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2)).resize((AVATAR_SIZE, AVATAR_SIZE))
    name = f"u{current_user.user_id}_{uuid.uuid4().hex[:12]}.png"
    img.save(os.path.join(avatar_dir(), name), "PNG", optimize=True)

    _remove_avatar_file(current_user.avatar_url)
    current_user.avatar_url = f"/uploads/avatars/{name}"
    db.commit()
    db.refresh(current_user)
    log_history(db, current_user.user_id, "history.avatar_updated", {})
    return UserOut.model_validate(current_user)


@router.delete("/avatar", response_model=UserOut)
def delete_avatar(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _remove_avatar_file(current_user.avatar_url)
    current_user.avatar_url = None
    db.commit()
    db.refresh(current_user)
    log_history(db, current_user.user_id, "history.avatar_removed", {})
    return UserOut.model_validate(current_user)
