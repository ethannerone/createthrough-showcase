"""Hard-deletion of a user account and everything owned by it.

Required by Google and Meta platform policy, and by GDPR/CCPA erasure requests.
Deletion is immediate and irreversible — there is no soft-delete flag, because a
retained row is not erasure.

Ordering matters: rows are removed child-first so foreign keys stay satisfied on
databases that enforce them (Postgres always; SQLite only with
``PRAGMA foreign_keys=ON``, which ``database.py`` sets).
"""
import logging

from sqlalchemy.orm import Session

from models import Tier, User
from models.ai_suggestion import AISuggestion
from models.connection import PlatformConnection
from models.content_idea import ContentIdea
from models.post import Post
from models.profile import PublicProfile
from models.scheduled_post import ScheduledPost
from models.team import Team, TeamMember
from models.topic import Topic

logger = logging.getLogger(__name__)


def _bulk_delete(db: Session, model, **filters) -> None:
    db.query(model).filter_by(**filters).delete(synchronize_session=False)


def delete_user_account(user: User, db: Session) -> None:
    user_id = user.id

    # 1. Cancel billing first. A failure here must not block erasure — the user
    #    asked to be deleted, and a dangling subscription is recoverable by hand
    #    whereas a half-deleted account is not.
    if user.stripe_subscription_id:
        try:
            from services.stripe_service import cancel_subscription
            cancel_subscription(user.stripe_subscription_id)
        except Exception:
            logger.exception("Stripe cancellation failed during deletion of user %s", user_id)

    # 2. Teams this user owns are dissolved. Members whose tier came from the
    #    team are put back on free so they don't keep paid access for free.
    owned_teams = db.query(Team).filter_by(owner_id=user_id).all()
    for team in owned_teams:
        if team.stripe_subscription_id:
            try:
                from services.stripe_service import cancel_subscription
                cancel_subscription(team.stripe_subscription_id)
            except Exception:
                logger.exception("Stripe cancellation failed for team %s", team.id)

        member_ids = [
            row.user_id
            for row in db.query(TeamMember).filter_by(team_id=team.id).all()
            if row.user_id != user_id
        ]
        if member_ids:
            for member in db.query(User).filter(User.id.in_(member_ids)).all():
                if member.tier == Tier.team:
                    member.tier = Tier.free
        _bulk_delete(db, TeamMember, team_id=team.id)

    # 3. This user's own membership in teams owned by others.
    _bulk_delete(db, TeamMember, user_id=user_id)

    # 4. Content. Scheduled posts first (they reference content ideas), then
    #    ideas, posts and topics. The join tables have ON DELETE CASCADE.
    _bulk_delete(db, ScheduledPost, user_id=user_id)
    _bulk_delete(db, AISuggestion, user_id=user_id)
    _bulk_delete(db, ContentIdea, user_id=user_id)
    _bulk_delete(db, Post, user_id=user_id)
    _bulk_delete(db, Topic, user_id=user_id)

    # 5. Connections hold encrypted OAuth tokens — these must go.
    _bulk_delete(db, PlatformConnection, user_id=user_id)
    _bulk_delete(db, PublicProfile, user_id=user_id)

    for team in owned_teams:
        db.delete(team)

    db.delete(user)
    db.commit()
    logger.info("Deleted account %s and all associated data", user_id)
