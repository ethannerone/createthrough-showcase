# createthrough/backend/tests/test_analytics.py
import pytest
from datetime import datetime, timezone, timedelta
from models.post import Post
from models.topic import Topic, PostTopic
from models.content_idea import ContentIdea, ContentIdeaTopic


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def make_post(db, user_id, weeks_ago=0, platform="linkedin"):
    now = datetime.now(tz=timezone.utc)
    monday = now - timedelta(days=now.weekday())
    pub = monday.replace(hour=12, minute=0, second=0, microsecond=0) - timedelta(weeks=weeks_ago)
    p = Post(user_id=user_id, platform=platform, post_type="text", published_at=pub)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_analytics_overview_no_posts(client, free_user):
    headers = get_auth_header(client)
    res = client.get("/analytics/overview", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["streak_weeks"] == 0
    assert body["posts_this_week"] == 0
    assert body["posts_this_month"] == 0
    assert body["on_track"] is False
    assert body["days_since_last_post"] is None
    assert body["total_views"] == 0


def test_analytics_overview_streak(client, free_user, db):
    # Posts in current week and the two preceding weeks = streak of 3
    for w in range(3):
        make_post(db, free_user.id, weeks_ago=w)
    headers = get_auth_header(client)
    res = client.get("/analytics/overview", headers=headers)
    assert res.json()["streak_weeks"] == 3


def test_analytics_overview_streak_gap(client, free_user, db):
    # Post this week + post 2 weeks ago (gap week 1) = streak of 1
    make_post(db, free_user.id, weeks_ago=0)
    make_post(db, free_user.id, weeks_ago=2)
    headers = get_auth_header(client)
    res = client.get("/analytics/overview", headers=headers)
    assert res.json()["streak_weeks"] == 1


def test_analytics_overview_on_track(client, free_user, db):
    # cadence_goal_per_week defaults to 1; one post this week = on_track
    make_post(db, free_user.id, weeks_ago=0)
    headers = get_auth_header(client)
    res = client.get("/analytics/overview", headers=headers)
    assert res.json()["on_track"] is True


def test_analytics_overview_engagement(client, free_user, db):
    p1 = make_post(db, free_user.id, weeks_ago=0, platform="youtube")
    p1.view_count = 1000
    p1.like_count = 50
    p1.comment_count = 5
    p2 = make_post(db, free_user.id, weeks_ago=1, platform="instagram")
    p2.like_count = 30
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/analytics/overview", headers=headers)
    body = res.json()
    assert body["total_views"] == 1000
    assert body["total_likes"] == 80
    assert body["total_comments"] == 5


def test_analytics_topics(client, free_user, db):
    topic = Topic(user_id=free_user.id, name="DevOps", color="#4f46e5")
    db.add(topic)
    db.commit()

    post = make_post(db, free_user.id, weeks_ago=0)
    db.add(PostTopic(post_id=post.id, topic_id=topic.id))

    idea = ContentIdea(user_id=free_user.id, title="Idea 1", target_platform="linkedin", status="idea")
    db.add(idea)
    db.commit()
    db.add(ContentIdeaTopic(content_idea_id=idea.id, topic_id=topic.id))
    db.commit()

    headers = get_auth_header(client)
    res = client.get("/analytics/topics", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 1
    assert body[0]["name"] == "DevOps"
    assert body[0]["post_count"] == 1
    assert body[0]["idea_count"] == 1


def test_analytics_requires_auth(client):
    res = client.get("/analytics/overview")
    assert res.status_code == 401
