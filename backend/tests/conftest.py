"""Shared set-up. Tests use their own database, never the one with your posts."""
import os
import tempfile
from pathlib import Path

import pytest

# This must come before Postly is imported. GitHub Actions sets TEST_DATABASE_URL to test on MySQL.
test_file = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{test_file.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402

from backend.choose_admin import choose_admin  # noqa: E402
from backend.main import app  # noqa: E402
from database.connect import engine  # noqa: E402
from database.tables import Base  # noqa: E402

POST = {
    "title": "Hello from a test",
    "body": "This is long enough to be a real post.",
    "topic": "Life", "picture": "cat", "colour": "green",
}


@pytest.fixture
def api():
    """A fresh Postly for every test, with the sample posts in it."""
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def join(api):
    """join("nila") signs someone up and returns the header that proves who they are."""
    def sign_up(username, password="correct-horse"):
        answer = api.post("/api/signup", json={
            "username": username, "email": f"{username}@example.com", "password": password,
        })
        assert answer.status_code == 201
        return {"Authorization": f"Bearer {answer.json()['token']}"}
    return sign_up


@pytest.fixture
def people(join):
    """The admin and two ordinary members."""
    everyone = join("boss"), join("nila"), join("omar")
    choose_admin("boss")
    return everyone
