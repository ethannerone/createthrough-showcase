from models import PublicProfile


def get_auth_header(client, email, password):
    res = client.post("/auth/session", json={
        "provider": "credentials", "email": email, "password": password
    })
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_patch_profile_creates_if_not_exists(client, free_user, db):
    headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.patch("/profiles/me", json={"slug": "freeuser", "bio": "Hello world"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["slug"] == "freeuser"
    assert res.json()["bio"] == "Hello world"


def test_patch_profile_duplicate_slug_returns_409(client, free_user, premium_user, db):
    p = PublicProfile(user_id=premium_user.id, slug="taken-slug")
    db.add(p)
    db.commit()
    headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.patch("/profiles/me", json={"slug": "taken-slug"}, headers=headers)
    assert res.status_code == 409


def test_get_public_profile_by_slug(client, free_user, db):
    p = PublicProfile(user_id=free_user.id, slug="myslug", is_public=True)
    db.add(p)
    db.commit()
    res = client.get("/profiles/myslug")
    assert res.status_code == 200
    assert res.json()["slug"] == "myslug"
    assert res.json()["user"]["name"] == "Free User"


def test_get_private_profile_returns_404(client, free_user, db):
    p = PublicProfile(user_id=free_user.id, slug="privateslug", is_public=False)
    db.add(p)
    db.commit()
    res = client.get("/profiles/privateslug")
    assert res.status_code == 404
