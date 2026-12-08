# createthrough/backend/tests/test_topics.py
from models.topic import Topic, PostTopic
from models.post import Post
from datetime import datetime, timezone


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_create_topic(client, free_user):
    headers = get_auth_header(client)
    res = client.post("/topics", json={"name": "DevOps", "color": "#4f46e5"}, headers=headers)
    assert res.status_code == 201
    body = res.json()
    assert body["name"] == "DevOps"
    assert body["color"] == "#4f46e5"
    assert "id" in body


def test_list_topics(client, free_user, db):
    t = Topic(user_id=free_user.id, name="AI")
    db.add(t)
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/topics", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["name"] == "AI"


def test_patch_topic(client, free_user, db):
    t = Topic(user_id=free_user.id, name="Old")
    db.add(t)
    db.commit()
    headers = get_auth_header(client)
    res = client.patch(f"/topics/{t.id}", json={"name": "New", "color": "#ff0000"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["name"] == "New"
    assert res.json()["color"] == "#ff0000"


def test_delete_topic_cascades(client, free_user, db):
    topic = Topic(user_id=free_user.id, name="ToDelete")
    db.add(topic)
    db.commit()
    post = Post(user_id=free_user.id, platform="linkedin", post_type="text",
                published_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    db.add(post)
    db.commit()
    pt = PostTopic(post_id=post.id, topic_id=topic.id)
    db.add(pt)
    db.commit()

    headers = get_auth_header(client)
    res = client.delete(f"/topics/{topic.id}", headers=headers)
    assert res.status_code == 204
    assert db.query(Topic).filter_by(id=topic.id).first() is None
    assert db.query(PostTopic).filter_by(topic_id=topic.id).count() == 0


def test_topic_not_found_returns_404(client, free_user):
    headers = get_auth_header(client)
    res = client.patch("/topics/nonexistent", json={"name": "X"}, headers=headers)
    assert res.status_code == 404


def test_topics_require_auth(client):
    assert client.get("/topics").status_code == 401
