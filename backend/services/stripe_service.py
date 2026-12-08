import stripe
from config import settings

stripe.api_key = settings.stripe_secret_key


def get_or_create_customer(user_id: str, email: str, name: str) -> str:
    customers = stripe.Customer.list(email=email, limit=1)
    if customers.data:
        return customers.data[0].id
    customer = stripe.Customer.create(
        email=email,
        name=name,
        metadata={"createthrough_user_id": user_id},
    )
    return customer.id


def create_checkout_session(
    customer_id: str,
    price_id: str,
    success_url: str,
    cancel_url: str,
    subscription_metadata: dict | None = None,
) -> str:
    session = stripe.checkout.Session.create(
        customer=customer_id,
        payment_method_types=["card"],
        line_items=[{"price": price_id, "quantity": 1}],
        mode="subscription",
        success_url=success_url,
        cancel_url=cancel_url,
        subscription_data={"metadata": subscription_metadata or {}},
    )
    return session.url


def create_portal_session(customer_id: str, return_url: str) -> str:
    session = stripe.billing_portal.Session.create(
        customer=customer_id,
        return_url=return_url,
    )
    return session.url


def cancel_subscription(subscription_id: str) -> None:
    """Cancel immediately. The Stripe customer is deliberately left in place so
    past invoices remain available for tax and accounting records."""
    stripe.Subscription.cancel(subscription_id)
