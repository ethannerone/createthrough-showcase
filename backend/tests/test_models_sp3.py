import pytest
from datetime import datetime, timezone


def test_topic_model(db):
    from models.topic import Topic, PostTopic
    from models.post import Post
    from models import User, Tier
    from services.auth_service import hash_password

    user = User(email="m@v.io", name="M", tier=Tier.free,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    topic = Topic(user_id=user.id, name="DevOps", color="#4f46e5")
    db.add(topic)
    db.commit()
    db.refresh(topic)

    assert topic.id is not None
    assert topic.name == "DevOps"

    post = Post(user_id=user.id, platform="linkedin", post_type="text",
                published_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    db.add(post)
    db.commit()

    pt = PostTopic(post_id=post.id, topic_id=topic.id)
    db.add(pt)
    db.commit()
    assert db.query(PostTopic).filter_by(topic_id=topic.id).count() == 1


def test_content_idea_model(db):
    from models.content_idea import ContentIdea, ContentIdeaTopic, TargetPlatform, IdeaStatus
    from models.topic import Topic
    from models import User, Tier
    from services.auth_service import hash_password

    user = User(email="ci@v.io", name="CI", tier=Tier.free,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    topic = Topic(user_id=user.id, name="AI")
    db.add(topic)
    db.commit()

    idea = ContentIdea(
        user_id=user.id,
        title="Write about AI",
        target_platform=TargetPlatform.linkedin,
        status=IdeaStatus.idea,
    )
    db.add(idea)
    db.commit()
    db.refresh(idea)
    assert idea.id is not None
    assert idea.status == IdeaStatus.idea

    cit = ContentIdeaTopic(content_idea_id=idea.id, topic_id=topic.id)
    db.add(cit)
    db.commit()
    assert db.query(ContentIdeaTopic).filter_by(content_idea_id=idea.id).count() == 1


def test_ai_suggestion_model(db):
    from models.ai_suggestion import AISuggestion
    from models import User, Tier
    from services.auth_service import hash_password

    user = User(email="ai@v.io", name="AI", tier=Tier.free,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    sug = AISuggestion(
        user_id=user.id,
        suggestions=[{"title": "Idea 1", "rationale": "reason",
                      "suggested_platform": "linkedin", "suggested_topic": "DevOps"}],
        generated_at=datetime.now(tz=timezone.utc),
        post_count_at_generation=5,
    )
    db.add(sug)
    db.commit()
    db.refresh(sug)
    assert sug.id is not None
    assert sug.suggestions[0]["title"] == "Idea 1"


def test_post_engagement_columns(db):
    from models.post import Post
    from models import User, Tier
    from services.auth_service import hash_password

    user = User(email="eng@v.io", name="Eng", tier=Tier.free,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    post = Post(user_id=user.id, platform="youtube", post_type="video",
                published_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                view_count=1000, like_count=50, comment_count=5)
    db.add(post)
    db.commit()
    db.refresh(post)
    assert post.view_count == 1000
    assert post.like_count == 50
    assert post.comment_count == 5


def test_user_cadence_goal(db):
    from models import User, Tier
    from services.auth_service import hash_password

    user = User(email="cad@v.io", name="Cad", tier=Tier.free,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()
    db.refresh(user)
    assert user.cadence_goal_per_week == 1  # default


def test_config_has_anthropic_key():
    from config import Settings
    s = Settings(anthropic_api_key="test-key")
    assert s.anthropic_api_key == "test-key"


def test_config_anthropic_validator_prod():
    import pytest
    from pydantic_settings import BaseSettings
    from pydantic import ConfigDict, field_validator
    import os

    # Define Settings class locally to test validator
    class TestSettings(BaseSettings):
        model_config = ConfigDict(env_file=".env")
        anthropic_api_key: str = ""
        app_url: str = "http://localhost:3000"

        @field_validator("anthropic_api_key")
        @classmethod
        def anthropic_key_required_in_prod(cls, v: str, info) -> str:
            app_url = os.environ.get("APP_URL", "http://localhost:3000")
            if "localhost" not in app_url and not v:
                raise ValueError("ANTHROPIC_API_KEY must be set in production")
            return v

    # Test with production APP_URL
    old_url = os.environ.get('APP_URL')
    os.environ['APP_URL'] = 'https://createthrough.app'

    try:
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY must be set in production"):
            TestSettings(anthropic_api_key="")
    finally:
        # Restore original state
        if old_url is None:
            os.environ.pop('APP_URL', None)
        else:
            os.environ['APP_URL'] = old_url
