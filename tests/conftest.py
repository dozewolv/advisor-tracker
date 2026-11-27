"""Shared test fixtures.

The tests run against a real PostgreSQL database (the same engine as
production, as required: no SQLite). Set TEST_DATABASE_URL, or use the default
below, which matches docker-compose.yml. Every table is emptied after each
test so tests do not depend on each other.
"""

import os
from datetime import UTC, datetime, timedelta

os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://advisor:advisor@localhost:5432/advisor_tracker_test",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    names = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def future(days: float = 1, hours: float = 0) -> datetime:
    return datetime.now(UTC) + timedelta(days=days, hours=hours)


def iso(dt: datetime) -> str:
    return dt.isoformat()


class Api:
    """Small helper that registers users and calls the API with their token."""

    def __init__(self, client: TestClient):
        self.c = client
        self._n = 0

    def _next(self) -> int:
        self._n += 1
        return self._n

    def student(self, name: str | None = None) -> dict:
        n = self._next()
        email = f"student{n}@test.edu"
        body = {
            "student_no": f"2400{n:05d}",
            "full_name": name or f"Student {n}",
            "email": email,
            "password": "Password123",
        }
        r = self.c.post("/auth/register/student", json=body)
        assert r.status_code == 201, r.text
        return self._login(email, "STUDENT", r.json()["id"])

    def advisor(self, name: str | None = None) -> dict:
        n = self._next()
        email = f"advisor{n}@test.edu"
        body = {"full_name": name or f"Advisor {n}", "email": email, "password": "Password123"}
        r = self.c.post("/auth/register/advisor", json=body)
        assert r.status_code == 201, r.text
        return self._login(email, "ADVISOR", r.json()["id"])

    def _login(self, email: str, role: str, user_id: int) -> dict:
        r = self.c.post("/auth/login", json={"email": email, "password": "Password123", "role": role})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        return {"id": user_id, "email": email, "headers": {"Authorization": f"Bearer {token}"}}

    def get(self, user: dict | None, url: str, **kw):
        return self.c.get(url, headers=user["headers"] if user else {}, **kw)

    def post(self, user: dict | None, url: str, **kw):
        return self.c.post(url, headers=user["headers"] if user else {}, **kw)

    def patch(self, user: dict | None, url: str, **kw):
        return self.c.patch(url, headers=user["headers"] if user else {}, **kw)

    def delete(self, user: dict | None, url: str, **kw):
        return self.c.delete(url, headers=user["headers"] if user else {}, **kw)

    # --- common set-ups ----------------------------------------------------

    def group_with_project(self, advisor: dict, *students: dict) -> int:
        """First student creates a group, the others join, then they create a project."""
        owner = students[0]
        r = self.post(owner, "/groups", json={"name": "Team"})
        assert r.status_code == 201, r.text
        group_id = r.json()["id"]
        for s in students[1:]:
            r = self.post(s, f"/groups/{group_id}/join")
            assert r.status_code == 200, r.text
        r = self.post(
            owner,
            f"/groups/{group_id}/project",
            json={"title": "Capstone App", "description": "desc", "advisor_id": advisor["id"]},
        )
        assert r.status_code == 201, r.text
        return group_id

    def slot(self, advisor: dict, days: float = 2) -> int:
        start = future(days)
        r = self.post(
            advisor,
            "/slots",
            json={"start_at": iso(start), "end_at": iso(start + timedelta(minutes=30))},
        )
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def task(self, advisor: dict, group_id: int, days: float = 7) -> int:
        r = self.post(
            advisor,
            f"/groups/{group_id}/tasks",
            json={"title": "Write SRS", "description": "Prepare the SRS", "due_date": iso(future(days))},
        )
        assert r.status_code == 201, r.text
        return r.json()["id"]

    def upload(self, student: dict, task_id: int, content: bytes = b"report", name: str = "report.pdf"):
        return self.post(
            student,
            f"/tasks/{task_id}/submissions",
            files={"file": (name, content, "application/pdf")},
        )


@pytest.fixture
def api(client) -> Api:
    return Api(client)
