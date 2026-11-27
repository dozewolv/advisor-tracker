"""Integration tests: tasks, progress, submissions and feedback."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.models import Submission, Task
from tests.conftest import future, iso


def test_advisor_assigns_task(api):
    """TC-I44 [FR-TSK-01, FR-TSK-03] An advisor assigns a task with description and due date; members see it as TODO."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    tasks = api.get(s, f"/groups/{gid}/tasks").json()
    assert [t["id"] for t in tasks] == [tid]
    assert tasks[0]["status"] == "TODO"
    assert tasks[0]["description"] == "Prepare the SRS"


def test_task_due_date_in_past_rejected(api):
    """TC-I45 [FR-TSK-01, BR-09] A task with a past due date is rejected."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    body = {"title": "Old", "description": "d", "due_date": iso(future(-1))}
    assert api.post(a, f"/groups/{gid}/tasks", json=body).status_code == 400


def test_only_groups_advisor_can_assign_tasks(api):
    """TC-I46 [FR-TSK-01, FR-AUTH-04, FR-AUTH-05] Another advisor or a student cannot assign tasks to the group."""
    a1, a2, s = api.advisor(), api.advisor(), api.student()
    gid = api.group_with_project(a1, s)
    body = {"title": "Task", "description": "d", "due_date": iso(future(3))}
    assert api.post(a2, f"/groups/{gid}/tasks", json=body).status_code == 403
    assert api.post(s, f"/groups/{gid}/tasks", json=body).status_code == 403


def test_advisor_edits_and_deletes_task(api):
    """TC-I47 [FR-TSK-02] An advisor edits a task and deletes a task without submissions."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    r = api.patch(a, f"/tasks/{tid}", json={"title": "Write SRS v2", "due_date": iso(future(10))})
    assert r.status_code == 200
    assert r.json()["title"] == "Write SRS v2"
    assert api.delete(a, f"/tasks/{tid}").status_code == 204
    assert api.get(a, f"/tasks/{tid}").status_code == 404


def test_task_with_submission_cannot_be_deleted(api):
    """TC-I48 [FR-TSK-02, BR-15] A task that has submissions cannot be deleted (history is kept)."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    api.upload(s, tid)
    assert api.delete(a, f"/tasks/{tid}").status_code == 409


def test_student_moves_task_to_in_progress(api):
    """TC-I49 [FR-TSK-04, BR-10] A member moves TODO -> IN_PROGRESS but cannot set DONE."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    assert api.patch(s, f"/tasks/{tid}/status", json={"status": "DONE"}).status_code == 400
    r = api.patch(s, f"/tasks/{tid}/status", json={"status": "IN_PROGRESS"})
    assert r.status_code == 200
    assert r.json()["status"] == "IN_PROGRESS"


def test_progress_summary(api, db):
    """TC-I50 [FR-TSK-05] Progress shows counts per status, percent done, overdue tasks and the next due date."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    t1 = api.task(a, gid, days=5)
    t2 = api.task(a, gid, days=2)
    t3 = api.task(a, gid, days=9)
    api.upload(s, t1)
    sub = api.get(a, f"/tasks/{t1}/submissions").json()[0]["id"]
    api.post(a, f"/submissions/{sub}/review", json={"decision": "APPROVED"})
    db.execute(update(Task).where(Task.id == t3).values(due_date=datetime.now(UTC) - timedelta(days=1)))
    db.commit()
    p = api.get(s, f"/groups/{gid}/progress").json()
    assert (p["total_tasks"], p["todo"], p["in_progress"], p["done"]) == (3, 2, 0, 1)
    assert p["percent_done"] == 33.3
    assert p["overdue_tasks"] == 1
    t2_due = api.get(s, f"/tasks/{t2}").json()["due_date"]
    assert datetime.fromisoformat(p["next_due_date"]) == datetime.fromisoformat(t2_due)


def test_upload_submission(api):
    """TC-I51 [FR-SUB-01, BR-11] A member uploads a file: version 1, not late, task moves to IN_PROGRESS."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    r = api.upload(s, tid, b"%PDF-1.4 data", "srs.pdf")
    assert r.status_code == 201
    body = r.json()
    assert (body["version"], body["is_late"], body["status"], body["filename"]) == (
        1,
        False,
        "SUBMITTED",
        "srs.pdf",
    )
    assert api.get(s, f"/tasks/{tid}").json()["status"] == "IN_PROGRESS"


def test_late_submission_is_accepted_and_flagged(api, db):
    """TC-I52 [FR-SUB-01, BR-11] A submission after the due date is accepted and marked late."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    db.execute(update(Task).where(Task.id == tid).values(due_date=datetime.now(UTC) - timedelta(hours=1)))
    db.commit()
    r = api.upload(s, tid)
    assert r.status_code == 201
    assert r.json()["is_late"] is True


def test_empty_and_too_large_files_rejected(api, monkeypatch):
    """TC-I53 [FR-SUB-01, NFR-04] Empty files and files over the size limit are rejected (400)."""
    from app.routers import tasks as tasks_router

    monkeypatch.setattr(tasks_router, "MAX_UPLOAD_BYTES", 10)
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    assert api.upload(s, tid, b"").json()["error"] == "empty_file"
    assert api.upload(s, tid, b"x" * 11).json()["error"] == "file_too_large"
    assert api.upload(s, tid, b"x" * 10).status_code == 201


def test_non_member_cannot_upload_or_view(api):
    """TC-I54 [FR-AUTH-03] A student from another group cannot upload to, view or download this group's submissions."""
    a, s1, s2 = api.advisor(), api.student(), api.student()
    gid = api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    tid = api.task(a, gid)
    sub = api.upload(s1, tid).json()["id"]
    assert api.upload(s2, tid).status_code == 403
    assert api.get(s2, f"/tasks/{tid}/submissions").status_code == 403
    assert api.get(s2, f"/submissions/{sub}/file").status_code == 403


