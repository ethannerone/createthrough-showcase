from unittest.mock import patch


def get_auth_header(client, email, password):
    res = client.post("/auth/session", json={
        "provider": "credentials", "email": email, "password": password
    })
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_checkout_requires_auth(client):
    res = client.post("/billing/checkout", json={"plan": "premium"})
    assert res.status_code == 401


def test_checkout_without_stripe_configured_returns_503(client, free_user):
    headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.post("/billing/checkout", json={"plan": "premium"}, headers=headers)
    assert res.status_code == 503


def test_checkout_returns_url_when_stripe_configured(client, free_user, db):
    with patch("routers.billing.get_or_create_customer", return_value="cus_mock"), \
         patch("routers.billing.create_checkout_session", return_value="https://checkout.stripe.com/mock"), \
         patch("routers.billing.settings") as mock_settings:
        mock_settings.stripe_premium_price_id = "price_mock"
        mock_settings.stripe_team_price_id = "price_team_mock"
        mock_settings.app_url = "http://localhost:3000"
        headers = get_auth_header(client, "free@createthrough.com", "password123")
        res = client.post("/billing/checkout", json={"plan": "premium"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["url"] == "https://checkout.stripe.com/mock"


def test_portal_without_customer_id_returns_400(client, free_user):
    headers = get_auth_header(client, "free@createthrough.com", "password123")
    res = client.post("/billing/portal", headers=headers)
    assert res.status_code == 400
