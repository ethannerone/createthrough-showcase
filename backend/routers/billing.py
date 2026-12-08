import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict
from typing import Annotated, Literal
from database import get_db
from models import User, Team
from routers.users import get_current_user
from services.stripe_service import get_or_create_customer, create_checkout_session, create_portal_session
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/billing", tags=["billing"])


class CheckoutRequest(BaseModel):
    plan: Literal["premium", "team"]


class CheckoutResponse(BaseModel):
    url: str


@router.post("/checkout", response_model=CheckoutResponse)
def checkout(
    body: CheckoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    price_id = (
        settings.stripe_premium_price_id
        if body.plan == "premium"
        else settings.stripe_team_price_id
    )
    if not price_id:
        raise HTTPException(status_code=503, detail="Stripe not configured")
    # A product ID (prod_...) is easy to copy in place of a price ID, and Stripe
    # rejects it with an error that reaches the user as a generic failure.
    if not price_id.startswith("price_"):
        logger.error(
            "Stripe price ID for plan %r is %r, which is not a price ID. "
            "Price IDs start with 'price_'; 'prod_' is the product.",
            body.plan,
            price_id,
        )
        raise HTTPException(status_code=503, detail="Stripe not configured")

    customer_id = current_user.stripe_customer_id
    if not customer_id:
        customer_id = get_or_create_customer(current_user.id, current_user.email, current_user.name)
        current_user.stripe_customer_id = customer_id
        db.commit()

    subscription_metadata = {}
    if body.plan == "team":
        team = db.query(Team).filter_by(owner_id=current_user.id).first()
        if team:
            subscription_metadata = {"team_id": team.id}

    url = create_checkout_session(
        customer_id=customer_id,
        price_id=price_id,
        success_url=f"{settings.app_url}/settings?checkout=success",
        cancel_url=f"{settings.app_url}/settings?checkout=cancelled",
        subscription_metadata=subscription_metadata,
    )
    return {"url": url}


@router.post("/portal", response_model=CheckoutResponse)
def portal(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if not current_user.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No billing account found")
    url = create_portal_session(
        customer_id=current_user.stripe_customer_id,
        return_url=f"{settings.app_url}/settings",
    )
    return {"url": url}
