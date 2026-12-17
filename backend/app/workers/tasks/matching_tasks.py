import asyncio
import uuid
from typing import Any
from app.core.logging import logger
from app.db.session import AsyncSessionLocal
from app.services.matching_service import matching_service
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.matching_tasks.recalculate_user_matches_task", bind=True)
def recalculate_user_matches_task(self, user_id_str: str) -> dict[str, Any]:
    """
    Celery task to recompute candidate matches when a profile or skills change.
    """
    async def _run() -> dict[str, Any]:
        async with AsyncSessionLocal() as session:
            try:
                user_id = uuid.UUID(user_id_str)
                res = await matching_service.recalculate_user_matches(session, user_id)
                await session.commit()
                return res.model_dump()
            except Exception as exc:
                await session.rollback()
                logger.error(f"Error recalculating user matches: {str(exc)}", exc_info=True)
                raise exc

    return asyncio.run(_run())
