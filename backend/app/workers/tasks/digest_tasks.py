import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import logger
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.repositories.match_repo import match_repo
from app.schemas.notification import NotificationCreateRequest
from app.services.notification_service import notification_service
from app.workers.celery_app import celery_app


async def _generate_daily_digests(session: AsyncSession | None = None) -> dict[str, int]:
    digests_sent = 0
    
    async def _process(db: AsyncSession) -> int:
        nonlocal digests_sent
        result = await db.execute(select(User).where(User.is_active == True))
        users = result.scalars().all()

        for user in users:
            matches, count = await match_repo.get_user_matches(
                db, user.id, min_score=75.0, status="unseen", skip=0, limit=3
            )
            if matches:
                job_titles = [m.job.title for m in matches if m.job]
                company_names = [m.job.company for m in matches if m.job]
                summary = f"Found {len(matches)} new high-compatibility roles for you: " + ", ".join(
                    [f"{t} at {c}" for t, c in zip(job_titles, company_names)]
                )

                await notification_service.send_notification(
                    db=db,
                    request=NotificationCreateRequest(
                        user_id=user.id,
                        title=f"Daily Radar Digest: {len(matches)} High Matches",
                        message=summary,
                        priority="normal",
                        type="daily_digest",
                        payload={"top_job_ids": [str(m.job_id) for m in matches]},
                    ),
                )
                digests_sent += 1

        await db.commit()
        return digests_sent

    if session is not None:
        await _process(session)
    else:
        async with AsyncSessionLocal() as db:
            await _process(db)

    logger.info(f"Daily digest batch dispatch completed: {digests_sent} digests sent.")
    return {"digests_sent": digests_sent}


@celery_app.task(name="app.workers.tasks.digest_tasks.generate_daily_digests_task", queue="notifications")
def generate_daily_digests_task() -> dict[str, int]:
    logger.info("Executing scheduled generate_daily_digests_task")
    return asyncio.run(_generate_daily_digests())
