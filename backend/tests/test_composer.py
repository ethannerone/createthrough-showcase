import os
os.environ["TESTING"] = "1"

import pytest
from datetime import datetime, timezone, timedelta
from models import User, Tier
from models.connection import PlatformConnection
from services.crypto import encrypt

FUTURE = (datetime.now(tz=timezone.utc) + timedelta(hours=2)).isoformat()


def get_auth_header(client, email="premium@createthrough.com", password="password123"):
    res = client.post("/auth/session", json={"provider": "credentials", "email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def add_linkedin_connection(db, user_id):
    conn = PlatformConnection(
        user_id=user_id, platform="linkedin", status="active",
        access_token=encrypt("tok"), refresh_token=encrypt("ref"),
        platform_user_id="li-123",
    )
    db.add(conn)
    db.commit()


def test_create_scheduled_post_premium(client, premium_user, db):
    add_linkedin_connection(db, premium_user.id)
    headers = get_auth_header(client)
    resp = client.post("/composer/posts", json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "Hello from composer",
        "scheduled_for": FUTURE,
    }, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["platform"] == "linkedin"
    assert data["status"] == "scheduled"
    assert data["body"] == "Hello from composer"
    assert "id" in data


def test_create_scheduled_post_free_user_forbidden(client, free_user):
    headers = get_auth_header(client, "free@createthrough.com")
    resp = client.post("/composer/posts", json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "Should fail",
        "scheduled_for": FUTURE,
    }, headers=headers)
    assert resp.status_code == 403


def test_create_no_connection_returns_400(client, premium_user):
    headers = get_auth_header(client)
    resp = client.post("/composer/posts", json={
        "platform": "instagram",
        "post_type": "image",
        "body": "No connection",
        "scheduled_for": FUTURE,
    }, headers=headers)
    assert resp.status_code == 400
    assert "instagram" in resp.json()["detail"].lower()


def test_list_scheduled_posts(client, premium_user, db):
    add_linkedin_connection(db, premium_user.id)
    headers = get_auth_header(client)
    client.post("/composer/posts", json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "Caption",
        "scheduled_for": FUTURE,
    }, headers=headers)
    resp = client.get("/composer/posts", headers=headers)
    assert resp.status_code == 200
    posts = resp.json()
    assert isinstance(posts, list)
    assert len(posts) >= 1


def test_patch_scheduled_post(client, premium_user, db):
    add_linkedin_connection(db, premium_user.id)
    headers = get_auth_header(client)
    create_resp = client.post("/composer/posts", json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "Original",
        "scheduled_for": FUTURE,
    }, headers=headers)
    post_id = create_resp.json()["id"]
    patch_resp = client.patch(f"/composer/posts/{post_id}", json={"body": "Updated"}, headers=headers)
    assert patch_resp.status_code == 200
    assert patch_resp.json()["body"] == "Updated"


def test_delete_scheduled_post(client, premium_user, db):
    add_linkedin_connection(db, premium_user.id)
    headers = get_auth_header(client)
    create_resp = client.post("/composer/posts", json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "To delete",
        "scheduled_for": FUTURE,
    }, headers=headers)
    post_id = create_resp.json()["id"]
    del_resp = client.delete(f"/composer/posts/{post_id}", headers=headers)
    assert del_resp.status_code == 204
    ids = [p["id"] for p in client.get("/composer/posts", headers=headers).json()]
    assert post_id not in ids


def test_cannot_patch_published_post(client, premium_user, db):
    from models.scheduled_post import ScheduledPost, ScheduledPostStatus, PostType
    add_linkedin_connection(db, premium_user.id)
    sp = ScheduledPost(
        user_id=premium_user.id, platform="linkedin", post_type=PostType.text,
        body="Published", scheduled_for=datetime.now(tz=timezone.utc),
        status=ScheduledPostStatus.published,
    )
    db.add(sp)
    db.commit()
    headers = get_auth_header(client)
    resp = client.patch(f"/composer/posts/{sp.id}", json={"body": "Nope"}, headers=headers)
    assert resp.status_code == 409


def test_create_scheduled_post_rejects_manual_only_linkedin(client, premium_user, db):
    """A LinkedIn row created by manual/CSV import has no OAuth token and must
    not be schedulable — the publisher could never succeed."""
    from datetime import datetime, timedelta, timezone
    db.add(PlatformConnection(user_id=premium_user.id, platform="linkedin", status="active"))
    db.commit()
    headers = get_auth_header(client)
    res = client.post("/composer/posts", headers=headers, json={
        "platform": "linkedin",
        "post_type": "text",
        "body": "hello",
        "scheduled_for": (datetime.now(tz=timezone.utc) + timedelta(hours=1)).isoformat(),
    })
    assert res.status_code == 400
    assert "publishing" in res.json()["detail"]
