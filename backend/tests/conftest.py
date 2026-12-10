import os
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_aegis_swarm.db"
os.environ["ENABLE_LIVE_WEATHER_API"] = "false"

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.db.database import SessionLocal, init_db  # noqa: E402
from app.db.seed_data import seed_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    if os.path.exists("./test_aegis_swarm.db"):
        os.remove("./test_aegis_swarm.db")
    init_db()
    db = SessionLocal()
    try:
        seed_database(db, force_reset=True)
    finally:
        db.close()
    yield
    if os.path.exists("./test_aegis_swarm.db"):
        os.remove("./test_aegis_swarm.db")


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
