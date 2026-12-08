import io
import zipfile
import csv
import pytest
from models.connection import PlatformConnection
from models.post import Post


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials", "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def make_zip(rows: list[dict]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        csv_buf = io.StringIO()
        writer = csv.DictWriter(csv_buf, fieldnames=["Date", "ShareLink", "ShareCommentary", "ShareMediaCategory"])
        writer.writeheader()
        writer.writerows(rows)
        zf.writestr("Shares.csv", csv_buf.getvalue())
    return buf.getvalue()


def test_manual_linkedin_post_creates_post(client, free_user, db):
    headers = get_auth_header(client)
    res = client.post("/connect/linkedin/posts", json={
        "title": "My Article",
        "content": "This is my LinkedIn post content",
        "post_type": "article",
        "published_at": "2026-01-15T09:00:00+00:00",
    }, headers=headers)
    assert res.status_code == 201
    body = res.json()
    assert body["platform"] == "linkedin"
    assert body["title"] == "My Article"
    assert body["post_type"] == "article"

    # Connection row created for linkedin
    conn = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="linkedin").first()
    assert conn is not None


def test_manual_linkedin_requires_auth(client, free_user):
    res = client.post("/connect/linkedin/posts", json={
        "content": "test",
        "post_type": "text",
        "published_at": "2026-01-15T09:00:00+00:00",
    })
    assert res.status_code == 401


def test_linkedin_zip_import(client, free_user, db):
    rows = [
        {"Date": "2026-01-10T09:00:00", "ShareLink": "", "ShareCommentary": "Post 1", "ShareMediaCategory": "NONE"},
        {"Date": "2026-01-11T10:00:00", "ShareLink": "https://lnkd.in/x", "ShareCommentary": "Post 2", "ShareMediaCategory": "ARTICLE"},
        {"Date": "2026-01-12T11:00:00", "ShareLink": "", "ShareCommentary": "Post 3", "ShareMediaCategory": "IMAGE"},
    ]
    zip_bytes = make_zip(rows)
    headers = get_auth_header(client)

    res = client.post(
        "/connect/linkedin/import",
        files={"file": ("linkedin_export.zip", zip_bytes, "application/zip")},
        headers=headers,
    )
    assert res.status_code == 200
    assert res.json()["imported"] == 3

    posts = db.query(Post).filter_by(user_id=free_user.id, platform="linkedin").all()
    assert len(posts) == 3


def test_linkedin_zip_duplicate_import_skipped(client, free_user, db):
    rows = [{"Date": "2026-01-10T09:00:00", "ShareLink": "", "ShareCommentary": "Same post", "ShareMediaCategory": "NONE"}]
    zip_bytes = make_zip(rows)
    headers = get_auth_header(client)

    # Import twice
    client.post("/connect/linkedin/import", files={"file": ("export.zip", zip_bytes, "application/zip")}, headers=headers)
    res = client.post("/connect/linkedin/import", files={"file": ("export.zip", zip_bytes, "application/zip")}, headers=headers)
    assert res.status_code == 200
    assert res.json()["imported"] == 0  # duplicate skipped

    posts = db.query(Post).filter_by(user_id=free_user.id, platform="linkedin").all()
    assert len(posts) == 1


def test_linkedin_import_bad_zip_returns_422(client, free_user):
    headers = get_auth_header(client)
    res = client.post(
        "/connect/linkedin/import",
        files={"file": ("bad.zip", b"not a zip", "application/zip")},
        headers=headers,
    )
    assert res.status_code == 422
