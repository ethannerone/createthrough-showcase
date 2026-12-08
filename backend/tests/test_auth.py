from services.auth_service import (
    hash_password, verify_password, create_access_token, decode_token, create_verification_token
)
from jose import JWTError
import pytest


def test_hash_and_verify_password():
    hashed = hash_password("mysecret")
    assert verify_password("mysecret", hashed)
    assert not verify_password("wrong", hashed)


def test_hash_is_not_plaintext():
    hashed = hash_password("mysecret")
    assert hashed != "mysecret"


def test_create_and_decode_token():
    token = create_access_token("user-123")
    assert decode_token(token) == "user-123"


def test_decode_invalid_token_raises():
    with pytest.raises(JWTError):
        decode_token("not.a.valid.token")


def test_verification_token_is_url_safe():
    token = create_verification_token()
    assert len(token) >= 32
    assert " " not in token


def test_expired_token_raises():
    from datetime import datetime, timezone, timedelta
    from jose import jwt
    from config import settings
    past = datetime.now(tz=timezone.utc) - timedelta(seconds=1)
    token = jwt.encode({"sub": "user-1", "exp": past}, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(JWTError):
        decode_token(token)


def test_signup_creates_user(client, db):
    res = client.post("/auth/signup", json={
        "email": "new@createthrough.com",
        "password": "secure123",
        "name": "New User",
    })
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "new@createthrough.com"
    assert body["tier"] == "free"
    assert "password_hash" not in body


def test_signup_rejects_short_password(client):
    res = client.post("/auth/signup", json={
        "email": "weak@createthrough.com",
        "password": "x",
        "name": "Weak",
    })
    assert res.status_code == 422


def test_signup_duplicate_email_returns_409(client, free_user):
    res = client.post("/auth/signup", json={
        "email": "free@createthrough.com",
        "password": "secure123",
        "name": "Dupe",
    })
    assert res.status_code == 409


def test_session_email_returns_token(client, free_user):
    res = client.post("/auth/session", json={
        "provider": "credentials",
        "email": "free@createthrough.com",
        "password": "password123",
    })
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_session_wrong_password_returns_401(client, free_user):
    res = client.post("/auth/session", json={
        "provider": "credentials",
        "email": "free@createthrough.com",
        "password": "wrongpassword",
    })
    assert res.status_code == 401


def _fake_google(monkeypatch, claims):
    """Stand in for Google's signature check; everything after it is real."""
    import services.google_identity as gi

    monkeypatch.setattr(gi.settings, "google_client_id", "client-123")
    monkeypatch.setattr(gi.google_id_token, "verify_oauth2_token", lambda *a, **k: claims)


def test_session_google_rejects_caller_supplied_identity(client, db, free_user, monkeypatch):
    """The old request shape: claim to be someone by email, with no token.
    This used to return a session for that account."""
    import services.google_identity as gi
    from models import User

    monkeypatch.setattr(gi.settings, "google_client_id", "client-123")
    res = client.post("/auth/session", json={
        "provider": "google",
        "google_id": "attacker",
        "email": "free@createthrough.com",
    })
    assert res.status_code == 401
    assert "access_token" not in res.json()
    db.expire_all()
    assert db.query(User).filter_by(email="free@createthrough.com").one().google_id is None


def test_session_google_creates_user_from_verified_claims(client, db, monkeypatch):
    from models import User

    _fake_google(monkeypatch, {
        "iss": "https://accounts.google.com",
        "sub": "g-uid-123",
        "email": "google@createthrough.com",
        "email_verified": True,
        "name": "Google User",
        "picture": "https://example.com/avatar.jpg",
    })
    res = client.post("/auth/session", json={"provider": "google", "id_token": "signed"})
    assert res.status_code == 200
    assert "access_token" in res.json()
    user = db.query(User).filter_by(google_id="g-uid-123").one()
    assert user.email == "google@createthrough.com"
    assert user.email_verified is True


def test_session_google_links_existing_account_by_verified_email(client, db, free_user, monkeypatch):
    from models import User

    _fake_google(monkeypatch, {
        "iss": "accounts.google.com",
        "sub": "g-uid-456",
        "email": "free@createthrough.com",
        "email_verified": True,
    })
    res = client.post("/auth/session", json={"provider": "google", "id_token": "signed"})
    assert res.status_code == 200
    assert res.json()["user"]["id"] == free_user.id
    db.expire_all()
    assert db.query(User).filter_by(email="free@createthrough.com").one().google_id == "g-uid-456"


def test_get_me_returns_user(client, free_user):
    login = client.post("/auth/session", json={
        "provider": "credentials",
        "email": "free@createthrough.com",
        "password": "password123",
    })
    token = login.json()["access_token"]
    res = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "free@createthrough.com"


def test_get_me_without_token_returns_401(client):
    res = client.get("/users/me")
    assert res.status_code == 401


def test_patch_me_updates_name(client, free_user):
    login = client.post("/auth/session", json={
        "provider": "credentials",
        "email": "free@createthrough.com",
        "password": "password123",
    })
    token = login.json()["access_token"]
    res = client.patch("/users/me", json={"name": "Updated Name"},
                       headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["name"] == "Updated Name"


def test_verify_email_with_valid_token(client, db):
    from services.auth_service import create_verification_token
    token = create_verification_token()
    from models import User, Tier
    user = User(email="unverified@createthrough.com", name="Unverified",
                tier=Tier.free, email_verified=False, verification_token=token)
    db.add(user)
    db.commit()
    res = client.post(f"/auth/verify-email?token={token}")
    assert res.status_code == 204
    db.refresh(user)
    assert user.email_verified is True
    assert user.verification_token is None


def test_verify_email_with_invalid_token_returns_404(client):
    res = client.post("/auth/verify-email?token=badtoken")
    assert res.status_code == 404
