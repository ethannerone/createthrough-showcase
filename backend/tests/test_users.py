def get_auth_header(client):
    res = client.post("/auth/session", json={"provider": "credentials",
                                              "email": "free@createthrough.com", "password": "password123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_patch_cadence_goal(client, free_user, db):
    headers = get_auth_header(client)
    res = client.patch("/users/me", json={"cadence_goal_per_week": 3}, headers=headers)
    assert res.status_code == 200
    assert res.json()["cadence_goal_per_week"] == 3
    db.refresh(free_user)
    assert free_user.cadence_goal_per_week == 3


def test_get_me_returns_cadence_goal(client, free_user):
    headers = get_auth_header(client)
    res = client.get("/users/me", headers=headers)
    assert "cadence_goal_per_week" in res.json()
    assert res.json()["cadence_goal_per_week"] == 1
