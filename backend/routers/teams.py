from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Annotated
from database import get_db
from models import User, Team, TeamMember, Tier, TeamRole, MemberStatus
from routers.users import get_current_user

router = APIRouter(prefix="/teams", tags=["teams"])


class CreateTeamRequest(BaseModel):
    name: str


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    owner_id: str


class AddMemberRequest(BaseModel):
    email: EmailStr


class MemberResponse(BaseModel):
    user_id: str
    role: str
    status: str


@router.post("", response_model=TeamResponse, status_code=201)
def create_team(
    body: CreateTeamRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    team = Team(name=body.name, owner_id=current_user.id)
    db.add(team)
    db.flush()
    db.add(TeamMember(
        team_id=team.id,
        user_id=current_user.id,
        role=TeamRole.owner,
        status=MemberStatus.active,
    ))
    db.commit()
    db.refresh(team)
    return team


@router.post("/{team_id}/members", response_model=MemberResponse, status_code=201)
def add_member(
    team_id: str,
    body: AddMemberRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """Invite a user to the team. The invitee must accept before they become an
    active member — an owner cannot silently attach another account (and its
    content) to their team or change that user's billing tier without consent."""
    team = db.query(Team).filter_by(id=team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only team owner can add members")
    if current_user.tier != Tier.team:
        raise HTTPException(status_code=403, detail="Team subscription required to add members")
    user = db.query(User).filter_by(email=body.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    existing = db.query(TeamMember).filter_by(team_id=team_id, user_id=user.id).first()
    if existing:
        return MemberResponse(user_id=user.id, role=existing.role.value, status=existing.status.value)
    member = TeamMember(
        team_id=team_id,
        user_id=user.id,
        role=TeamRole.member,
        status=MemberStatus.invited,
    )
    db.add(member)
    db.commit()
    # Tier is intentionally NOT changed here — only on acceptance.
    return MemberResponse(user_id=user.id, role=member.role.value, status=member.status.value)


@router.post("/{team_id}/members/accept", status_code=204)
def accept_invite(
    team_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    """The invited user accepts membership. Only now do they join and inherit the team tier."""
    member = db.query(TeamMember).filter_by(team_id=team_id, user_id=current_user.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="No invitation found")
    if member.status == MemberStatus.active:
        return
    member.status = MemberStatus.active
    current_user.tier = Tier.team
    db.commit()


@router.delete("/{team_id}/members/{user_id}", status_code=204)
def remove_member(
    team_id: str,
    user_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter_by(id=team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    # An owner can remove anyone; a member may remove (i.e. leave) only themselves.
    if team.owner_id != current_user.id and current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not permitted to remove this member")
    member = db.query(TeamMember).filter_by(team_id=team_id, user_id=user_id).first()
    if member:
        was_active = member.status == MemberStatus.active
        db.delete(member)
        user = db.query(User).filter_by(id=user_id).first()
        if user and was_active and not user.stripe_subscription_id:
            # Only downgrade to free if user has no individual subscription
            user.tier = Tier.free
        db.commit()
