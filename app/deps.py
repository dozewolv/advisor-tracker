"""Authentication and authorization helpers shared by the routers.

Authorization rules (FR-AUTH-03, FR-AUTH-04):
- a student can only reach records of their own group;
- an advisor can only reach groups whose project is assigned to them.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import Forbidden, NotFound, Unauthorized
from app.models import Advisor, ProjectGroup, Role, SessionToken, Student, Task
from app.security import hash_token

bearer = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    role: Role
    id: int
    student: Student | None = None
    advisor: Advisor | None = None


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> CurrentUser:
    if creds is None:
        raise Unauthorized("Login required.", "not_authenticated")
    session = db.get(SessionToken, hash_token(creds.credentials))
    if session is None or session.expires_at <= datetime.now(UTC):
        raise Unauthorized("Invalid or expired token.", "invalid_token")
    if session.role == Role.STUDENT:
        student = db.get(Student, session.user_id)
        if student is None:
            raise Unauthorized("User no longer exists.", "invalid_token")
        return CurrentUser(Role.STUDENT, student.id, student=student)
    advisor = db.get(Advisor, session.user_id)
    if advisor is None:
        raise Unauthorized("User no longer exists.", "invalid_token")
    return CurrentUser(Role.ADVISOR, advisor.id, advisor=advisor)


def require_student(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != Role.STUDENT:
        raise Forbidden("Only students can do this.", "students_only")
    return user


def require_advisor(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != Role.ADVISOR:
        raise Forbidden("Only advisors can do this.", "advisors_only")
    return user


def get_group_or_404(db: Session, group_id: int) -> ProjectGroup:
    group = db.get(ProjectGroup, group_id)
    if group is None:
        raise NotFound("Group not found.", "group_not_found")
    return group


def ensure_group_access(user: CurrentUser, group: ProjectGroup) -> None:
    """Raise 403 unless the user may see this group's records."""
    if user.role == Role.STUDENT:
        if user.student is None or user.student.group_id != group.id:
            raise Forbidden("You can only access your own group's records.", "not_your_group")
        return
    if group.project is None or group.project.advisor_id != user.id:
        raise Forbidden("This group is not assigned to you.", "not_your_group")


def ensure_student_member(user: CurrentUser, group: ProjectGroup) -> None:
    if user.role != Role.STUDENT or user.student is None or user.student.group_id != group.id:
        raise Forbidden("Only members of this group can do this.", "not_your_group")


def ensure_group_advisor(user: CurrentUser, group: ProjectGroup) -> None:
    if user.role != Role.ADVISOR or group.project is None or group.project.advisor_id != user.id:
        raise Forbidden("Only this group's advisor can do this.", "not_your_group")


def get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None:
        raise NotFound("Task not found.", "task_not_found")
    return task
