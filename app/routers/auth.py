"""Registration, login and the current user (Epic: Authentication)."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import TOKEN_TTL_HOURS
from app.db import get_db
from app.deps import CurrentUser, bearer, get_current_user
from app.errors import Conflict, Unauthorized
from app.models import Advisor, Role, SessionToken, Student
from app.schemas import (
    AdvisorOut,
    AdvisorRegister,
    LoginRequest,
    MeOut,
    StudentOut,
    StudentRegister,
    TokenResponse,
)
from app.security import hash_password, hash_token, new_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def _email_taken(db: Session, email: str) -> bool:
    email = email.lower()
    in_students = db.scalar(select(func.count()).where(func.lower(Student.email) == email))
    in_advisors = db.scalar(select(func.count()).where(func.lower(Advisor.email) == email))
    return bool(in_students or in_advisors)


@router.post("/register/student", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def register_student(body: StudentRegister, db: Session = Depends(get_db)) -> Student:
    if _email_taken(db, body.email):
        raise Conflict("Email is already registered.", "email_taken")
    if db.scalar(select(Student).where(Student.student_no == body.student_no)):
        raise Conflict("Student number is already registered.", "student_no_taken")
    student = Student(
        student_no=body.student_no,
        full_name=body.full_name,
        email=body.email.lower(),
        password_hash=hash_password(body.password),
    )
    db.add(student)
    db.commit()
    return student


@router.post("/register/advisor", response_model=AdvisorOut, status_code=status.HTTP_201_CREATED)
def register_advisor(body: AdvisorRegister, db: Session = Depends(get_db)) -> Advisor:
    if _email_taken(db, body.email):
        raise Conflict("Email is already registered.", "email_taken")
    advisor = Advisor(
        full_name=body.full_name,
        email=body.email.lower(),
        password_hash=hash_password(body.password),
    )
    db.add(advisor)
    db.commit()
    return advisor


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    model = Student if body.role == Role.STUDENT else Advisor
    user = db.scalar(select(model).where(model.email == body.email.lower()))
    # Same message for "no such user" and "wrong password" (NFR-02).
    if user is None or not verify_password(body.password, user.password_hash):
        raise Unauthorized("Email or password is incorrect.", "bad_credentials")
    token = new_token()
    db.add(
        SessionToken(
            token_hash=hash_token(token),
            role=body.role,
            user_id=user.id,
            expires_at=datetime.now(UTC) + timedelta(hours=TOKEN_TTL_HOURS),
        )
    )
    db.commit()
    return TokenResponse(access_token=token, role=body.role, user_id=user.id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    user: CurrentUser = Depends(get_current_user),
    creds=Depends(bearer),
    db: Session = Depends(get_db),
) -> None:
    session = db.get(SessionToken, hash_token(creds.credentials))
    if session is not None:
        db.delete(session)
        db.commit()


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser = Depends(get_current_user)) -> MeOut:
    if user.role == Role.STUDENT:
        return MeOut(role=user.role, student=StudentOut.model_validate(user.student))
    return MeOut(role=user.role, advisor=AdvisorOut.model_validate(user.advisor))


@router.get("/advisors", response_model=list[AdvisorOut])
def list_advisors(_: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Advisor]:
    """Students use this list to pick an advisor for their project."""
    return list(db.scalars(select(Advisor).order_by(Advisor.full_name)))
