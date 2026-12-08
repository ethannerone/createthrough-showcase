from models import User, Tier
from services.auth_service import hash_password


def get_auth_header(client, email, password):
    res = client.post("/auth/session", json={
        "provider": "credentials", "email": email, "password": password
    })
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_create_team(client, premium_user):
    headers = get_auth_header(client, "premium@createthrough.com", "password123")
    res = client.post("/teams", json={"name": "Acme Team"}, headers=headers)
    assert res.status_code == 201
    assert res.json()["name"] == "Acme Team"
    assert res.json()["owner_id"] == premium_user.id


def test_create_team_requires_auth(client):
    res = client.post("/teams", json={"name": "Acme"})
    assert res.status_code == 401


def test_add_member_invites_without_changing_tier(client, premium_user, free_user, db):
    """An invite must NOT change the invitee's tier until they accept (H6 consent)."""
    headers = get_auth_header(client, "premium@createthrough.com", "password123")
    team_res = client.post("/teams", json={"name": "Test Team"}, headers=headers)
    team_id = team_res.json()["id"]

    res = client.post(f"/teams/{team_id}/members",
                      json={"email": "free@createthrough.com"},
                      headers=headers)
    assert res.status_code == 201
    assert res.json()["status"] == "invited"
    db.refresh(free_user)
    assert free_user.tier == Tier.free  # unchanged until accepted


def test_member_accepts_invite_and_gets_team_tier(client, premium_user, free_user, db):
    owner_headers = get_auth_header(client, "premium@createthrough.com", "password123")
    team_res = client.post("/teams", json={"name": "Test Team"}, headers=owner_headers)
    team_id = team_res.json()["id"]
    client.post(f"/teams/{team_id}/members", json={"email": "free@createthrough.com"}, headers=owner_headers)

    invitee_headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.post(f"/teams/{team_id}/members/accept", headers=invitee_headers)
    assert res.status_code == 204
    db.refresh(free_user)
    assert free_user.tier == Tier.team


def test_accept_without_invite_returns_404(client, premium_user, free_user, db):
    owner_headers = get_auth_header(client, "premium@createthrough.com", "password123")
    team_res = client.post("/teams", json={"name": "Test Team"}, headers=owner_headers)
    team_id = team_res.json()["id"]
    invitee_headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.post(f"/teams/{team_id}/members/accept", headers=invitee_headers)
    assert res.status_code == 404


def test_remove_active_member_downgrades_to_free(client, premium_user, free_user, db):
    headers = get_auth_header(client, "premium@createthrough.com", "password123")
    team_res = client.post("/teams", json={"name": "Test Team"}, headers=headers)
    team_id = team_res.json()["id"]
    client.post(f"/teams/{team_id}/members", json={"email": "free@createthrough.com"}, headers=headers)
    invitee_headers = get_auth_header(client, "free@createthrough.com", "password123")
    client.post(f"/teams/{team_id}/members/accept", headers=invitee_headers)

    res = client.delete(f"/teams/{team_id}/members/{free_user.id}", headers=headers)
    assert res.status_code == 204
    db.refresh(free_user)
    assert free_user.tier == Tier.free


def test_only_owner_can_add_members(client, free_user, premium_user, db):
    owner_headers = get_auth_header(client, "premium@createthrough.com", "password123")
    team_res = client.post("/teams", json={"name": "Owner Team"}, headers=owner_headers)
    team_id = team_res.json()["id"]

    other = User(email="other@createthrough.com", name="Other", tier=Tier.free,
                 email_verified=True, password_hash=hash_password("pass123"))
    db.add(other)
    db.commit()
    other_headers = get_auth_header(client, "other@createthrough.com", "pass123")
    res = client.post(f"/teams/{team_id}/members", json={"email": "free@createthrough.com"},
                      headers=other_headers)
    assert res.status_code == 403
