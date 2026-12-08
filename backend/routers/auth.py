from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from config import settings
from database import get_db
from models import User, Tier
from services.auth_service import (
    hash_password, verify_password, create_access_token, create_verification_token
)
from services.ratelimit import rate_limit
from services.google_identity import verify_google_id_token

router = APIRouter(prefix="/auth", tags=["auth"])

VERIFICATION_TOKEN_TTL = timedelta(hours=24)
RESET_TOKEN_TTL = timedelta(hours=1)


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


def _send_verification(user: User) -> None:
    """Best-effort verification email. Skipped when no email provider is configured
    (local/dev/test). Never raises into the request path."""
    if not settings.resend_api_key or not user.verification_token:
        return
    try:
        from services.email_service import send_verification_email
        send_verification_email(user.email, user.name, user.verification_token)
    except Exception:
        pass


def _send_reset(user: User) -> None:
    """Best-effort reset email. Skipped when no email provider is configured."""
    if not settings.resend_api_key or not user.reset_token:
        return
    try:
        from services.email_service import send_password_reset_email
        send_password_reset_email(user.email, user.name, user.reset_token)
    except Exception:
        pass


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=settings.min_password_length, max_length=128)
    name: str = Field(min_length=1, max_length=120)


class SessionRequest(BaseModel):
    provider: str  # "credentials" | "google"
    email: EmailStr | None = None
    password: str | None = None
    # Google identity is taken from this token's verified claims, never from
    # fields the caller supplies: this endpoint is public, so a caller-supplied
    # email and subject would let anyone mint a session for any account.
    id_token: str | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    tier: str
    email_verified: bool
    avatar_url: str | None


class TokenResponse(BaseModel):
    access_token: str
    user: UserResponse


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=settings.min_password_length, max_length=128)


@router.post(
    "/signup",
    response_model=UserResponse,
    status_code=201,
    dependencies=[Depends(rate_limit(10, 3600, "auth-signup"))],
)
def signup(body: SignupRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    if db.query(User).filter_by(email=body.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    verification_token = create_verification_token()
    user = User(
        email=body.email,
        password_hash=hash_password(body.password),
        name=body.name,
        tier=Tier.free,
        email_verified=False,
        verification_token=verification_token,
        verification_sent_at=_utcnow(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    background_tasks.add_task(_send_verification, user)
    return user


@router.post(
    "/session",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit(10, 300, "auth-session"))],
)
def session(body: SessionRequest, db: Session = Depends(get_db)):
    if body.provider == "credentials":
        user = db.query(User).filter_by(email=body.email).first()
        if not user or not user.password_hash:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not verify_password(body.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid credentials")
    elif body.provider == "google":
        claims = verify_google_id_token(body.id_token)
        google_sub = claims["sub"]
        google_email = claims["email"]

        user = db.query(User).filter_by(google_id=google_sub).first()
        if not user:
            existing = db.query(User).filter_by(email=google_email).first()
            if existing:
                # Linking by email is only safe because Google asserted this
                # address and told us it verified it.
                existing.google_id = google_sub
                existing.email_verified = True
                if claims.get("picture"):
                    existing.avatar_url = claims["picture"]
                db.commit()
                db.refresh(existing)
                user = existing
            else:
                user = User(
                    email=google_email,
                    google_id=google_sub,
                    name=claims.get("name") or google_email.split("@")[0],
                    avatar_url=claims.get("picture"),
                    tier=Tier.free,
                    email_verified=True,
                )
                db.add(user)
                db.commit()
                db.refresh(user)
    else:
        raise HTTPException(status_code=400, detail="Unknown provider")

    token = create_access_token(user.id)
    return {"access_token": token, "user": user}


@router.post("/verify-email", status_code=204)
def verify_email(token: str, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(verification_token=token).first()
    if not user:
        raise HTTPException(status_code=404, detail="Invalid verification token")
    sent_at = user.verification_sent_at
    if sent_at is not None:
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=timezone.utc)
        if _utcnow() - sent_at > VERIFICATION_TOKEN_TTL:
            raise HTTPException(status_code=410, detail="Verification token has expired")
    user.email_verified = True
    user.verification_token = None
    db.commit()


@router.post(
    "/resend-verification",
    status_code=204,
    dependencies=[Depends(rate_limit(5, 3600, "auth-resend"))],
)
def resend_verification(
    body: ResendVerificationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter_by(email=body.email).first()
    if not user or user.email_verified:
        return  # silent — don't reveal whether email exists
    user.verification_token = create_verification_token()
    user.verification_sent_at = _utcnow()
    db.commit()
    db.refresh(user)
    background_tasks.add_task(_send_verification, user)


@router.post(
    "/forgot-password",
    status_code=204,
    dependencies=[Depends(rate_limit(5, 3600, "auth-forgot"))],
)
def forgot_password(
    body: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Always returns 204, whether or not the address is registered — responding
    differently would turn this into an account-enumeration oracle."""
    user = db.query(User).filter_by(email=body.email).first()
    if not user:
        return
    user.reset_token = create_verification_token()
    user.reset_sent_at = _utcnow()
    db.commit()
    db.refresh(user)
    background_tasks.add_task(_send_reset, user)


@router.post(
    "/reset-password",
    status_code=204,
    dependencies=[Depends(rate_limit(10, 3600, "auth-reset"))],
)
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(reset_token=body.token).first()
    if not user:
        raise HTTPException(status_code=404, detail="Invalid or already-used reset link")

    sent_at = user.reset_sent_at
    if sent_at is None:
        raise HTTPException(status_code=410, detail="Reset link has expired")
    if sent_at.tzinfo is None:
        sent_at = sent_at.replace(tzinfo=timezone.utc)
    if _utcnow() - sent_at > RESET_TOKEN_TTL:
        raise HTTPException(status_code=410, detail="Reset link has expired")

    user.password_hash = hash_password(body.password)
    # Single use.
    user.reset_token = None
    user.reset_sent_at = None
    # Reaching the inbox proves control of the address.
    user.email_verified = True
    db.commit()
