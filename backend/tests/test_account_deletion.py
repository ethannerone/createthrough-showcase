import os
os.environ["TESTING"] = "1"

from datetime import datetime, timezone
from unittest.mock import patch

from models import Tier, User
from models.ai_suggestion import AISuggestion
from models.connection import PlatformConnection
from models.content_idea import ContentIdea
from models.post import Post
from models.profile import PublicProfile
from models.scheduled_post import PostType, ScheduledPost, ScheduledPostStatus
from models.team import MemberStatus, Team, TeamMember, TeamRole
from models.topic import Topic
from services.auth_service import hash_password


def get_auth_header(client, email="free@createthrough.com", password="password123"):
    res = client.post("/auth/session", json={"provider": "credentials", "email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _populate(db, user_id):
    db.add(Post(user_id=user_id, platform="linkedin", post_type="text",
                content="hi", published_at=datetime.now(tz=timezone.utc)))
    db.add(Topic(user_id=user_id, name="Infra"))
    db.add(ContentIdea(user_id=user_id, title="An idea"))
    db.add(AISuggestion(user_id=user_id, suggestions=[], generated_at=datetime.now(tz=timezone.utc)))
    db.add(PlatformConnection(user_id=user_id, platform="linkedin", access_token="enc"))
    db.add(PublicProfile(user_id=user_id, slug=f"slug-{user_id[:8]}"))
    db.add(ScheduledPost(user_id=user_id, platform="linkedin", post_type=PostType.text,
                         body="draft", scheduled_for=datetime.now(tz=timezone.utc),
                         status=ScheduledPostStatus.draft))
    db.commit()


def test_delete_me_removes_all_user_data(client, free_user, db):
    _populate(db, free_user.id)
    headers = get_auth_header(client)

    res = client.request("DELETE", "/users/me", headers=headers,
                         json={"confirm_email": free_user.email})
    assert res.status_code == 204

    assert db.query(User).filter_by(id=free_user.id).first() is None
    for model in (Post, Topic, ContentIdea, AISuggestion, PlatformConnection,
                  PublicProfile, ScheduledPost):
        assert db.query(model).filter_by(user_id=free_user.id).count() == 0, model


def test_delete_me_requires_matching_email(client, free_user, db):
    headers = get_auth_header(client)
    res = client.request("DELETE", "/users/me", headers=headers,
                         json={"confirm_email": "wrong@example.com"})
    assert res.status_code == 400
    assert db.query(User).filter_by(id=free_user.id).first() is not None


def test_delete_me_email_match_is_case_insensitive(client, free_user, db):
    headers = get_auth_header(client)
    res = client.request("DELETE", "/users/me", headers=headers,
                         json={"confirm_email": free_user.email.upper()})
    assert res.status_code == 204
    assert db.query(User).filter_by(id=free_user.id).first() is None


def test_delete_me_requires_auth(client, free_user):
    res = client.request("DELETE", "/users/me", json={"confirm_email": "x@y.com"})
    assert res.status_code == 401


def test_deleting_team_owner_downgrades_members_and_dissolves_team(client, free_user, db):
    member = User(email="member@createthrough.com", name="Member",
                  password_hash=hash_password("password123"), tier=Tier.team)
    db.add(member)
    db.commit()
    db.refresh(member)

    team = Team(name="Crew", owner_id=free_user.id)
    db.add(team)
    db.commit()
    db.refresh(team)
    db.add(TeamMember(team_id=team.id, user_id=free_user.id, role=TeamRole.owner,
                      status=MemberStatus.active))
    db.add(TeamMember(team_id=team.id, user_id=member.id, role=TeamRole.member,
                      status=MemberStatus.active))
    db.commit()

    headers = get_auth_header(client)
    res = client.request("DELETE", "/users/me", headers=headers,
                         json={"confirm_email": free_user.email})
    assert res.status_code == 204

    assert db.query(Team).filter_by(id=team.id).first() is None
    assert db.query(TeamMember).filter_by(team_id=team.id).count() == 0
    # The surviving member keeps their account but loses the inherited tier.
    survivor = db.query(User).filter_by(id=member.id).first()
    assert survivor is not None
    assert survivor.tier == Tier.free


def test_stripe_failure_does_not_block_deletion(client, free_user, db):
    free_user.stripe_subscription_id = "sub_123"
    db.commit()
    headers = get_auth_header(client)

    with patch("services.stripe_service.cancel_subscription", side_effect=RuntimeError("stripe down")):
        res = client.request("DELETE", "/users/me", headers=headers,
                             json={"confirm_email": free_user.email})

    assert res.status_code == 204
    assert db.query(User).filter_by(id=free_user.id).first() is None
