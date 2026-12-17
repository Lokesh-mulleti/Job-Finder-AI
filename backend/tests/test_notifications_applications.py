import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.job import Job
from app.models.user import User
from app.repositories.job_repo import job_repo
from app.schemas.job import NormalizedJob
from app.schemas.notification import NotificationCreateRequest
from app.services.notification_service import notification_service


@pytest.mark.asyncio
async def test_notifications_lifecycle(
    async_client: AsyncClient,
    test_user: User,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    """
    Test sending in-app notifications, querying unread count, marking as read, and deleting.
    """
    # 1. Dispatch 2 notifications
    await notification_service.send_notification(
        db=db_session,
        request=NotificationCreateRequest(
            user_id=test_user.id,
            title="Instant High Match Found: Senior AI Engineer",
            message="Your profile scored 94% compatibility with Stripe.",
            priority="critical",
            type="instant_match",
        ),
    )
    await notification_service.send_notification(
        db=db_session,
        request=NotificationCreateRequest(
            user_id=test_user.id,
            title="Daily Digest Ready",
            message="5 new matching roles discovered today.",
            priority="normal",
            type="daily_digest",
        ),
    )
    await db_session.commit()

    # 2. Get unread count
    count_res = await async_client.get(
        "/api/v1/notifications/unread-count", headers=auth_headers
    )
    assert count_res.status_code == 200
    assert count_res.json()["unread_count"] >= 2

    # 3. List notifications
    list_res = await async_client.get(
        "/api/v1/notifications?unread_only=true", headers=auth_headers
    )
    assert list_res.status_code == 200
    data = list_res.json()
    assert data["total"] >= 2
    first_notif_id = data["items"][0]["id"]

    # 4. Mark single notification as read
    read_res = await async_client.put(
        f"/api/v1/notifications/{first_notif_id}/read", headers=auth_headers
    )
    assert read_res.status_code == 200
    assert read_res.json()["status"] == "read"

    # 5. Mark all as read
    read_all_res = await async_client.put(
        "/api/v1/notifications/read-all", headers=auth_headers
    )
    assert read_all_res.status_code == 200
    assert read_all_res.json()["updated"] >= 1

    # 6. Verify unread count is 0
    count_res2 = await async_client.get(
        "/api/v1/notifications/unread-count", headers=auth_headers
    )
    assert count_res2.json()["unread_count"] == 0


@pytest.mark.asyncio
async def test_applications_lifecycle_and_stats(
    async_client: AsyncClient,
    test_user: User,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
) -> None:
    """
    Test application creation, stage progression, stats aggregation, and deletion.
    """
    # 1. Seed 2 jobs
    job1_in = NormalizedJob(
        source="greenhouse",
        source_job_id="app_job_01",
        title="Staff Engineer",
        company="Stripe",
        location="Remote",
        is_remote=True,
        description="Core payments infrastructure.",
        job_url="https://stripe.com/jobs/1",
    )
    job2_in = NormalizedJob(
        source="lever",
        source_job_id="app_job_02",
        title="AI Engineer",
        company="OpenAI",
        location="San Francisco, CA",
        is_remote=False,
        description="Scaling neural systems.",
        job_url="https://openai.com/jobs/2",
    )
    job1, _ = await job_repo.upsert_normalized_job(db_session, job1_in)
    job2, _ = await job_repo.upsert_normalized_job(db_session, job2_in)
    await db_session.commit()

    # 2. Track application for job 1 (saved)
    app1_res = await async_client.post(
        "/api/v1/applications",
        json={"job_id": str(job1.id), "status": "saved", "notes": "Target company"},
        headers=auth_headers,
    )
    assert app1_res.status_code == 201
    app1_data = app1_res.json()
    app1_id = app1_data["id"]
    assert app1_data["status"] == "saved"

    # 3. Track application for job 2 (applied)
    app2_res = await async_client.post(
        "/api/v1/applications",
        json={"job_id": str(job2.id), "status": "applied", "notes": "Applied on portal"},
        headers=auth_headers,
    )
    assert app2_res.status_code == 201
    app2_id = app2_res.json()["id"]

    # 4. Progress app2 to 'interview'
    update_res = await async_client.put(
        f"/api/v1/applications/{app2_id}",
        json={"status": "interview", "notes": "Round 1 scheduled for Friday"},
        headers=auth_headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["status"] == "interview"

    # 5. Check aggregate pipeline stats
    stats_res = await async_client.get("/api/v1/applications/stats", headers=auth_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_applications"] == 2
    assert stats["saved"] == 1
    assert stats["interview"] == 1

    # 6. List applications filtered by stage
    list_res = await async_client.get(
        "/api/v1/applications?status=interview", headers=auth_headers
    )
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1
    assert list_res.json()["items"][0]["job"]["company"] == "OpenAI"

    # 7. Delete application 1
    del_res = await async_client.delete(
        f"/api/v1/applications/{app1_id}", headers=auth_headers
    )
    assert del_res.status_code == 204
