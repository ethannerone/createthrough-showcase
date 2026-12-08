from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from typing import Annotated
from database import get_db
from models import User, PublicProfile
from routers.users import get_current_user

router = APIRouter(prefix="/profiles", tags=["profiles"])


class PatchProfileRequest(BaseModel):
    slug: str | None = None
    bio: str | None = None
    is_public: bool | None = None
    theme: str | None = None
    show_streak: bool | None = None
    show_pillars: bool | None = None


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    avatar_url: str | None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    slug: str
    bio: str | None
    is_public: bool
    theme: str
    show_streak: bool
    show_pillars: bool
    user: UserSummary


@router.patch("/me", response_model=ProfileResponse)
def patch_my_profile(
    body: PatchProfileRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    # Check slug conflict before any session mutations to avoid autoflush issues
    if body.slug is not None:
        conflict = db.query(PublicProfile).filter(
            PublicProfile.slug == body.slug,
            PublicProfile.user_id != current_user.id
        ).first()
        if conflict:
            raise HTTPException(status_code=409, detail="Slug already taken")

    profile = db.query(PublicProfile).filter_by(user_id=current_user.id).first()
    if not profile:
        profile = PublicProfile(user_id=current_user.id, slug=body.slug or current_user.id[:8])
        db.add(profile)

    if body.slug is not None:
        profile.slug = body.slug

    if body.bio is not None:
        profile.bio = body.bio
    if body.is_public is not None:
        profile.is_public = body.is_public
    if body.theme is not None:
        profile.theme = body.theme
    if body.show_streak is not None:
        profile.show_streak = body.show_streak
    if body.show_pillars is not None:
        profile.show_pillars = body.show_pillars

    db.commit()
    db.refresh(profile)
    profile.user = current_user
    return profile


@router.get("/{slug}", response_model=ProfileResponse)
def get_profile(slug: str, db: Session = Depends(get_db)):
    profile = db.query(PublicProfile).filter_by(slug=slug, is_public=True).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    user = db.query(User).filter_by(id=profile.user_id).first()
    profile.user = user
    return profile
