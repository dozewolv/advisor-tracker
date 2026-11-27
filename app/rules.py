"""Business rules as small, pure functions.

Each function raises a DomainError when a rule is broken. Keeping the rules
here (instead of inside the HTTP handlers) lets the unit tests in
tests/test_rules.py check every rule without a database. The rule IDs match
docs/01_requirements.md.
"""

from datetime import datetime

from app.config import MAX_GROUP_SIZE
from app.errors import BadRequest, Conflict
from app.models import MeetingStatus, SubmissionStatus, TaskStatus


def check_group_has_room(current_size: int) -> None:
    """BR-01: a project group has at most two students."""
    if current_size >= MAX_GROUP_SIZE:
        raise Conflict(f"A group can have at most {MAX_GROUP_SIZE} students.", "group_full")


def check_student_not_in_group(group_id: int | None) -> None:
    """BR-02: a student can be a member of only one group."""
    if group_id is not None:
        raise Conflict("Student is already a member of a group.", "already_in_group")


def check_group_has_no_project(has_project: bool) -> None:
    """BR-03: each group has exactly one project."""
    if has_project:
        raise Conflict("This group already has a project.", "project_exists")


def check_time_range(start: datetime, end: datetime, now: datetime) -> None:
    """BR-04: a slot must end after it starts and must be in the future."""
    if end <= start:
        raise BadRequest("End time must be after start time.", "invalid_time_range")
    if start <= now:
        raise BadRequest("Slot must start in the future.", "slot_in_past")


def overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    return a_start < b_end and b_start < a_end


def check_no_overlap(start: datetime, end: datetime, existing: list[tuple[datetime, datetime]]) -> None:
    """BR-05: an advisor's slots must not overlap each other."""
    for other_start, other_end in existing:
        if overlaps(start, end, other_start, other_end):
            raise Conflict("Slot overlaps an existing slot.", "slot_overlap")


def check_slot_bookable(slot_start: datetime, now: datetime, slot_statuses: list[MeetingStatus]) -> None:
    """BR-06: a slot can be requested only if it is in the future and not already booked."""
    if slot_start <= now:
        raise BadRequest("This slot has already started or passed.", "slot_in_past")
    if MeetingStatus.APPROVED in slot_statuses:
        raise Conflict("This slot is already booked.", "slot_booked")


def check_no_open_request(group_statuses_for_slot: list[MeetingStatus]) -> None:
    """BR-07: a group can have only one open (pending or approved) request per slot."""
    if any(s in (MeetingStatus.PENDING, MeetingStatus.APPROVED) for s in group_statuses_for_slot):
        raise Conflict("Your group already has an open request for this slot.", "duplicate_request")


def check_meeting_is_pending(status: MeetingStatus) -> None:
    """BR-08: only pending requests can be approved, rejected or cancelled."""
    if status != MeetingStatus.PENDING:
        raise Conflict(f"Request is {status.value}, not PENDING.", "not_pending")


def check_due_date(due_date: datetime, now: datetime) -> None:
    """BR-09: a task's due date must be in the future when the task is created."""
    if due_date <= now:
        raise BadRequest("Due date must be in the future.", "due_date_in_past")


def check_student_status_change(current: TaskStatus, new: TaskStatus) -> None:
    """BR-10: students may only move a task from TODO to IN_PROGRESS.

    A task becomes DONE only when the advisor approves a submission.
    """
    if not (current == TaskStatus.TODO and new == TaskStatus.IN_PROGRESS):
        raise BadRequest("Students can only move a task from TODO to IN_PROGRESS.", "invalid_status_change")


def is_late(submitted_at: datetime, due_date: datetime) -> bool:
    """BR-11: late submissions are accepted but flagged as late."""
    return submitted_at > due_date


def check_can_submit(previous_statuses: list[SubmissionStatus]) -> None:
    """BR-12: after a submission is approved, no new versions can be uploaded."""
    if SubmissionStatus.APPROVED in previous_statuses:
        raise Conflict("This task already has an approved submission.", "already_approved")


def check_file(filename: str | None, size: int, max_bytes: int) -> None:
    """NFR-04: an uploaded file must have a name, must not be empty and must fit the size limit."""
    if not filename:
        raise BadRequest("File name is missing.", "missing_filename")
    if size == 0:
        raise BadRequest("File is empty.", "empty_file")
    if size > max_bytes:
        raise BadRequest(f"File is larger than {max_bytes} bytes.", "file_too_large")


def check_reviewable(status: SubmissionStatus, is_latest: bool) -> None:
    """BR-13: only the latest submission, still waiting for review, can be reviewed.

    Older unreviewed versions are marked SUPERSEDED when a new one arrives (BR-16).
    """
    if not is_latest:
        raise Conflict("Only the latest submission can be reviewed.", "not_latest")
    if status != SubmissionStatus.SUBMITTED:
        raise Conflict("This submission has already been reviewed.", "already_reviewed")


def check_review_comment(decision: str, comment: str) -> None:
    """BR-14: a revision request must include a comment explaining what to fix."""
    if decision == "REVISION_REQUESTED" and not comment.strip():
        raise BadRequest("A comment is required when requesting a revision.", "comment_required")
