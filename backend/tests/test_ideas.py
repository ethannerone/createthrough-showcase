# createthrough/backend/tests/test_ideas.py
from models.content_idea import ContentIdea, ContentIdeaTopic
from models.topic import Topic


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_create_idea(client, free_user):
    headers = get_auth_header(client)
    res = client.post("/ideas", json={
        "title": "My First Idea",
        "target_platform": "linkedin",
    }, headers=headers)
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "My First Idea"
    assert body["status"] == "idea"
    assert body["target_platform"] == "linkedin"


def test_create_idea_with_topics(client, free_user, db):
    topic = Topic(user_id=free_user.id, name="DevOps")
    db.add(topic)
    db.commit()
    headers = get_auth_header(client)
    res = client.post("/ideas", json={
        "title": "DevOps Idea",
        "target_platform": "linkedin",
        "topic_ids": [topic.id],
    }, headers=headers)
    assert res.status_code == 201
    idea_id = res.json()["id"]
    assert db.query(ContentIdeaTopic).filter_by(content_idea_id=idea_id, topic_id=topic.id).first() is not None


def test_list_ideas(client, free_user, db):
    db.add(ContentIdea(user_id=free_user.id, title="A", target_platform="linkedin", status="idea"))
    db.add(ContentIdea(user_id=free_user.id, title="B", target_platform="youtube", status="draft"))
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/ideas", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_list_ideas_filter_status(client, free_user, db):
    db.add(ContentIdea(user_id=free_user.id, title="A", target_platform="linkedin", status="idea"))
    db.add(ContentIdea(user_id=free_user.id, title="B", target_platform="linkedin", status="draft"))
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/ideas?status=idea", headers=headers)
    assert len(res.json()) == 1
    assert res.json()[0]["title"] == "A"


def test_list_ideas_filter_platform(client, free_user, db):
    db.add(ContentIdea(user_id=free_user.id, title="A", target_platform="linkedin", status="idea"))
    db.add(ContentIdea(user_id=free_user.id, title="B", target_platform="youtube", status="idea"))
    db.commit()
    headers = get_auth_header(client)
    res = client.get("/ideas?platform=youtube", headers=headers)
    assert len(res.json()) == 1
    assert res.json()[0]["title"] == "B"


def test_patch_idea(client, free_user, db):
    idea = ContentIdea(user_id=free_user.id, title="Old", target_platform="linkedin", status="idea")
    db.add(idea)
    db.commit()
    headers = get_auth_header(client)
    res = client.patch(f"/ideas/{idea.id}", json={"title": "New", "status": "draft"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["title"] == "New"
    assert res.json()["status"] == "draft"


def test_delete_idea(client, free_user, db):
    idea = ContentIdea(user_id=free_user.id, title="Delete me", target_platform="linkedin", status="idea")
    db.add(idea)
    db.commit()
    headers = get_auth_header(client)
    res = client.delete(f"/ideas/{idea.id}", headers=headers)
    assert res.status_code == 204
    assert db.query(ContentIdea).filter_by(id=idea.id).first() is None


def test_ideas_require_auth(client):
    assert client.get("/ideas").status_code == 401
