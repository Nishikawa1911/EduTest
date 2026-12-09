from fastapi import APIRouter, Depends, Request, status
from app.core.i18n import ApiError, get_lang
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, get_current_user
from app.models.models import User
from app.schemas.schemas import UserRegister, UserLogin, TokenResponse, UserOut
from app.modules.history_settings.router import log_history

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    lang = get_lang(request)
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise ApiError(status.HTTP_400_BAD_REQUEST, "email_taken", lang)

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        interface_lang=lang,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_history(db, user.user_id, "history.registered", {"email": user.email})

    token = create_access_token({"sub": str(user.user_id), "email": user.email})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise ApiError(status.HTTP_401_UNAUTHORIZED, "bad_credentials", get_lang(request))

    log_history(db, user.user_id, "history.login", {"email": user.email})

    token = create_access_token({"sub": str(user.user_id), "email": user.email})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)
