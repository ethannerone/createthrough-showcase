# createthrough/backend/tests/test_ai_suggestions.py
import json
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from models.ai_suggestion import AISuggestion
from models.post import Post
from models.topic import Topic


def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


MOCK_SUGGESTIONS = [
    {"title": "Idea 1", "rationale": "reason", "suggested_platform": "linkedin", "suggested_topic": "DevOps"}
]


def _mock_anthropic_response():
    mock_msg = MagicMock()
    mock_msg.content = [MagicMock(text=json.dumps(MOCK_SUGGESTIONS))]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_msg
    return mock_client


def test_get_suggestions_generates_on_first_call(client, free_user, db):
    headers = get_auth_header(client)
    mock_redis = MagicMock()
    mock_redis.get.return_value = None

    with patch("routers.ai.get_redis", return_value=mock_redis), \
         patch("routers.ai.anthropic.Anthropic", return_value=_mock_anthropic_response()):
        res = client.get("/ai/suggestions", headers=headers)

    assert res.status_code == 200
    assert len(res.json()) == 1
    assert res.json()[0]["title"] == "Idea 1"
    row = db.query(AISuggestion).filter_by(user_id=free_user.id).first()
    assert row is not None
    mock_redis.setex.assert_called_once()


def test_get_suggestions_returns_cached_db_row(client, free_user, db):
    """If DB row exists, return it without calling Anthropic."""
    now = datetime.now(tz=timezone.utc)
    db.add(AISuggestion(
        user_id=free_user.id,
        suggestions=MOCK_SUGGESTIONS,
        generated_at=now,
        post_count_at_generation=0,
    ))
    db.commit()

    headers = get_auth_header(client)
    mock_redis = MagicMock()
    mock_redis.get.return_value = None  # no Redis hit, but DB row exists

    with patch("routers.ai.get_redis", return_value=mock_redis), \
         patch("routers.ai.anthropic.Anthropic") as mock_anthro:
        res = client.get("/ai/suggestions", headers=headers)
        mock_anthro.assert_not_called()

    assert res.status_code == 200
    assert res.json()[0]["title"] == "Idea 1"


def test_get_suggestions_returns_redis_cache(client, free_user):
    headers = get_auth_header(client)
    mock_redis = MagicMock()
    mock_redis.get.return_value = json.dumps(MOCK_SUGGESTIONS)

    with patch("routers.ai.get_redis", return_value=mock_redis), \
         patch("routers.ai.anthropic.Anthropic") as mock_anthro:
        res = client.get("/ai/suggestions", headers=headers)
        mock_anthro.assert_not_called()

    assert res.status_code == 200
    assert res.json()[0]["title"] == "Idea 1"


def test_refresh_suggestions(client, free_user, db):
    now = datetime.now(tz=timezone.utc)
    old_row = AISuggestion(
        user_id=free_user.id,
        suggestions=[{"title": "Old"}],
        generated_at=now,
        post_count_at_generation=0,
    )
    db.add(old_row)
    db.commit()

    headers = get_auth_header(client)
    mock_redis = MagicMock()

    with patch("routers.ai.get_redis", return_value=mock_redis), \
         patch("routers.ai.anthropic.Anthropic", return_value=_mock_anthropic_response()):
        res = client.post("/ai/suggestions/refresh", headers=headers)

    assert res.status_code == 200
    assert res.json()[0]["title"] == "Idea 1"
    mock_redis.delete.assert_called_once()
    new_row = db.query(AISuggestion).filter_by(user_id=free_user.id).first()
    assert new_row.suggestions[0]["title"] == "Idea 1"


def test_get_suggestions_anthropic_failure_returns_502(client, free_user):
    headers = get_auth_header(client)
    mock_redis = MagicMock()
    mock_redis.get.return_value = None
    mock_client = MagicMock()
    mock_client.messages.create.side_effect = Exception("API error")

    with patch("routers.ai.get_redis", return_value=mock_redis), \
         patch("routers.ai.anthropic.Anthropic", return_value=mock_client):
        res = client.get("/ai/suggestions", headers=headers)

    assert res.status_code == 502


def test_suggestions_require_auth(client):
    assert client.get("/ai/suggestions").status_code == 401
