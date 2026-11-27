"""Advisor availability and meeting requests (Epic: Meeting Scheduling)."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import rules
from app.db import get_db
from app.deps import CurrentUser, get_current_user, require_advisor, require_student
from app.errors import BadRequest, Conflict, Forbidden, NotFound
from app.models import AvailabilitySlot, MeetingRequest, MeetingStatus, ProjectGroup, Role
from app.schemas import MeetingCreate, MeetingOut, SlotCreate, SlotOut

router = APIRouter(tags=["meetings"])


def _now() -> datetime:
    return datetime.now(UTC)


def _slot_out(slot: AvailabilitySlot) -> SlotOut:
    out = SlotOut.model_validate(slot)
    out.is_booked = any(r.status == MeetingStatus.APPROVED for r in slot.requests)
    return out


def _student_advisor_id(db: Session, user: CurrentUser) -> int:
    """The advisor of the student's group project, or 400 if there is none yet."""
    if user.student.group_id is None:
        raise BadRequest("Join or create a group first.", "no_group")
    group = db.get(ProjectGroup, user.student.group_id)
    if group.project is None:
        raise BadRequest("Your group needs a project with an advisor first.", "no_project")
    return group.project.advisor_id


@router.post("/slots", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
def create_slot(
    body: SlotCreate,
    user: CurrentUser = Depends(require_advisor),
    db: Session = Depends(get_db),
) -> SlotOut:
    rules.check_time_range(body.start_at, body.end_at, _now())
    existing = [(s.start_at, s.end_at) for s in user.advisor.slots]
    rules.check_no_overlap(body.start_at, body.end_at, existing)
    slot = AvailabilitySlot(advisor_id=user.id, start_at=body.start_at, end_at=body.end_at)
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return _slot_out(slot)


@router.get("/slots", response_model=list[SlotOut])
def list_slots(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> list[SlotOut]:
    """Advisors see their own slots. Students see their own advisor's future slots."""
    if user.role == Role.ADVISOR:
        advisor_id = user.id
        query = select(AvailabilitySlot).where(AvailabilitySlot.advisor_id == advisor_id)
    else:
        advisor_id = _student_advisor_id(db, user)
        query = select(AvailabilitySlot).where(
            AvailabilitySlot.advisor_id == advisor_id, AvailabilitySlot.start_at > _now()
        )
    return [_slot_out(s) for s in db.scalars(query.order_by(AvailabilitySlot.start_at))]


@router.delete("/slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_slot(
    slot_id: int, user: CurrentUser = Depends(require_advisor), db: Session = Depends(get_db)
) -> None:
    slot = db.get(AvailabilitySlot, slot_id)
    if slot is None:
        raise NotFound("Slot not found.", "slot_not_found")
    if slot.advisor_id != user.id:
        raise Forbidden("You can only delete your own slots.", "not_your_slot")
    if any(r.status == MeetingStatus.APPROVED for r in slot.requests):
        raise Conflict("A slot with an approved meeting cannot be deleted.", "slot_booked")
    if any(r.status == MeetingStatus.PENDING for r in slot.requests):
        raise Conflict("This slot has pending requests. Approve or reject them first.", "slot_has_requests")
    db.delete(slot)
    db.commit()


@router.post("/meetings", response_model=MeetingOut, status_code=status.HTTP_201_CREATED)
def request_meeting(
    body: MeetingCreate,
    user: CurrentUser = Depends(require_student),
    db: Session = Depends(get_db),
) -> MeetingRequest:
    advisor_id = _student_advisor_id(db, user)
    slot = db.scalar(select(AvailabilitySlot).where(AvailabilitySlot.id == body.slot_id).with_for_update())
    if slot is None:
        raise NotFound("Slot not found.", "slot_not_found")
    if slot.advisor_id != advisor_id:
        raise Forbidden("You can only request slots of your own advisor.", "not_your_advisor")
    rules.check_slot_bookable(slot.start_at, _now(), [r.status for r in slot.requests])
    group_id = user.student.group_id
    rules.check_no_open_request([r.status for r in slot.requests if r.group_id == group_id])
    meeting = MeetingRequest(
        slot_id=slot.id,
        group_id=group_id,
        requested_by_student_id=user.id,
        note=body.note,
    )
    db.add(meeting)
    db.commit()
    return meeting


@router.get("/meetings", response_model=list[MeetingOut])
def list_meetings(
    user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[MeetingRequest]:
    """Students see their group's requests; advisors see requests for their slots."""
    if user.role == Role.STUDENT:
        if user.student.group_id is None:
            return []
        query = select(MeetingRequest).where(MeetingRequest.group_id == user.student.group_id)
    else:
        query = (
            select(MeetingRequest)
            .join(AvailabilitySlot, AvailabilitySlot.id == MeetingRequest.slot_id)
            .where(AvailabilitySlot.advisor_id == user.id)
        )
    return list(db.scalars(query.order_by(MeetingRequest.id)))


def _get_meeting(db: Session, meeting_id: int) -> MeetingRequest:
    meeting = db.get(MeetingRequest, meeting_id)
    if meeting is None:
        raise NotFound("Meeting request not found.", "meeting_not_found")
    return meeting


def _decide(db: Session, user: CurrentUser, meeting_id: int, new_status: MeetingStatus) -> MeetingRequest:
    meeting = _get_meeting(db, meeting_id)
    if meeting.slot.advisor_id != user.id:
        raise Forbidden("This request is not for one of your slots.", "not_your_slot")
    rules.check_meeting_is_pending(meeting.status)
    if new_status == MeetingStatus.APPROVED:
        rules.check_slot_bookable(meeting.slot.start_at, _now(), [r.status for r in meeting.slot.requests])
    now = _now()
    meeting.status = new_status
    meeting.decided_at = now
    if new_status == MeetingStatus.APPROVED:
        # BR-06: once a slot is booked, other pending requests for it are rejected.
        for other in meeting.slot.requests:
            if other.id != meeting.id and other.status == MeetingStatus.PENDING:
                other.status = MeetingStatus.REJECTED
                other.decided_at = now
    db.commit()
    return meeting


@router.post("/meetings/{meeting_id}/approve", response_model=MeetingOut)
def approve_meeting(
    meeting_id: int, user: CurrentUser = Depends(require_advisor), db: Session = Depends(get_db)
) -> MeetingRequest:
    return _decide(db, user, meeting_id, MeetingStatus.APPROVED)


@router.post("/meetings/{meeting_id}/reject", response_model=MeetingOut)
def reject_meeting(
    meeting_id: int, user: CurrentUser = Depends(require_advisor), db: Session = Depends(get_db)
) -> MeetingRequest:
    return _decide(db, user, meeting_id, MeetingStatus.REJECTED)


@router.post("/meetings/{meeting_id}/cancel", response_model=MeetingOut)
def cancel_meeting(
    meeting_id: int, user: CurrentUser = Depends(require_student), db: Session = Depends(get_db)
) -> MeetingRequest:
    meeting = _get_meeting(db, meeting_id)
    if meeting.group_id != user.student.group_id:
        raise Forbidden("You can only cancel your own group's requests.", "not_your_group")
    rules.check_meeting_is_pending(meeting.status)
    meeting.status = MeetingStatus.CANCELLED
    meeting.decided_at = _now()
    db.commit()
    return meeting
