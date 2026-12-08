import pytest
from datetime import datetime, timezone, timedelta
from models.post import Post


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials", "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def make_post(db, user_id, platform="youtube", platform_post_id="vid1", post_type="video", n=0):
    p = Post(
        user_id=user_id,
        platform=platform,
        platform_post_id=f"{platform_post_id}_{n}",
        post_type=post_type,
        published_at=datetime(2026, 1, 15, 10, 0, 0, tzinfo=timezone.utc) - timedelta(days=n),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_get_posts_returns_list(client, free_user, db):
    make_post(db, free_user.id, n=0)
    make_post(db, free_user.id, n=1)
    headers = get_auth_header(client)
    res = client.get("/posts", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 2
    assert len(body["posts"]) == 2


def test_get_posts_filter_by_platform(client, free_user, db):
    make_post(db, free_user.id, platform="youtube", platform_post_id="yt", n=0)
    make_post(db, free_user.id, platform="instagram", platform_post_id="ig", post_type="reel", n=1)
    headers = get_auth_header(client)
    res = client.get("/posts?platform=youtube", headers=headers)
    assert res.status_code == 200
    assert res.json()["total"] == 1
    assert res.json()["posts"][0]["platform"] == "youtube"


def test_get_posts_pagination(client, free_user, db):
    for i in range(25):
        make_post(db, free_user.id, platform_post_id="vid", n=i)
    headers = get_auth_header(client)
    res = client.get("/posts?page=1&limit=20", headers=headers)
    assert len(res.json()["posts"]) == 20
    res2 = client.get("/posts?page=2&limit=20", headers=headers)
    assert len(res2.json()["posts"]) == 5


def test_get_posts_requires_auth(client, free_user):
    res = client.get("/posts")
    assert res.status_code == 401


def test_get_posts_filter_by_topic(client, free_user, db):
    from models.topic import Topic, PostTopic
    topic = Topic(user_id=free_user.id, name="DevOps")
    db.add(topic)
    db.commit()

    p1 = make_post(db, free_user.id, platform_post_id="tagged", n=0)
    p2 = make_post(db, free_user.id, platform_post_id="untagged", n=1)
    db.add(PostTopic(post_id=p1.id, topic_id=topic.id))
    db.commit()

    headers = get_auth_header(client)
    res = client.get(f"/posts?topic_id={topic.id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["total"] == 1
    assert res.json()["posts"][0]["id"] == p1.id


def test_post_response_includes_engagement(client, free_user, db):
    p = make_post(db, free_user.id, platform="youtube", n=0)
    p.view_count = 999
    p.like_count = 42
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/posts", headers=headers)
    assert res.status_code == 200
    post = res.json()["posts"][0]
    assert post["view_count"] == 999
    assert post["like_count"] == 42
    assert post["comment_count"] is None
