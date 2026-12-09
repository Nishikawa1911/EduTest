from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from app.core.i18n import get_lang, msg
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.seed_data import seed_initial_data

from app.modules.auth.router import router as auth_router
from app.modules.profile.router import router as profile_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.materials.router import router as materials_router
from app.modules.ai_generator.router import router as ai_generator_router
from app.modules.test_editor.router import router as test_editor_router
from app.modules.testing.router import router as testing_router
from app.modules.results.router import router as results_router
from app.modules.pdf_report.router import router as pdf_report_router
from app.modules.history_settings.router import router as history_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="AI Quiz Generator API",
    description="Оқу материалдары негізінде тест тапсырмаларын автоматты түрде құрастыратын цифрлық білім беру ресурсы",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """Pydantic қателері де {code, message} пішімінде және сұралған тілде қайтады."""
    lang = get_lang(request)
    fields = [".".join(str(x) for x in e.get("loc", [])[1:]) for e in exc.errors()]
    return JSONResponse(
        status_code=422,
        content={"detail": {"code": "validation_error", "message": msg("validation_error", lang), "fields": fields}},
    )


# Тек аватарлар ашық беріледі (материалдар/басқа файлдар — жоқ). Файл аттары кездейсоқ.
_avatar_path = os.path.join(settings.UPLOAD_DIR, "avatars")
os.makedirs(_avatar_path, exist_ok=True)
app.mount("/uploads/avatars", StaticFiles(directory=_avatar_path), name="avatars")

# 10 логикалық модуль роутерлері
app.include_router(auth_router, prefix="/api")
app.include_router(profile_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(materials_router, prefix="/api")
app.include_router(ai_generator_router, prefix="/api")
app.include_router(test_editor_router, prefix="/api")
app.include_router(testing_router, prefix="/api")
app.include_router(results_router, prefix="/api")
app.include_router(pdf_report_router, prefix="/api")
app.include_router(history_router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "AI Quiz Generator", "ai_provider": settings.AI_PROVIDER}


def _mount_frontend(dist_dir: str) -> None:
    """Production: құрастырылған React SPA-ны осы сервер береді (бір сервис, бір домен)."""
    index_file = os.path.join(dist_dir, "index.html")
    if not os.path.isfile(index_file):
        return
    assets_dir = os.path.join(dist_dir, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")
    dist_root = os.path.realpath(dist_dir)

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith(("api/", "uploads/")) or full_path in ("api", "docs", "redoc", "openapi.json"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        candidate = os.path.realpath(os.path.join(dist_root, full_path))
        if full_path and candidate.startswith(dist_root + os.sep) and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(index_file)


if settings.FRONTEND_DIST_DIR:
    _mount_frontend(settings.FRONTEND_DIST_DIR)
