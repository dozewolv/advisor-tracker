"""Tasks, submissions and feedback (Epics: Task Tracking, Submission and Feedback)."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import rules
from app.config import MAX_UPLOAD_BYTES
from app.db import get_db
from app.deps import (
    CurrentUser,
    ensure_group_access,
    ensure_group_advisor,
    ensure_student_member,
    get_current_user,
    get_group_or_404,
    get_task_or_404,
    require_advisor,
    require_student,
)
from app.errors import Conflict, NotFound
from app.models import (
    Feedback,
    ReviewDecision,
    Submission,
    SubmissionStatus,
    Task,
    TaskStatus,
)
from app.schemas import (
    ReviewRequest,
    SubmissionOut,
    TaskCreate,
    TaskOut,
    TaskStatusUpdate,
    TaskUpdate,
)

router = APIRouter(tags=["tasks"])


def _now() -> datetime:
    return datetime.now(UTC)


# --- tasks ----------------------------------------------------------------


@router.post("/groups/{group_id}/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    group_id: int,
    body: TaskCreate,
    user: CurrentUser = Depends(require_advisor),
    db: Session = Depends(get_db),
) -> Task:
    group = get_group_or_404(db, group_id)
    ensure_group_advisor(user, group)
    rules.check_due_date(body.due_date, _now())
    task = Task(
        group_id=group.id,
        advisor_id=user.id,
        title=body.title,
        description=body.description,
        due_date=body.due_date,
    )
    db.add(task)
    db.commit()
    return task


@router.get("/groups/{group_id}/tasks", response_model=list[TaskOut])
def list_tasks(
    group_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Task]:
    group = get_group_or_404(db, group_id)
    ensure_group_access(user, group)
    return list(db.scalars(select(Task).where(Task.group_id == group.id).order_by(Task.due_date)))


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> Task:
    task = get_task_or_404(db, task_id)
    ensure_group_access(user, task.group)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    body: TaskUpdate,
    user: CurrentUser = Depends(require_advisor),
    db: Session = Depends(get_db),
) -> Task:
    task = get_task_or_404(db, task_id)
    ensure_group_advisor(user, task.group)
    if body.due_date is not None:
        rules.check_due_date(body.due_date, _now())
        task.due_date = body.due_date
    if body.title is not None:
        task.title = body.title
    if body.description is not None:
        task.description = body.description
    db.commit()
    return task


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int, user: CurrentUser = Depends(require_advisor), db: Session = Depends(get_db)
) -> None:
    task = get_task_or_404(db, task_id)
    ensure_group_advisor(user, task.group)
    if task.submissions:
        raise Conflict("A task with submissions cannot be deleted.", "task_has_submissions")
    db.delete(task)
    db.commit()


@router.patch("/tasks/{task_id}/status", response_model=TaskOut)
def update_task_status(
    task_id: int,
    body: TaskStatusUpdate,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> Task:
    task = get_task_or_404(db, task_id)
    ensure_student_member(user, task.group)
    rules.check_student_status_change(task.status, body.status)
    task.status = body.status
    db.commit()
    return task


# --- submissions ------------------------------------------------------------


@router.post(
    "/tasks/{task_id}/submissions",
    response_model=SubmissionOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_submission(
    task_id: int,
    file: UploadFile = File(...),
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> Submission:
    task = get_task_or_404(db, task_id)
    ensure_student_member(user, task.group)
    rules.check_can_submit([s.status for s in task.submissions])
    # Read one byte more than the limit so oversized files are detected without
    # loading an unbounded amount into memory.
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    rules.check_file(file.filename, len(content), MAX_UPLOAD_BYTES)
    now = _now()
    submission = Submission(
        task_id=task.id,
        student_id=user.id,
        version=len(task.submissions) + 1,
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        content=content,
        submitted_at=now,
        is_late=rules.is_late(now, task.due_date),
    )
    # BR-16: an unreviewed older version is replaced by the new one (fix for BUG-03).
    for previous in task.submissions:
        if previous.status == SubmissionStatus.SUBMITTED:
            previous.status = SubmissionStatus.SUPERSEDED
    if task.status == TaskStatus.TODO:
        task.status = TaskStatus.IN_PROGRESS
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return submission


@router.get("/tasks/{task_id}/submissions", response_model=list[SubmissionOut])
def list_submissions(
    task_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Submission]:
    """Full history: every version with its feedback is kept (BR-15)."""
    task = get_task_or_404(db, task_id)
    ensure_group_access(user, task.group)
    return task.submissions


def _get_submission(db: Session, submission_id: int) -> Submission:
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise NotFound("Submission not found.", "submission_not_found")
    return submission


@router.get("/submissions/{submission_id}/file")
def download_submission(
    submission_id: int,
    user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    submission = _get_submission(db, submission_id)
    ensure_group_access(user, submission.task.group)
    safe_name = submission.filename.replace('"', "").replace("\r", "").replace("\n", "")
    return Response(
        content=submission.content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )


@router.post("/submissions/{submission_id}/review", response_model=SubmissionOut)
def review_submission(
    submission_id: int,
    body: ReviewRequest,
    user: CurrentUser = Depends(require_advisor),
    db: Session = Depends(get_db),
) -> Submission:
    submission = _get_submission(db, submission_id)
    task = submission.task
    ensure_group_advisor(user, task.group)
    latest_version = max(s.version for s in task.submissions)
    rules.check_reviewable(submission.status, submission.version == latest_version)
    rules.check_review_comment(body.decision.value, body.comment)
    db.add(
        Feedback(
            submission_id=submission.id,
            advisor_id=user.id,
            decision=body.decision,
            comment=body.comment,
        )
    )
    if body.decision == ReviewDecision.APPROVED:
        submission.status = SubmissionStatus.APPROVED
        task.status = TaskStatus.DONE
    else:
        submission.status = SubmissionStatus.REVISION_REQUESTED
    db.commit()
    db.refresh(submission)
    return submission
