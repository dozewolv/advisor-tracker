"""Demo data for manual testing and the user acceptance walkthrough.

Run with:  docker compose run --rm app python -m app.seed
All demo accounts use the password  Demo12345
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db import Base, SessionLocal, engine
from app.models import Advisor, AvailabilitySlot, Project, ProjectGroup, Student, Task
from app.security import hash_password

PASSWORD = "Demo12345"  # noqa: S105  # nosec B105 - published demo password, demo data only


def run() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if db.scalar(select(Advisor).where(Advisor.email == "emre.hoca@demo.edu")):
        print("Demo data already exists.")
        return
    pw = hash_password(PASSWORD)
    advisor = Advisor(full_name="Dr. Emre Demo", email="emre.hoca@demo.edu", password_hash=pw)
    other_advisor = Advisor(full_name="Dr. Ayşe Demo", email="ayse.hoca@demo.edu", password_hash=pw)
    db.add_all([advisor, other_advisor])
    db.flush()

    s1 = Student(student_no="240700001", full_name="Ali Demo", email="ali@demo.edu", password_hash=pw)
    s2 = Student(student_no="240700002", full_name="Zeynep Demo", email="zeynep@demo.edu", password_hash=pw)
    s3 = Student(student_no="240700003", full_name="Can Demo", email="can@demo.edu", password_hash=pw)
    db.add_all([s1, s2, s3])
    db.flush()

    group = ProjectGroup(name="Team Atlas", created_by_student_id=s1.id)
    db.add(group)
    db.flush()
    s1.group_id = group.id
    s2.group_id = group.id
    db.add(
        Project(
            group_id=group.id,
            advisor_id=advisor.id,
            title="Smart Campus Navigation",
            description="Indoor navigation app for the campus.",
        )
    )

    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    for day in (1, 2, 3):
        start = now + timedelta(days=day, hours=2)
        db.add(AvailabilitySlot(advisor_id=advisor.id, start_at=start, end_at=start + timedelta(minutes=30)))

    db.add_all(
        [
            Task(
                group_id=group.id,
                advisor_id=advisor.id,
                title="Requirements document",
                description="Write the SRS with use cases.",
                due_date=now + timedelta(days=7),
            ),
            Task(
                group_id=group.id,
                advisor_id=advisor.id,
                title="UI mock-ups",
                description="Prepare mock-ups for the main screens.",
                due_date=now + timedelta(days=14),
            ),
        ]
    )
    db.commit()
    db.close()
    print("Demo data created. Password for every account:", PASSWORD)
    print("Advisor: emre.hoca@demo.edu | Students: ali@demo.edu, zeynep@demo.edu (Team Atlas), can@demo.edu")


if __name__ == "__main__":
    run()
