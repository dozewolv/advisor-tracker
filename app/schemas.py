"""Request and response bodies (validated by Pydantic)."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from app.models import MeetingStatus, ReviewDecision, Role, SubmissionStatus, TaskStatus


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("Datetime must include a timezone, e.g. 2026-12-01T10:00:00+03:00")
    return value


# Text fields are stripped before their length is checked, so a value made
# only of spaces counts as empty (fix for BUG-01).
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
StudentNo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=20)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- auth ---------------------------------------------------------------


class StudentRegister(BaseModel):
    student_no: StudentNo
    full_name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AdvisorRegister(BaseModel):
    full_name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    role: Role


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token type name, not a password
    role: Role
    user_id: int


class StudentOut(ORM):
    id: int
    student_no: str
    full_name: str
    email: str
    group_id: int | None


class AdvisorOut(ORM):
    id: int
    full_name: str
    email: str


class MeOut(BaseModel):
    role: Role
    student: StudentOut | None = None
    advisor: AdvisorOut | None = None


# --- groups and projects ------------------------------------------------


class GroupCreate(BaseModel):
    name: Name


class ProjectCreate(BaseModel):
    title: Title
    description: str = Field(default="", max_length=5000)
    advisor_id: int


class ProjectUpdate(BaseModel):
    title: Title | None = None
    description: str | None = Field(default=None, max_length=5000)


class ProjectOut(ORM):
    id: int
    group_id: int
    advisor_id: int
    title: str
    description: str


class GroupOut(ORM):
    id: int
    name: str
    students: list[StudentOut]
    project: ProjectOut | None


class ProgressOut(BaseModel):
    group_id: int
    total_tasks: int
    todo: int
    in_progress: int
    done: int
    percent_done: float
    overdue_tasks: int
    next_due_date: datetime | None


# --- slots and meetings -------------------------------------------------


class SlotCreate(BaseModel):
    start_at: datetime
    end_at: datetime

    _tz_start = field_validator("start_at")(_require_timezone)
    _tz_end = field_validator("end_at")(_require_timezone)


class SlotOut(ORM):
    id: int
    advisor_id: int
    start_at: datetime
    end_at: datetime
    is_booked: bool = False


class MeetingCreate(BaseModel):
    slot_id: int
    note: str = Field(default="", max_length=1000)


class MeetingOut(ORM):
    id: int
    slot_id: int
    group_id: int
    requested_by_student_id: int
    note: str
    status: MeetingStatus
    created_at: datetime
    decided_at: datetime | None


# --- tasks, submissions, feedback --------------------------------------


class TaskCreate(BaseModel):
    title: Title
    description: LongText
    due_date: datetime

    _tz_due = field_validator("due_date")(_require_timezone)


class TaskUpdate(BaseModel):
    title: Title | None = None
    description: LongText | None = None
    due_date: datetime | None = None

    @field_validator("due_date")
    @classmethod
    def _tz(cls, value: datetime | None) -> datetime | None:
        return None if value is None else _require_timezone(value)


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskOut(ORM):
    id: int
    group_id: int
    advisor_id: int
    title: str
    description: str
    due_date: datetime
    status: TaskStatus
    created_at: datetime


class FeedbackOut(ORM):
    id: int
    advisor_id: int
    decision: ReviewDecision
    comment: str
    created_at: datetime


class SubmissionOut(ORM):
    id: int
    task_id: int
    student_id: int
    version: int
    filename: str
    content_type: str
    size_bytes: int
    submitted_at: datetime
    is_late: bool
    status: SubmissionStatus
    feedback: list[FeedbackOut] = []


class ReviewRequest(BaseModel):
    decision: ReviewDecision
    comment: str = Field(default="", max_length=5000)
