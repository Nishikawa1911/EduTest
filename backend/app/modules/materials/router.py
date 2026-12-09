import os
import uuid
from typing import List
from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from app.core.i18n import ApiError, get_lang
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import Material, User
from app.schemas.schemas import MaterialOut, MaterialDetail
from app.modules.materials.extractor import extract_text_from_file
from app.modules.history_settings.router import log_history

router = APIRouter(prefix="/materials", tags=["Материалдар"])

ALLOWED_EXTENSIONS = {"PDF", "DOCX", "PPTX", "TXT"}
ALLOWED_MIME = {
    "PDF": {"application/pdf", "application/x-pdf"},
    "DOCX": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "PPTX": {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
    "TXT": {"text/plain"},
}
GENERIC_MIME = {"", "application/octet-stream", "binary/octet-stream"}
CHUNK = 1024 * 1024


def _signature_ok(ext: str, head: bytes, path: str) -> bool:
    """Файл мазмұны кеңейтімге сәйкес пе (magic bytes) — аты ғана ауыстырылған файлдарды тоқтатады."""
    if ext == "PDF":
        return head.startswith(b"%PDF-")
    if ext in ("DOCX", "PPTX"):
        import zipfile
        if not head.startswith(b"PK\x03\x04"):
            return False
        try:
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
            return any(n.startswith("word/") for n in names) if ext == "DOCX" else any(n.startswith("ppt/") for n in names)
        except zipfile.BadZipFile:
            return False
    if ext == "TXT":
        return b"\x00" not in head
    return False


@router.post("/upload", response_model=MaterialOut, status_code=status.HTTP_201_CREATED)
async def upload_material(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lang = get_lang(request)
    original_name = os.path.basename((file.filename or "").replace("\\", "/")).strip()
    if not original_name:
        raise ApiError(400, "file_name_empty", lang)

    ext = os.path.splitext(original_name)[1].lstrip(".").upper()
    if ext not in ALLOWED_EXTENSIONS:
        raise ApiError(400, "file_type_not_allowed", lang)

    mime = (file.content_type or "").split(";")[0].strip().lower()
    if mime not in GENERIC_MIME and mime not in ALLOWED_MIME[ext]:
        raise ApiError(400, "file_mime_mismatch", lang)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = f"{current_user.user_id}_{uuid.uuid4().hex[:10]}.{ext.lower()}"
    storage_path = os.path.join(settings.UPLOAD_DIR, safe_name)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    size = 0
    head = b""

    def _discard():
        if os.path.exists(storage_path):
            os.remove(storage_path)

    # бөліктеп оқу: 25 МБ-тан асса бірден тоқтатады (жадқа толық жүктемейді)
    with open(storage_path, "wb") as out:
        while True:
            chunk = await file.read(CHUNK)
            if not chunk:
                break
            if not head:
                head = chunk[:8192]
            size += len(chunk)
            if size > max_bytes:
                out.close()
                _discard()
                raise ApiError(400, "file_too_large", lang, mb=settings.MAX_UPLOAD_SIZE_MB)
            out.write(chunk)

    if size == 0 or not _signature_ok(ext, head, storage_path):
        _discard()
        raise ApiError(400, "file_mime_mismatch", lang)

    try:
        extracted_text = extract_text_from_file(storage_path, ext)
    except Exception:
        _discard()
        raise ApiError(400, "file_read_error", lang)

    if not extracted_text or len(extracted_text.strip()) < 20:
        _discard()
        raise ApiError(400, "file_no_text", lang)

    material = Material(
        user_id=current_user.user_id,
        file_name=original_name[:255],
        file_type=ext,
        file_size=size,
        storage_path=storage_path,
        extracted_text=extracted_text,
    )
    db.add(material)
    db.commit()
    db.refresh(material)

    log_history(db, current_user.user_id, "history.file_uploaded", {"type": ext, "file": original_name})

    return MaterialOut(
        material_id=material.material_id,
        file_name=material.file_name,
        file_type=material.file_type,
        file_size=material.file_size,
        uploaded_at=material.uploaded_at,
        text_preview=extracted_text[:300],
    )


@router.get("", response_model=List[MaterialOut])
def list_materials(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Material)
        .filter(Material.user_id == current_user.user_id)
        .order_by(Material.uploaded_at.desc())
        .all()
    )
    return [
        MaterialOut(
            material_id=m.material_id,
            file_name=m.file_name,
            file_type=m.file_type,
            file_size=m.file_size,
            uploaded_at=m.uploaded_at,
            text_preview=(m.extracted_text or "")[:250],
        )
        for m in rows
    ]


@router.get("/{material_id}", response_model=MaterialDetail)
def get_material(
    material_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    material = (
        db.query(Material)
        .filter(Material.material_id == material_id, Material.user_id == current_user.user_id)
        .first()
    )
    if not material:
        raise ApiError(404, "material_not_found", get_lang(request))
    return MaterialDetail(
        material_id=material.material_id,
        file_name=material.file_name,
        file_type=material.file_type,
        file_size=material.file_size,
        uploaded_at=material.uploaded_at,
        text_preview=(material.extracted_text or "")[:300],
        extracted_text=material.extracted_text or "",
    )


@router.delete("/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_material(
    material_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    material = (
        db.query(Material)
        .filter(Material.material_id == material_id, Material.user_id == current_user.user_id)
        .first()
    )
    if not material:
        raise ApiError(404, "material_not_found", get_lang(request))

    file_name = material.file_name
    if material.storage_path and os.path.exists(material.storage_path):
        try:
            os.remove(material.storage_path)
        except OSError:
            pass

    db.delete(material)
    db.commit()
    log_history(db, current_user.user_id, "history.material_deleted", {"file": file_name})
