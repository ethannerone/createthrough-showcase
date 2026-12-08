import stripe
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import User, Team, TeamMember, Tier, MemberStatus, ProcessedWebhookEvent
from services.email_service import send_payment_warning_email
from config import settings

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def _already_processed(db: Session, event_id: str | None) -> bool:
    """Idempotency guard: returns True if this Stripe event was already handled.
    Records unseen events so replays/duplicates become no-ops."""
    if not event_id:
        return False
    if db.query(ProcessedWebhookEvent).filter_by(event_id=event_id).first():
        return True
    return False


def _propagate_team_tier(db: Session, team_id: str, tier: Tier) -> None:
    from sqlalchemy import update as sa_update
    # Only active (accepted) members inherit the team tier.
    user_ids = [
        row[0]
        for row in db.query(TeamMember.user_id)
        .filter_by(team_id=team_id, status=MemberStatus.active)
        .all()
    ]
    if user_ids:
        db.execute(sa_update(User).where(User.id.in_(user_ids)).values(tier=tier))
        db.commit()


@router.post("/stripe", status_code=204)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig, settings.stripe_webhook_secret)
    except stripe.error.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Invalid signature")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payload")

    event_id = event.get("id")
    if _already_processed(db, event_id):
        return  # duplicate / replayed delivery — already handled

    obj = event["data"]["object"]

    if event["type"] in ("customer.subscription.created", "customer.subscription.updated"):
        customer_id = obj["customer"]
        subscription_id = obj["id"]
        status = obj["status"]

        if status not in ("active", "trialing"):
            return

        user = db.query(User).filter_by(stripe_customer_id=customer_id).first()
        if user:
            price_id = obj["items"]["data"][0]["price"]["id"]
            tier = Tier.team if price_id == settings.stripe_team_price_id else Tier.premium
            user.stripe_subscription_id = subscription_id
            user.tier = tier
            team_id = obj.get("metadata", {}).get("team_id")
            if team_id:
                team = db.query(Team).filter_by(id=team_id).first()
                if team:
                    team.stripe_subscription_id = subscription_id
                    _propagate_team_tier(db, team_id, tier)
            db.commit()

    elif event["type"] == "customer.subscription.deleted":
        subscription_id = obj["id"]
        user = db.query(User).filter_by(stripe_subscription_id=subscription_id).first()
        if user:
            team = db.query(Team).filter_by(stripe_subscription_id=subscription_id).first()
            if team:
                _propagate_team_tier(db, team.id, Tier.free)
            user.tier = Tier.free
            user.stripe_subscription_id = None
            db.commit()

    elif event["type"] == "invoice.payment_failed":
        customer_id = obj["customer"]
        user = db.query(User).filter_by(stripe_customer_id=customer_id).first()
        if user:
            try:
                send_payment_warning_email(user.email, user.name)
            except Exception:
                pass

    if event_id:
        db.add(ProcessedWebhookEvent(event_id=event_id, event_type=event["type"]))
        db.commit()
