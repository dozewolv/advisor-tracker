"""Create docs/jira/jira_import.csv: epics, user stories (with acceptance criteria
and linked requirement / test IDs), tasks and bugs for the JIRA CSV importer.

Sprint membership is given as a label (sprint-1 ... sprint-6) because JIRA's CSV
importer only accepts numeric sprint IDs; issues are moved into sprints with a
bulk edit after the import (see docs/jira/README.md).
"""

import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "jira" / "jira_import.csv"

EPICS = [
    (
        "E1",
        "Authentication and authorization",
        "Accounts for students and advisors, login, and access rules.",
    ),
    (
        "E2",
        "Group and project management",
        "Groups of at most two students, one project per group with an advisor.",
    ),
    ("E3", "Meeting scheduling", "Advisor availability slots and meeting requests."),
    ("E4", "Task tracking", "Tasks with description and due date, task status and progress."),
    ("E5", "Submission and feedback", "File submissions with versions, review and feedback history."),
    ("E6", "Testing and quality", "Test plan, unit/integration/system tests, static testing, bugs, UAT."),
    ("E7", "Project setup and design", "Requirements, UML design, database, repository and integrations."),
]

# (id, epic, sprint, summary, requirement IDs, acceptance criteria, test cases)
STORIES = [
    (
        "S1",
        "E1",
        5,
        "As a user I want to register as a student or advisor",
        "FR-AUTH-01",
        [
            "Student registers with student number, name, email, password",
            "Duplicate email or student number gives 409",
            "Invalid email or password shorter than 8 characters gives 422",
            "Names made only of spaces are rejected",
        ],
        "TC-I01, TC-I02, TC-I03, TC-I04, TC-I61",
    ),
    (
        "S2",
        "E1",
        5,
        "As a user I want to log in and log out securely",
        "FR-AUTH-02, NFR-02, NFR-03",
        [
            "Correct credentials and role return a token",
            "Wrong password and unknown email give the same 401 message",
            "Passwords are stored hashed",
            "Tokens expire after 8 hours; logout invalidates the token",
        ],
        "TC-I05, TC-I06, TC-I07, TC-I08, TC-I09, TC-I10",
    ),
    (
        "S3",
        "E1",
        5,
        "As a student I want my group's records to be private",
        "FR-AUTH-03, FR-AUTH-04, FR-AUTH-05",
        [
            "A student gets 403 for another group's group, tasks, progress, submissions and files",
            "An advisor only sees and manages groups assigned to them",
            "Role-only actions return 403 for the other role",
        ],
        "TC-I20, TC-I21, TC-I22, TC-I24, TC-I43, TC-I54",
    ),
    (
        "S4",
        "E2",
        5,
        "As a student I want to create a group",
        "FR-GRP-01, BR-02",
        ["Creator becomes the first member", "A student already in a group cannot create another (409)"],
        "TC-I12, TC-I15, TC-U03",
    ),
    (
        "S5",
        "E2",
        5,
        "As a student I want to join a classmate's group",
        "FR-GRP-02, BR-01",
        ["Second student can join", "Third student gets 409 group_full", "Unknown group gives 404"],
        "TC-I13, TC-I14, TC-I16, TC-U01, TC-U02",
    ),
    (
        "S6",
        "E2",
        5,
        "As a student I want to register our project and choose an advisor",
        "FR-GRP-03, FR-GRP-04, BR-03",
        [
            "Member creates the project with title, description and advisor",
            "Second project gives 409",
            "Unknown advisor gives 404",
            "Member can edit title and description",
        ],
        "TC-I17, TC-I18, TC-I19, TC-I25, TC-U04",
    ),
    (
        "S7",
        "E2",
        5,
        "As a user I want to see group details and my groups",
        "FR-GRP-05",
        ["Student sees only their own group", "Advisor sees only groups assigned to them"],
        "TC-I22, TC-I23",
    ),
    (
        "S8",
        "E3",
        5,
        "As an advisor I want to publish my available meeting times",
        "FR-MTG-01, BR-04, BR-05",
        [
            "Slot must start in the future and end after it starts",
            "Overlapping slots give 409; touching slots allowed",
            "Free slots can be deleted; booked or pending slots cannot",
        ],
        "TC-I26, TC-I27, TC-I28, TC-I29, TC-I42, TC-I62, TC-I64, TC-U05, TC-U06, TC-U07",
    ),
    (
        "S9",
        "E3",
        5,
        "As a student I want to see my advisor's free slots",
        "FR-MTG-02",
        [
            "Only the group advisor's future slots are listed, with a booked flag",
            "Student without a project gets 400",
        ],
        "TC-I30, TC-I31",
    ),
    (
        "S10",
        "E3",
        5,
        "As a student I want to request a meeting",
        "FR-MTG-03, BR-06, BR-07",
        [
            "Request is created as PENDING",
            "Booked or past slot is refused",
            "Same group cannot request the same slot twice",
            "Slots of other advisors are refused (403)",
        ],
        "TC-I32, TC-I33, TC-I34, TC-I36, TC-U08, TC-U09",
    ),
    (
        "S11",
        "E3",
        5,
        "As an advisor I want to approve or reject meeting requests",
        "FR-MTG-04, BR-06, BR-08",
        [
            "Approving books the slot and rejects other pending requests",
            "Only PENDING requests can be decided",
            "Other advisors get 403",
        ],
        "TC-I35, TC-I37, TC-I38, TC-I39, TC-U10",
    ),
    (
        "S12",
        "E3",
        5,
        "As a student I want to cancel a pending meeting request",
        "FR-MTG-05, FR-MTG-06",
        [
            "Member can cancel a PENDING request",
            "Other groups get 403",
            "After cancelling the slot can be requested again",
        ],
        "TC-I40, TC-I41",
    ),
    (
        "S13",
        "E4",
        5,
        "As an advisor I want to assign tasks with a due date",
        "FR-TSK-01, FR-TSK-03, BR-09",
        [
            "Task has title, description, due date; starts as TODO",
            "Past due date gives 400",
            "Only the group's advisor can assign tasks",
        ],
        "TC-I44, TC-I45, TC-I46, TC-U11",
    ),
    (
        "S14",
        "E4",
        5,
        "As an advisor I want to edit or delete tasks",
        "FR-TSK-02, BR-15",
        ["Advisor edits title, description and due date", "Task with submissions cannot be deleted (409)"],
        "TC-I47, TC-I48",
    ),
    (
        "S15",
        "E4",
        5,
        "As a student I want to mark a task as started",
        "FR-TSK-04, BR-10",
        ["TODO -> IN_PROGRESS allowed", "Students cannot set DONE"],
        "TC-I49, TC-U12",
    ),
    (
        "S16",
        "E4",
        5,
        "As a user I want to see a group's progress",
        "FR-TSK-05",
        ["Counts per status, percent done, overdue tasks, next due date"],
        "TC-I50",
    ),
    (
        "S17",
        "E5",
        5,
        "As a student I want to upload my work for a task",
        "FR-SUB-01, BR-11, BR-12, BR-16, NFR-04",
        [
            "Each upload is a new version",
            "Late uploads are accepted and flagged",
            "Empty or >10 MB files are refused",
            "No upload after approval",
            "Older unreviewed version becomes SUPERSEDED",
        ],
        "TC-I51, TC-I52, TC-I53, TC-I56, TC-I63, TC-U13, TC-U14, TC-U15",
    ),
    (
        "S18",
        "E5",
        5,
        "As an advisor I want to approve work or request a revision",
        "FR-SUB-02, BR-13, BR-14",
        [
            "Only the latest unreviewed version can be reviewed",
            "Revision request needs a comment",
            "Approval sets the task to DONE",
            "Other advisors get 403",
        ],
        "TC-I55, TC-I57, TC-I58, TC-U16, TC-U17",
    ),
    (
        "S19",
        "E5",
        5,
        "As a user I want to see all versions and feedback",
        "FR-SUB-03, BR-15",
        ["History lists every version with its feedback, oldest first"],
        "TC-I55, TC-I63",
    ),
    (
        "S20",
        "E5",
        5,
        "As a user I want to download a submitted file",
        "FR-SUB-04, NFR-02",
        ["Exact uploaded bytes are returned as an attachment", "File names cannot inject headers"],
        "TC-I59, TC-I60",
    ),
]

