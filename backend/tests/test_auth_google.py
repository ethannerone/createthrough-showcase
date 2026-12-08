"""The /auth/session Google path must not trust caller-supplied identity."""

import pytest
from fastapi import HTTPException

from services.google_identity import verify_google_id_token


def test_rejects_request_with_no_token(monkeypatch):
    import services.google_identity as gi

    monkeypatch.setattr(gi.settings, "google_client_id", "client-123")
    with pytest.raises(HTTPException) as exc:
        verify_google_id_token(None)
    assert exc.value.status_code == 401


def test_fails_closed_when_client_id_unset(monkeypatch):
    """With no audience to pin to, a token minted for another app would pass."""
    import services.google_identity as gi

    monkeypatch.setattr(gi.settings, "google_client_id", "")
    with pytest.raises(HTTPException) as exc:
        verify_google_id_token("any.token.here")
    assert exc.value.status_code == 503


def test_rejects_unverified_google_email(monkeypatch):
    import services.google_identity as gi

    monkeypatch.setattr(gi.settings, "google_client_id", "client-123")
    monkeypatch.setattr(
        gi.google_id_token,
        "verify_oauth2_token",
        lambda *a, **k: {
            "iss": "https://accounts.google.com",
            "sub": "1",
            "email": "victim@example.com",
            "email_verified": False,
        },
    )
    with pytest.raises(HTTPException) as exc:
        verify_google_id_token("t")
    assert exc.value.status_code == 401


def test_accepts_a_verified_token(monkeypatch):
    import services.google_identity as gi

    monkeypatch.setattr(gi.settings, "google_client_id", "client-123")
    monkeypatch.setattr(
        gi.google_id_token,
        "verify_oauth2_token",
        lambda *a, **k: {
            "iss": "https://accounts.google.com",
            "sub": "abc",
            "email": "real@example.com",
            "email_verified": True,
            "name": "Real Person",
        },
    )
    claims = verify_google_id_token("t")
    assert claims["sub"] == "abc"
