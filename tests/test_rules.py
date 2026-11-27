"""Unit tests: business rules in app/rules.py, no database or HTTP involved.

Each test's docstring starts with its test case ID and the requirements it
verifies. docs/04_traceability.md is generated from these docstrings.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app import rules
from app.errors import BadRequest, Conflict
from app.models import MeetingStatus, SubmissionStatus, TaskStatus

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
H = timedelta(hours=1)


def test_group_with_one_student_has_room():
    """TC-U01 [BR-01] A group with 0 or 1 students accepts another student."""
    rules.check_group_has_room(0)
    rules.check_group_has_room(1)


def test_group_with_two_students_is_full():
    """TC-U02 [BR-01] A group with 2 students rejects a third (boundary value)."""
    with pytest.raises(Conflict):
        rules.check_group_has_room(2)


def test_student_already_in_group_cannot_join_another():
    """TC-U03 [BR-02] A student who already has a group cannot create or join another."""
    rules.check_student_not_in_group(None)
    with pytest.raises(Conflict):
        rules.check_student_not_in_group(5)


def test_group_can_only_have_one_project():
    """TC-U04 [BR-03] A group that already has a project cannot create another."""
    rules.check_group_has_no_project(False)
    with pytest.raises(Conflict):
        rules.check_group_has_no_project(True)


@pytest.mark.parametrize(
    "start,end",
    [(NOW + H, NOW + H), (NOW + 2 * H, NOW + H)],
    ids=["zero-length", "end-before-start"],
)
def test_slot_must_end_after_start(start, end):
    """TC-U05 [BR-04] A slot whose end is not after its start is rejected."""
    with pytest.raises(BadRequest):
        rules.check_time_range(start, end, NOW)


def test_slot_must_be_in_future():
    """TC-U06 [BR-04] A slot starting now or in the past is rejected; a future slot is accepted."""
    with pytest.raises(BadRequest):
        rules.check_time_range(NOW, NOW + H, NOW)
    rules.check_time_range(NOW + H, NOW + 2 * H, NOW)


@pytest.mark.parametrize(
    "start,end,expected",
    [
        (NOW + H, NOW + 2 * H, True),  # same range
        (NOW + H / 2, NOW + 3 * H / 2, True),  # partial overlap
        (NOW + 2 * H, NOW + 3 * H, False),  # touches the end: allowed
        (NOW, NOW + H, False),  # touches the start: allowed
    ],
    ids=["same", "partial", "adjacent-after", "adjacent-before"],
)
def test_slot_overlap(start, end, expected):
    """TC-U07 [BR-05] Overlapping slots are detected; slots that only touch are allowed."""
    existing = [(NOW + H, NOW + 2 * H)]
    if expected:
        with pytest.raises(Conflict):
            rules.check_no_overlap(start, end, existing)
    else:
        rules.check_no_overlap(start, end, existing)


def test_booked_or_past_slot_cannot_be_requested():
    """TC-U08 [BR-06] A slot that is in the past or already has an approved meeting cannot be requested."""
    with pytest.raises(BadRequest):
        rules.check_slot_bookable(NOW - H, NOW, [])
    with pytest.raises(Conflict):
        rules.check_slot_bookable(NOW + H, NOW, [MeetingStatus.APPROVED])
    rules.check_slot_bookable(NOW + H, NOW, [MeetingStatus.REJECTED, MeetingStatus.PENDING])


def test_only_one_open_request_per_group_and_slot():
    """TC-U09 [BR-07] A group with a pending or approved request for a slot cannot request it again."""
    rules.check_no_open_request([MeetingStatus.REJECTED, MeetingStatus.CANCELLED])
    for status in (MeetingStatus.PENDING, MeetingStatus.APPROVED):
        with pytest.raises(Conflict):
            rules.check_no_open_request([status])


def test_only_pending_requests_can_be_decided():
    """TC-U10 [BR-08] Approve, reject and cancel only work on PENDING requests."""
    rules.check_meeting_is_pending(MeetingStatus.PENDING)
    for status in (MeetingStatus.APPROVED, MeetingStatus.REJECTED, MeetingStatus.CANCELLED):
        with pytest.raises(Conflict):
            rules.check_meeting_is_pending(status)


def test_task_due_date_must_be_in_future():
    """TC-U11 [BR-09] A task cannot be created or moved to a due date in the past."""
    with pytest.raises(BadRequest):
        rules.check_due_date(NOW, NOW)
    rules.check_due_date(NOW + H, NOW)


def test_student_status_change_only_todo_to_in_progress():
    """TC-U12 [BR-10] Students may only move a task TODO -> IN_PROGRESS."""
    rules.check_student_status_change(TaskStatus.TODO, TaskStatus.IN_PROGRESS)
    bad = [
        (TaskStatus.TODO, TaskStatus.DONE),
        (TaskStatus.IN_PROGRESS, TaskStatus.DONE),
        (TaskStatus.IN_PROGRESS, TaskStatus.TODO),
        (TaskStatus.DONE, TaskStatus.IN_PROGRESS),
    ]
    for current, new in bad:
        with pytest.raises(BadRequest):
            rules.check_student_status_change(current, new)


def test_late_flag():
    """TC-U13 [BR-11] A submission after the due date is late; on or before it is not."""
    assert rules.is_late(NOW + timedelta(seconds=1), NOW) is True
    assert rules.is_late(NOW, NOW) is False
    assert rules.is_late(NOW - H, NOW) is False


def test_no_new_version_after_approval():
    """TC-U14 [BR-12] No new submission is allowed once one version is approved."""
    rules.check_can_submit([SubmissionStatus.REVISION_REQUESTED, SubmissionStatus.SUBMITTED])
    with pytest.raises(Conflict):
        rules.check_can_submit([SubmissionStatus.REVISION_REQUESTED, SubmissionStatus.APPROVED])


@pytest.mark.parametrize(
    "name,size,ok",
    [("a.pdf", 1, True), ("a.pdf", 100, True), ("a.pdf", 101, False), ("a.pdf", 0, False), ("", 5, False)],
    ids=["min", "exact-limit", "over-limit", "empty", "no-name"],
)
def test_file_checks(name, size, ok):
    """TC-U15 [NFR-04] File must have a name, be non-empty and not exceed the size limit (boundary values)."""
    if ok:
        rules.check_file(name, size, 100)
    else:
        with pytest.raises(BadRequest):
            rules.check_file(name, size, 100)


def test_only_latest_unreviewed_submission_can_be_reviewed():
    """TC-U16 [BR-13] Only the latest submission that is still SUBMITTED can be reviewed."""
    rules.check_reviewable(SubmissionStatus.SUBMITTED, is_latest=True)
    with pytest.raises(Conflict):
        rules.check_reviewable(SubmissionStatus.SUBMITTED, is_latest=False)
    with pytest.raises(Conflict):
        rules.check_reviewable(SubmissionStatus.APPROVED, is_latest=True)


def test_revision_request_needs_comment():
    """TC-U17 [BR-14] Requesting a revision without a comment is rejected; approving without one is allowed."""
    rules.check_review_comment("APPROVED", "")
    rules.check_review_comment("REVISION_REQUESTED", "Fix section 2")
    with pytest.raises(BadRequest):
        rules.check_review_comment("REVISION_REQUESTED", "   ")
