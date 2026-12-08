from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from config import settings, _is_production
from routers import auth, users
from routers import billing, webhooks, teams, profiles
from routers import connections, posts, sync
from routers import analytics, topics, ideas, ai, team_analytics
from routers import composer
from routers import meta


@asynccontextmanager
async def lifespan(app):
    import os
    # In production the schema is managed by Alembic (`alembic upgrade head`).
    # Auto-create is only a convenience for local/dev and is skipped under tests.
    if not os.getenv("TESTING") and not _is_production():
        from database import engine
        from models import Base
        Base.metadata.create_all(bind=engine)
    yield


# The interactive docs publish a complete map of every route, parameter and
# schema. Useful in development, free reconnaissance in production.
_docs_enabled = not _is_production()

app = FastAPI(
    title="CreateThrough API",
    lifespan=lifespan,
    docs_url="/docs" if _docs_enabled else None,
    redoc_url="/redoc" if _docs_enabled else None,
    openapi_url="/openapi.json" if _docs_enabled else None,
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'"
        )
        if _is_production():
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains; preload"
            )
        return response


app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(billing.router)
app.include_router(webhooks.router)
app.include_router(teams.router)
app.include_router(profiles.router)
app.include_router(connections.router)
app.include_router(posts.router)
app.include_router(sync.router)
app.include_router(analytics.router)
app.include_router(topics.router)
app.include_router(ideas.router)
app.include_router(ai.router)
app.include_router(team_analytics.router)
app.include_router(composer.router)
app.include_router(meta.router)


@app.get("/health")
def health():
    return {"status": "ok"}
