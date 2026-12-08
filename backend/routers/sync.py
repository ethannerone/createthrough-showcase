from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User
from models.connection import PlatformConnection
from routers.users import get_current_user
from tasks.sync import sync_platform_task

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/{platform}", status_code=202)
def trigger_sync(
    platform: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    if platform not in ("youtube", "instagram"):
        raise HTTPException(status_code=400, detail="Manual sync only supported for youtube and instagram")

    conn = db.query(PlatformConnection).filter_by(
        user_id=current_user.id,
        platform=platform,
        status="active",
    ).first()
    if not conn:
        raise HTTPException(status_code=404, detail=f"No active {platform} connection found")

    sync_platform_task.delay(current_user.id, platform)
    return {"message": f"Sync queued for {platform}"}
