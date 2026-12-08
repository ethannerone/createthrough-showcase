# createthrough/backend/tests/test_team_analytics.py
import pytest
from datetime import datetime, timezone, timedelta
from models import User, Tier, Team, TeamMember
from models.post import Post
from models.topic import Topic, PostTopic
from services.auth_service import hash_password


def make_user(db, email, name):
    u = User(email=email, name=name, tier=Tier.free,
             email_verified=True, password_hash=hash_password("pw"))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def make_post_days_ago(db, user_id, days_ago):
    pub = datetime.now(tz=timezone.utc) - timedelta(days=days_ago)
    p = Post(user_id=user_id, platform="linkedin", post_type="text", published_at=pub)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def get_auth_header(client, email, password="pw"):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
def team_setup(db):
    owner = make_user(db, "owner@v.io", "Owner")
    member1 = make_user(db, "m1@v.io", "Alice")
    member2 = make_user(db, "m2@v.io", "Bob")

    team = Team(name="Test Team", owner_id=owner.id)
    db.add(team)
    db.commit()
    db.add(TeamMember(team_id=team.id, user_id=owner.id))
    db.add(TeamMember(team_id=team.id, user_id=member1.id))
    db.add(TeamMember(team_id=team.id, user_id=member2.id))
    db.commit()

    # member1: posted 3 days ago (on_track / nudge boundary)
    make_post_days_ago(db, member1.id, 3)
    # member2: posted 22 days ago (gone_quiet)
    make_post_days_ago(db, member2.id, 22)

    return {"owner": owner, "member1": member1, "member2": member2, "team": team}


def test_team_analytics_owner_access(client, team_setup):
    headers = get_auth_header(client, "owner@v.io")
    res = client.get("/team/analytics", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["team_name"] == "Test Team"
    assert "members" in body
    assert len(body["members"]) == 3


def test_team_analytics_non_owner_403(client, team_setup):
    headers = get_auth_header(client, "m1@v.io")
    res = client.get("/team/analytics", headers=headers)
    assert res.status_code == 403


def test_team_analytics_no_team_403(client, free_user):
    # free_user is not in any team and owns no team
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
    res = client.get("/team/analytics", headers=headers)
    assert res.status_code == 403


def test_team_member_status_gone_quiet(client, team_setup):
    headers = get_auth_header(client, "owner@v.io")
    res = client.get("/team/analytics", headers=headers)
    members = res.json()["members"]
    bob = next(m for m in members if m["name"] == "Bob")
    assert bob["status"] == "gone_quiet"


def test_team_member_status_on_track(client, team_setup, db):
    # Post today = on_track
    member1 = team_setup["member1"]
    make_post_days_ago(db, member1.id, 0)
    headers = get_auth_header(client, "owner@v.io")
    res = client.get("/team/analytics", headers=headers)
    members = res.json()["members"]
    alice = next(m for m in members if m["name"] == "Alice")
    assert alice["status"] == "on_track"


def test_team_analytics_topic_gaps(client, team_setup, db):
    member1 = team_setup["member1"]
    # Add a topic but no post tagged with it in last 30 days
    topic = Topic(user_id=member1.id, name="DevOps")
    db.add(topic)
    db.commit()
    headers = get_auth_header(client, "owner@v.io")
    res = client.get("/team/analytics", headers=headers)
    members = res.json()["members"]
    alice = next(m for m in members if m["name"] == "Alice")
    assert "DevOps" in alice["topic_gaps"]
