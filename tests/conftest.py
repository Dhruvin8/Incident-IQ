"""Use a disposable SQLite database by default for the test suite."""
import os

os.environ["DATABASE_URL"] = os.environ.get(
    "OPSPILOT_TEST_DATABASE_URL",
    "sqlite:///./opspilot_test.db",
)

import app.models  # noqa: E402,F401 - register all mapped classes
import pytest  # noqa: E402

from app.core.database import Base, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def test_database_schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
