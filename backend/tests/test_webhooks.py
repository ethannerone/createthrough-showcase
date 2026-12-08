import json
import stripe
from unittest.mock import patch
from models import Tier


def make_webhook_event(event_type: str, obj: dict) -> dict:
    return {"type": event_type, "data": {"object": obj}}


def post_webhook(client, event: dict):
    with patch("routers.webhooks.stripe.Webhook.construct_event", return_value=event):
        return client.post(
            "/webhooks/stripe",
            content=json.dumps(event),
            headers={"stripe-signature": "mock-sig", "content-type": "application/json"},
        )


def test_subscription_created_sets_premium_tier(client, free_user, db):
    free_user.stripe_customer_id = "cus_test"
    db.commit()
    event = make_webhook_event("customer.subscription.created", {
        "id": "sub_new",
        "customer": "cus_test",
        "status": "active",
        "items": {"data": [{"price": {"id": "price_premium"}}]},
    })
    with patch("routers.webhooks.settings") as mock_settings:
        mock_settings.stripe_webhook_secret = "whsec_test"
        mock_settings.stripe_team_price_id = "price_team"
        res = post_webhook(client, event)
    assert res.status_code == 204
    db.refresh(free_user)
    assert free_user.tier == Tier.premium
    assert free_user.stripe_subscription_id == "sub_new"


def test_subscription_deleted_downgrades_to_free(client, premium_user, db):
    event = make_webhook_event("customer.subscription.deleted", {
        "id": "sub_test123",
        "customer": "cus_test123",
    })
    with patch("routers.webhooks.stripe.Webhook.construct_event", return_value=event):
        res = client.post(
            "/webhooks/stripe",
            content=json.dumps(event),
            headers={"stripe-signature": "mock-sig", "content-type": "application/json"},
        )
    assert res.status_code == 204
    db.refresh(premium_user)
    assert premium_user.tier == Tier.free
    assert premium_user.stripe_subscription_id is None


def test_duplicate_event_is_ignored(client, free_user, db):
    from models import ProcessedWebhookEvent
    free_user.stripe_customer_id = "cus_idem"
    db.commit()
    event = {
        "id": "evt_dup_1",
        "type": "customer.subscription.created",
        "data": {"object": {
            "id": "sub_idem",
            "customer": "cus_idem",
            "status": "active",
            "items": {"data": [{"price": {"id": "price_premium"}}]},
        }},
    }
    with patch("routers.webhooks.settings") as mock_settings:
        mock_settings.stripe_webhook_secret = "whsec_test"
        mock_settings.stripe_team_price_id = "price_team"
        res1 = post_webhook(client, event)
        res2 = post_webhook(client, event)
    assert res1.status_code == 204
    assert res2.status_code == 204  # replay accepted but no-op
    rows = db.query(ProcessedWebhookEvent).filter_by(event_id="evt_dup_1").all()
    assert len(rows) == 1


def test_invalid_signature_returns_400(client):
    with patch("routers.webhooks.stripe.Webhook.construct_event",
               side_effect=stripe.error.SignatureVerificationError("bad sig", "sig")):
        res = client.post("/webhooks/stripe", content="{}", headers={"stripe-signature": "bad"})
    assert res.status_code == 400
