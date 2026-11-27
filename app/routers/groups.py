"""Groups, projects and progress (Epic: Group and Project Management)."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import rules
from app.db import get_db
from app.deps import (
    CurrentUser,
    ensure_group_access,
    ensure_student_member,
    get_current_user,
    get_group_or_404,
    require_student,
)
from app.errors import NotFound
from app.models import Advisor, Project, ProjectGroup, Role, TaskStatus
from app.schemas import GroupCreate, GroupOut, ProgressOut, ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(tags=["groups"])


@router.post("/groups", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    body: GroupCreate,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> ProjectGroup:
    student = user.student
    rules.check_student_not_in_group(student.group_id)
    group = ProjectGroup(name=body.name, created_by_student_id=student.id)
    db.add(group)
    db.flush()
    student.group_id = group.id
    db.add(student)
    db.commit()
    db.refresh(group)
    return group


@router.post("/groups/{group_id}/join", response_model=GroupOut)
def join_group(
    group_id: int,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> ProjectGroup:
    student = user.student
    rules.check_student_not_in_group(student.group_id)
    group = db.scalar(select(ProjectGroup).where(ProjectGroup.id == group_id).with_for_update())
    if group is None:
        raise NotFound("Group not found.", "group_not_found")
    rules.check_group_has_room(len(group.students))
    student.group_id = group.id
    db.add(student)
    db.commit()
    db.refresh(group)
    return group


@router.get("/groups", response_model=list[GroupOut])
def list_groups(
    user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ProjectGroup]:
    """Students see only their own group; advisors see the groups assigned to them."""
    if user.role == Role.STUDENT:
        if user.student.group_id is None:
            return []
        return [get_group_or_404(db, user.student.group_id)]
    query = (
        select(ProjectGroup)
        .join(Project, Project.group_id == ProjectGroup.id)
        .where(Project.advisor_id == user.id)
        .order_by(ProjectGroup.id)
    )
    return list(db.scalars(query))


@router.get("/groups/{group_id}", response_model=GroupOut)
def get_group(
    group_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProjectGroup:
    group = get_group_or_404(db, group_id)
    ensure_group_access(user, group)
    return group


@router.post("/groups/{group_id}/project", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    group_id: int,
    body: ProjectCreate,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> Project:
    group = get_group_or_404(db, group_id)
    ensure_student_member(user, group)
    rules.check_group_has_no_project(group.project is not None)
    if db.get(Advisor, body.advisor_id) is None:
        raise NotFound("Advisor not found.", "advisor_not_found")
    project = Project(
        group_id=group.id,
        advisor_id=body.advisor_id,
        title=body.title,
        description=body.description,
    )
    db.add(project)
    db.commit()
    return project


@router.patch("/groups/{group_id}/project", response_model=ProjectOut)
def update_project(
    group_id: int,
    body: ProjectUpdate,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> Project:
    group = get_group_or_404(db, group_id)
    ensure_student_member(user, group)
    if group.project is None:
        raise NotFound("This group has no project yet.", "project_not_found")
    project = group.project
    if body.title is not None:
        project.title = body.title
    if body.description is not None:
        project.description = body.description
    db.commit()
    return project


@router.get("/groups/{group_id}/progress", response_model=ProgressOut)
def group_progress(
    group_id: int, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProgressOut:
    group = get_group_or_404(db, group_id)
    ensure_group_access(user, group)
    now = datetime.now(UTC)
    tasks = group.tasks
    counts = {s: sum(1 for t in tasks if t.status == s) for s in TaskStatus}
    open_tasks = [t for t in tasks if t.status != TaskStatus.DONE]
    upcoming = sorted(t.due_date for t in open_tasks if t.due_date > now)
    total = len(tasks)
    return ProgressOut(
        group_id=group.id,
        total_tasks=total,
        todo=counts[TaskStatus.TODO],
        in_progress=counts[TaskStatus.IN_PROGRESS],
        done=counts[TaskStatus.DONE],
        percent_done=round(100 * counts[TaskStatus.DONE] / total, 1) if total else 0.0,
        overdue_tasks=sum(1 for t in open_tasks if t.due_date <= now),
        next_due_date=upcoming[0] if upcoming else None,
    )