def test_revision_cycle_keeps_history(api):
    """TC-I55 [FR-SUB-02, FR-SUB-03, BR-13, BR-14, BR-15] Revision request with comment, new version, approval; full history with feedback is kept."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    v1 = api.upload(s, tid, b"v1").json()["id"]
    r = api.post(a, f"/submissions/{v1}/review", json={"decision": "REVISION_REQUESTED"})
    assert r.status_code == 400  # BR-14: comment required
    r = api.post(
        a, f"/submissions/{v1}/review", json={"decision": "REVISION_REQUESTED", "comment": "Add use cases"}
    )
    assert r.json()["status"] == "REVISION_REQUESTED"
    v2 = api.upload(s, tid, b"v2").json()
    assert v2["version"] == 2
    assert api.post(a, f"/submissions/{v1}/review", json={"decision": "APPROVED"}).status_code == 409
    r = api.post(a, f"/submissions/{v2['id']}/review", json={"decision": "APPROVED", "comment": "Good"})
    assert r.json()["status"] == "APPROVED"
    history = api.get(s, f"/tasks/{tid}/submissions").json()
    assert [(h["version"], h["status"]) for h in history] == [(1, "REVISION_REQUESTED"), (2, "APPROVED")]
    assert history[0]["feedback"][0]["comment"] == "Add use cases"
    assert api.get(s, f"/tasks/{tid}").json()["status"] == "DONE"


def test_no_upload_after_approval(api):
    """TC-I56 [FR-SUB-01, BR-12] Once a submission is approved, new uploads are rejected (409)."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    sub = api.upload(s, tid).json()["id"]
    api.post(a, f"/submissions/{sub}/review", json={"decision": "APPROVED"})
    r = api.upload(s, tid)
    assert r.status_code == 409
    assert r.json()["error"] == "already_approved"


def test_reviewed_submission_cannot_be_reviewed_again(api):
    """TC-I57 [FR-SUB-02, BR-13] An approved submission cannot be reviewed again."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    sub = api.upload(s, tid).json()["id"]
    api.post(a, f"/submissions/{sub}/review", json={"decision": "APPROVED"})
    r = api.post(a, f"/submissions/{sub}/review", json={"decision": "REVISION_REQUESTED", "comment": "x"})
    assert r.status_code == 409


def test_other_advisor_cannot_review(api):
    """TC-I58 [FR-SUB-02, FR-AUTH-04] An advisor who does not own the group cannot review its submissions."""
    a1, a2, s = api.advisor(), api.advisor(), api.student()
    gid = api.group_with_project(a1, s)
    tid = api.task(a1, gid)
    sub = api.upload(s, tid).json()["id"]
    assert api.post(a2, f"/submissions/{sub}/review", json={"decision": "APPROVED"}).status_code == 403


def test_download_returns_original_file(api):
    """TC-I59 [FR-SUB-04] The group's advisor downloads exactly the uploaded bytes as an attachment."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    sub = api.upload(s, tid, b"exact-bytes", "plan.pdf").json()["id"]
    r = api.get(a, f"/submissions/{sub}/file")
    assert r.status_code == 200
    assert r.content == b"exact-bytes"
    assert r.headers["content-disposition"] == 'attachment; filename="plan.pdf"'


def test_download_filename_header_injection_neutralised(api, db):
    """TC-I60 [NFR-02, FR-SUB-04] Quotes and line breaks in a stored file name cannot inject response headers."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    sub = api.upload(s, tid, b"x", "plan.pdf").json()["id"]
    db.execute(update(Submission).where(Submission.id == sub).values(filename='evil"\r\nX-Injected: 1.pdf'))
    db.commit()
    r = api.get(a, f"/submissions/{sub}/file")
    assert r.status_code == 200
    assert "x-injected" not in r.headers
    assert r.headers["content-disposition"] == 'attachment; filename="evilX-Injected: 1.pdf"'


def test_new_upload_supersedes_unreviewed_version(api):
    """TC-I63 [FR-SUB-01, FR-SUB-03, BR-13, BR-16] Uploading a new version while the previous one is unreviewed marks the old one SUPERSEDED (regression test for BUG-03)."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    tid = api.task(a, gid)
    api.upload(s, tid, b"v1")
    api.upload(s, tid, b"v2")
    history = api.get(a, f"/tasks/{tid}/submissions").json()
    assert [(h["version"], h["status"]) for h in history] == [(1, "SUPERSEDED"), (2, "SUBMITTED")]