# (id, epic or parent, sprint, type, summary, description, status)
TASKS = [
    (
        "T1",
        "E7",
        1,
        "Task",
        "Analyse the problem and stakeholders",
        "Problem statement, users, scope and out-of-scope (SRS 1.1-1.3).",
        "Done",
    ),
    (
        "T2",
        "E7",
        1,
        "Task",
        "Decide open business rules",
        "Meeting approval, late submissions, approved submissions etc. BR-01..BR-15 (SRS 1.4).",
        "Done",
    ),
    (
        "T3",
        "E7",
        1,
        "Task",
        "Write functional and non-functional requirements",
        "FR-AUTH, FR-GRP, FR-MTG, FR-TSK, FR-SUB, NFR-01..08 in docs/01_requirements.md.",
        "Done",
    ),
    (
        "T4",
        "E7",
        1,
        "Task",
        "Create epics and user stories with acceptance criteria in JIRA",
        "Backlog with 7 epics and 20 stories; each story lists requirement and test IDs.",
        "Done",
    ),
    ("T5", "E7", 2, "Task", "Use case diagram", "docs/uml/01_use_case.mmd", "Done"),
    ("T6", "E7", 2, "Task", "Class diagram", "docs/uml/02_class_diagram.mmd", "Done"),
    ("T7", "E7", 2, "Task", "Sequence diagrams (meeting, submission)", "docs/uml/04 and 05", "Done"),
    ("T8", "E7", 2, "Task", "State and activity diagrams", "docs/uml/06, 07, 08", "Done"),
    (
        "T9",
        "E7",
        2,
        "Task",
        "Reorganise JIRA backlog into sprints",
        "Labels sprint-1..sprint-6, epics as parents.",
        "Done",
    ),
    (
        "T10",
        "E7",
        3,
        "Task",
        "Design the database (ER diagram)",
        "docs/uml/03_er_diagram.mmd; students in their own table, dynamic group size.",
        "Done",
    ),
    (
        "T11",
        "E7",
        3,
        "Task",
        "Set up PostgreSQL with Docker",
        "docker-compose.yml with postgres:16 and a separate test database (no SQLite).",
        "Done",
    ),
    (
        "T12",
        "E7",
        3,
        "Task",
        "Create tables from the models",
        "SQLAlchemy models in app/models.py; tables created on start-up.",
        "Done",
    ),
    (
        "T13",
        "E7",
        4,
        "Task",
        "Create the project skeleton",
        "FastAPI app, config, database session, error handling.",
        "Done",
    ),
    (
        "T14",
        "E7",
        4,
        "Task",
        "Create the data models",
        "Advisor, Student, ProjectGroup, Project, AvailabilitySlot, MeetingRequest, Task, Submission, Feedback, SessionToken.",
        "Done",
    ),
    (
        "T15",
        "E7",
        4,
        "Task",
        "Create the GitHub repository",
        "Repository with README, .gitignore, requirements.",
        "Done",
    ),
    (
        "T16",
        "E7",
        4,
        "Task",
        "Connect GitHub to JIRA",
        "Install GitHub for Jira; commit messages contain issue keys.",
        "To Do",
    ),
    (
        "T17",
        "E6",
        5,
        "Task",
        "Implement business rules as pure functions",
        "app/rules.py, BR-01..BR-16.",
        "Done",
    ),
    (
        "T18",
        "E6",
        6,
        "Task",
        "Write the test plan",
        "docs/03_test_plan.md: levels, techniques, environment, entry/exit criteria.",
        "Done",
    ),
    ("T19", "E6", 6, "Task", "Unit tests for business rules", "tests/test_rules.py, TC-U01..TC-U17.", "Done"),
    (
        "T20",
        "E6",
        6,
        "Task",
        "Integration tests for all endpoints on PostgreSQL",
        "tests/test_auth.py, test_groups.py, test_meetings.py, test_tasks.py.",
        "Done",
    ),
    (
        "T21",
        "E6",
        6,
        "Task",
        "Static testing: code review, ruff, bandit",
        "docs/06_static_testing.md; 4 review findings, 20 tool findings fixed or triaged.",
        "Done",
    ),
    (
        "T22",
        "E6",
        6,
        "Task",
        "Traceability matrix",
        "docs/05_traceability.md, generated from test docstrings; 49/49 requirements.",
        "Done",
    ),
    (
        "T23",
        "E6",
        6,
        "Task",
        "Regression run after bug fixes",
        "Full suite after each fix: 90 passed, 96% coverage.",
        "Done",
    ),
    (
        "T24",
        "E6",
        6,
        "Task",
        "User acceptance testing with demo data",
        "Run UAT-01..UAT-13 in Swagger UI and fill in docs/08_user_acceptance.md.",
        "To Do",
    ),
    ("T25", "E6", 6, "Task", "Document LLM usage", "docs/09_llm_usage.md", "Done"),
]

