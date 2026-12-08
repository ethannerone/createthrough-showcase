import os
os.environ["TESTING"] = "1"

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from models import User
from services.auth_service import verify_password


def test_forgot_password_sets_token(client, free_user, db):
    res = client.post("/auth/forgot-password", json={"email": free_user.email})
    assert res.status_code == 204
    db.refresh(free_user)
    assert free_user.reset_token is not None
    assert free_user.reset_sent_at is not None


def test_forgot_password_unknown_email_still_returns_204(client, free_user):
    """Must not reveal whether an address is registered."""
    res = client.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    assert res.status_code == 204


def test_reset_password_changes_password_and_consumes_token(client, free_user, db):
    client.post("/auth/forgot-password", json={"email": free_user.email})
    db.refresh(free_user)
    token = free_user.reset_token

    res = client.post("/auth/reset-password", json={"token": token, "password": "brand-new-password"})
    assert res.status_code == 204

    db.refresh(free_user)
    assert verify_password("brand-new-password", free_user.password_hash)
    assert free_user.reset_token is None
    assert free_user.reset_sent_at is None
    # Reaching the inbox proves control of the address.
    assert free_user.email_verified is True

    # Token is single use.
    again = client.post("/auth/reset-password", json={"token": token, "password": "another-password"})
    assert again.status_code == 404


def test_reset_password_rejects_expired_token(client, free_user, db):
    client.post("/auth/forgot-password", json={"email": free_user.email})
    db.refresh(free_user)
    free_user.reset_sent_at = datetime.now(tz=timezone.utc) - timedelta(hours=2)
    db.commit()

    res = client.post("/auth/reset-password", json={
        "token": free_user.reset_token, "password": "brand-new-password"
    })
    assert res.status_code == 410


def test_reset_password_rejects_unknown_token(client, free_user):
    res = client.post("/auth/reset-password", json={"token": "nope", "password": "brand-new-password"})
    assert res.status_code == 404


def test_reset_password_enforces_minimum_length(client, free_user, db):
    client.post("/auth/forgot-password", json={"email": free_user.email})
    db.refresh(free_user)
    res = client.post("/auth/reset-password", json={"token": free_user.reset_token, "password": "a"})
    assert res.status_code == 422


def test_login_works_with_new_password(client, free_user, db):
    client.post("/auth/forgot-password", json={"email": free_user.email})
    db.refresh(free_user)
    client.post("/auth/reset-password", json={
        "token": free_user.reset_token, "password": "brand-new-password"
    })

    ok = client.post("/auth/session", json={
        "provider": "credentials", "email": free_user.email, "password": "brand-new-password"
    })
    assert ok.status_code == 200

    stale = client.post("/auth/session", json={
        "provider": "credentials", "email": free_user.email, "password": "password123"
    })
    assert stale.status_code == 401
