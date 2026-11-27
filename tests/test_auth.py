"""Integration tests: registration, login and authentication."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.models import SessionToken, Student


def test_register_and_login_student(api, client):
    """TC-I01 [FR-AUTH-01, FR-AUTH-02] A student can register, log in and read their profile."""
    s = api.student("Ayşe Yılmaz")
    r = api.get(s, "/auth/me")
    assert r.status_code == 200
    assert r.json()["role"] == "STUDENT"
    assert r.json()["student"]["full_name"] == "Ayşe Yılmaz"


def test_register_and_login_advisor(api):
    """TC-I02 [FR-AUTH-01, FR-AUTH-02] An advisor can register, log in and read their profile."""
    a = api.advisor("Dr. Emre")
    r = api.get(a, "/auth/me")
    assert r.status_code == 200
    assert r.json()["role"] == "ADVISOR"


def test_duplicate_email_rejected(api, client):
    """TC-I03 [FR-AUTH-01] Registering an email that is already used returns 409."""
    s = api.student()
    body = {"student_no": "999", "full_name": "X Y", "email": s["email"], "password": "Password123"}
    assert client.post("/auth/register/student", json=body).status_code == 409
    body = {"full_name": "X Y", "email": s["email"], "password": "Password123"}
    assert client.post("/auth/register/advisor", json=body).status_code == 409


def test_invalid_registration_input(client):
    """TC-I04 [FR-AUTH-01, NFR-05] Bad email or too-short password returns 422 with details."""
    body = {"student_no": "123", "full_name": "X Y", "email": "not-an-email", "password": "short"}
    r = client.post("/auth/register/student", json=body)
    assert r.status_code == 422
    fields = {e["loc"][-1] for e in r.json()["detail"]}
    assert {"email", "password"} <= fields


def test_wrong_password_and_unknown_user_same_error(api, client):
    """TC-I05 [FR-AUTH-02, NFR-02] Wrong password and unknown email give the same 401 message."""
    s = api.student()
    wrong = client.post(
        "/auth/login", json={"email": s["email"], "password": "WrongPass1", "role": "STUDENT"}
    )
    unknown = client.post(
        "/auth/login", json={"email": "nobody@test.edu", "password": "WrongPass1", "role": "STUDENT"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_wrong_role_login_rejected(api, client):
    """TC-I06 [FR-AUTH-02] A student cannot log in with the ADVISOR role."""
    s = api.student()
    r = client.post("/auth/login", json={"email": s["email"], "password": "Password123", "role": "ADVISOR"})
    assert r.status_code == 401


def test_password_is_not_stored_in_plain_text(api, db):
    """TC-I07 [NFR-02] The stored password is a salted hash, not the password itself."""
    s = api.student()
    stored = db.scalar(select(Student.password_hash).where(Student.id == s["id"]))
    assert "Password123" not in stored
    assert stored.startswith("pbkdf2_sha256$")


def test_request_without_token_is_rejected(client):
    """TC-I08 [FR-AUTH-02, NFR-05] Calling a protected endpoint without a token returns 401 in the standard error format."""
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert set(r.json()) == {"error", "message"}


def test_expired_token_is_rejected(api, db):
    """TC-I09 [NFR-03] A token past its expiry time no longer works."""
    s = api.student()
    db.execute(update(SessionToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert api.get(s, "/auth/me").status_code == 401


def test_logout_invalidates_token(api):
    """TC-I10 [FR-AUTH-02] After logout the same token is rejected."""
    s = api.student()
    assert api.post(s, "/auth/logout").status_code == 204
    assert api.get(s, "/auth/me").status_code == 401


def test_api_documentation_available(client):
    """TC-I11 [NFR-06] The OpenAPI documentation is served."""
    r = client.get("/openapi.json")
    assert r.status_code == 200
    assert "/meetings" in r.json()["paths"]


def test_database_is_postgresql_and_students_have_own_table(db):
    """TC-I65 [NFR-01] The app runs on PostgreSQL (not SQLite) and students are in their own table linked to groups."""
    from sqlalchemy import inspect

    assert db.get_bind().dialect.name == "postgresql"
    columns = {c["name"] for c in inspect(db.get_bind()).get_columns("students")}
    assert "group_id" in columns
    assert "student1_id" not in {c["name"] for c in inspect(db.get_bind()).get_columns("project_groups")}