BUGS = [
    (
        "B1",
        "E6",
        6,
        "BUG-01: Names made only of spaces are accepted",
        "Steps: POST /auth/register/student with full_name '   '; POST /groups with name '    '.\n"
        "Expected: 422. Actual: 201 Created.\nSeverity: Medium. Fix: strip whitespace before length check.\n"
        "Re-test: TC-I61 passes; full regression suite passes.",
    ),
    (
        "B2",
        "E6",
        6,
        "BUG-02: Deleting a slot that has meeting requests crashes the server (500)",
        "Steps: advisor creates slot; student requests it; advisor DELETE /slots/{id}.\n"
        "Expected: 409 and the request is kept. Actual: 500 Internal Server Error (NotNullViolation on meeting_requests.slot_id).\n"
        "Severity: High. Fix: refuse delete when a request is pending; delete closed requests with the slot.\n"
        "Re-test: TC-I62, TC-I64 pass; full regression suite passes.",
    ),
    (
        "B3",
        "E6",
        6,
        "BUG-03: Unreviewed older submission stays SUBMITTED forever",
        "Steps: upload v1, upload v2 before review, GET /tasks/{id}/submissions.\n"
        "Expected: v1 marked as replaced. Actual: both SUBMITTED; v1 can never be reviewed.\n"
        "Severity: Medium. Fix: new SUPERSEDED state and rule BR-16.\nRe-test: TC-I63 passes; full regression suite passes.",
    ),
]


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for eid, name, desc in EPICS:
        rows.append([eid, "Epic", name, desc, "", "", "", "Done" if eid != "E6" else "In Progress", "Medium"])
    for sid, epic, sprint, summary, reqs, criteria, tests in STORIES:
        desc = (
            "Acceptance criteria:\n"
            + "\n".join(f"- {c}" for c in criteria)
            + f"\n\nRequirements: {reqs}\nVerified by tests: {tests}"
        )
        rows.append([sid, "Story", summary, desc, epic, f"sprint-{sprint}", "user-story", "Done", "Medium"])
    for tid, parent, sprint, kind, summary, desc, status in TASKS:
        rows.append([tid, kind, summary, desc, parent, f"sprint-{sprint}", "", status, "Medium"])
    for bid, epic, sprint, summary, desc in BUGS:
        priority = "High" if bid == "B2" else "Medium"
        rows.append([bid, "Bug", summary, desc, epic, f"sprint-{sprint}", "bug", "Done", priority])

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Issue id",
                "Issue Type",
                "Summary",
                "Description",
                "Parent id",
                "Labels",
                "Labels",
                "Status",
                "Priority",
            ]
        )
        w.writerows(rows)
    print(f"{len(rows)} issues -> {OUT}")


if __name__ == "__main__":
    main()
