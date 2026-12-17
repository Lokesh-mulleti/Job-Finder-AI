import uuid
from collections.abc import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from app.api.deps import get_db
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.base import Base
from app.models.preference import JobPreference
from app.models.profile import UserProfile
from app.models.skill import Skill, UserSkill
from app.models.user import User

# Test in-memory SQLite database
TEST_DB_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DB_URL,
    echo=False,
    future=True,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(autouse=True)
async def prepare_database() -> AsyncGenerator[None, None]:
    """
    Creates fresh schema before each test and drops tables afterwards.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Yields an isolated async session for database operations within tests.
    """
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    HTTP test client with the database dependency overridden.
    """
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession) -> User:
    """
    Creates a pre-populated test user with profile and preferences.
    """
    user = User(
        id=uuid.uuid4(),
        email="testcandidate@jobfinder.ai",
        hashed_password=get_password_hash("SecurePassword123!"),
        full_name="Alex Mercer",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()

    profile = UserProfile(
        id=uuid.uuid4(),
        user_id=user.id,
        headline="Senior AI Engineer",
        summary="Building distributed AI and multi-agent systems.",
        location="San Francisco, CA",
        years_of_experience=5.0,
    )
    db_session.add(profile)

    preference = JobPreference(
        id=uuid.uuid4(),
        user_id=user.id,
        minimum_match_score=75.0,
        instant_alert_threshold=90.0,
        preferred_locations=["San Francisco, CA", "Remote"],
        preferred_roles=["AI Engineer", "Staff Backend Engineer"],
        remote_preference="remote_only",
        employment_types=["Full-time"],
    )
    db_session.add(preference)

    # Seed verified skills for candidate
    sk1 = Skill(id=uuid.uuid4(), name="Python", normalized_name="python")
    sk2 = Skill(id=uuid.uuid4(), name="FastAPI", normalized_name="fastapi")
    sk3 = Skill(id=uuid.uuid4(), name="PyTorch", normalized_name="pytorch")
    db_session.add_all([sk1, sk2, sk3])
    await db_session.flush()

    usk1 = UserSkill(id=uuid.uuid4(), user_id=user.id, skill_id=sk1.id, skill=sk1, proficiency="expert", years_of_experience=5.0)
    usk2 = UserSkill(id=uuid.uuid4(), user_id=user.id, skill_id=sk2.id, skill=sk2, proficiency="expert", years_of_experience=4.0)
    usk3 = UserSkill(id=uuid.uuid4(), user_id=user.id, skill_id=sk3.id, skill=sk3, proficiency="advanced", years_of_experience=3.0)
    db_session.add_all([usk1, usk2, usk3])

    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user: User) -> dict[str, str]:
    """
    Generates Authorization Bearer headers for the test user.
    """
    token = create_access_token(subject=test_user.id)
    return {"Authorization": f"Bearer {token}"}
