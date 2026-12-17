import asyncio
from typing import Any
from app.core.logging import logger
from app.db.session import AsyncSessionLocal
from app.services.job_service import job_service
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.discovery_tasks.crawl_job_source_task", bind=True, max_retries=3)
def crawl_job_source_task(self, source_name: str, board_token: str) -> dict[str, Any]:
    """
    Celery task to ingest and normalize postings from an external ATS board token.
    """
    async def _run() -> dict[str, Any]:
        async with AsyncSessionLocal() as session:
            try:
                summary = await job_service.ingest_from_source(
                    db=session,
                    source_name=source_name,
                    board_token=board_token,
                )
                await session.commit()
                return summary.model_dump()
            except Exception as exc:
                await session.rollback()
                logger.error(f"Discovery crawl task error: {str(exc)}", exc_info=True)
                raise exc

    try:
        return asyncio.run(_run())
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(name="app.workers.tasks.discovery_tasks.crawl_all_registered_sources_task")
def crawl_all_registered_sources_task() -> dict[str, Any]:
    """
    Periodic cron task to trigger ingestion across common high-yield tech company boards.
    """
    seed_boards = [
        ("greenhouse", "stripe"),
        ("greenhouse", "figma"),
        ("lever", "netflix"),
    ]
    dispatched = []
    for source_name, board_token in seed_boards:
        crawl_job_source_task.delay(source_name=source_name, board_token=board_token)
        dispatched.append(f"{source_name}:{board_token}")

    return {"status": "dispatched", "targets": dispatched}
