from typing import Any, Callable
from app.core.config import settings

try:
    from celery import Celery

    celery_app = Celery(
        "jobfinder_worker",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
        include=[
            "app.workers.tasks.discovery_tasks",
            "app.workers.tasks.matching_tasks",
            "app.workers.tasks.digest_tasks",
        ],
    )

    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_time_limit=300,  # 5 minutes hard limit
        task_soft_time_limit=240,  # 4 minutes soft limit
        worker_prefetch_multiplier=1,
        task_routes={
            "app.workers.tasks.discovery_tasks.*": {"queue": "discovery"},
            "app.workers.tasks.matching_tasks.*": {"queue": "matching"},
            "app.workers.tasks.digest_tasks.*": {"queue": "notifications"},
        },
        beat_schedule={
            "periodic-job-discovery": {
                "task": "app.workers.tasks.discovery_tasks.crawl_all_registered_sources_task",
                "schedule": 1800.0,
            },
            "daily-candidate-match-digest": {
                "task": "app.workers.tasks.digest_tasks.generate_daily_digests_task",
                "schedule": 86400.0,
            },
        },
    )

except ImportError:
    # Lightweight mock for test suites and dev without celery dependency
    class MockCelery:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.conf: dict[str, Any] = {}

        def task(self, *args: Any, **kwargs: Any) -> Callable:
            def decorator(f: Callable) -> Callable:
                setattr(f, "delay", f)
                return f
            return decorator

    celery_app = MockCelery()  # type: ignore
