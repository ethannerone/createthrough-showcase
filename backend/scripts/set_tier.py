"""Set a user's tier. Run inside a task shell: python scripts/set_tier.py you@example.com premium

Stripe webhooks are the only other writer of this column, so a tier set here is
overwritten if that user later completes or cancels a real subscription.
"""
import sys

from database import SessionLocal
from models.user import Tier, User

if len(sys.argv) != 3:
    sys.exit("usage: set_tier.py <email> <free|premium|team>")

email, tier_name = sys.argv[1], sys.argv[2]

try:
    tier = Tier(tier_name)
except ValueError:
    sys.exit(f"tier must be one of: {', '.join(t.value for t in Tier)}")

db = SessionLocal()
try:
    user = db.query(User).filter_by(email=email).first()
    if user is None:
        sys.exit(f"no user with email {email}")
    previous = user.tier.value
    user.tier = tier
    db.commit()
    print(f"{email}: {previous} -> {tier.value}")
finally:
    db.close()
