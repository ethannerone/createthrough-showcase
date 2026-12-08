from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from typing import Annotated
from jose import JWTError
from database import get_db
from models import User
from services.auth_service import decode_token

router = APIRouter(prefix="/users", tags=["users"])
bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        user_id = decode_token(credentials.credentials)
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    tier: str
    email_verified: bool
    avatar_url: str | None
    cadence_goal_per_week: int


class PatchUserRequest(BaseModel):
    name: str | None = None
    avatar_url: str | None = None
    cadence_goal_per_week: int | None = None


@router.get("/me", response_model=UserResponse)
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.patch("/me", response_model=UserResponse)
def patch_me(
    body: PatchUserRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    if body.name is not None:
        current_user.name = body.name
    if body.avatar_url is not None:
        current_user.avatar_url = body.avatar_url
    if body.cadence_goal_per_week is not None:
        current_user.cadence_goal_per_week = body.cadence_goal_per_week
    db.commit()
    db.refresh(current_user)
    return current_user


class DeleteAccountRequest(BaseModel):
    # Typing the address is the confirmation step — a stray DELETE from a
    # mis-scoped token or a curious script should not erase an account.
    confirm_email: str


@router.delete("/me", status_code=204)
def delete_me(
    body: DeleteAccountRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """Permanently delete the account and all associated data.

    Required by Google and Meta platform policy. There is no undo.
    """
    if body.confirm_email.strip().lower() != current_user.email.lower():
        raise HTTPException(
            status_code=400,
            detail="Type your account email exactly to confirm deletion.",
        )
    from services.account_deletion import delete_user_account
    delete_user_account(current_user, db)
    return Response(status_code=204)
