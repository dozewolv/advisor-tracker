# 2. Design: UML Diagrams, Data Model and API

All diagrams are written in Mermaid (`docs/uml/*.mmd`, readable text, versioned in Git) and rendered to PNG next to them. GitHub also renders Mermaid directly.

## 2.1 Architecture

![Architecture](uml/09_architecture.png)

- **FastAPI** (Python 3.12) REST API; Swagger UI at `/docs` for manual and acceptance testing.
- **PostgreSQL 16** (no SQLite); a separate `advisor_tracker_test` database for automated tests.
- Layers: routers (HTTP) → `deps.py` (authentication and authorization) → `rules.py` (business rules, pure functions) → SQLAlchemy models.
- Keeping the rules in pure functions makes each rule testable on its own (unit tests), while the routers are tested end to end against the real database (integration tests).
- Everything runs with `docker compose up`.

## 2.2 Use case diagram

![Use cases](uml/01_use_case.png)

## 2.3 Class diagram (domain model)

![Class diagram](uml/02_class_diagram.png)

## 2.4 Entity–relationship diagram (database)

![ER diagram](uml/03_er_diagram.png)

Design notes:
- Students and advisors are separate tables ("1 table for 1 student").
- Group membership is a nullable `students.group_id`, so group size is **dynamic**: the table structure has no fixed `student1/student2` columns. The maximum of 2 is a business rule (BR-01).
- `projects.group_id` is unique, so the database itself enforces one project per group (BR-03).
- `(task_id, version)` is unique, so two submissions cannot get the same version number.
- Session tokens are stored as SHA-256 hashes; passwords as salted PBKDF2 hashes.

## 2.5 Sequence diagrams

**Meeting request and approval**

![Meeting sequence](uml/04_sequence_meeting.png)

**Task, submission and review**

![Submission sequence](uml/05_sequence_submission.png)

## 2.6 State diagrams

**Meeting request**

![Meeting states](uml/06_state_meeting.png)

**Task and submission version**

![Task and submission states](uml/07_state_submission_task.png)

## 2.7 Activity diagram: submission and review cycle

![Submission activity](uml/08_activity_submission.png)

## 2.8 API endpoints

All endpoints except registration, login and `/health` need `Authorization: Bearer <token>`.

| Method | Path | Who | Requirement |
|---|---|---|---|
| POST | /auth/register/student | anyone | FR-AUTH-01 |
| POST | /auth/register/advisor | anyone | FR-AUTH-01 |
| POST | /auth/login | anyone | FR-AUTH-02 |
| POST | /auth/logout | logged in | FR-AUTH-02 |
| GET | /auth/me | logged in | FR-AUTH-02 |
| GET | /auth/advisors | logged in | FR-GRP-03 |
| GET | /groups | student: own; advisor: assigned | FR-GRP-05, FR-AUTH-03/04 |
| POST | /groups | student | FR-GRP-01 |
| POST | /groups/{id}/join | student | FR-GRP-02 |
| GET | /groups/{id} | member or advisor | FR-GRP-05 |
| POST | /groups/{id}/project | member | FR-GRP-03 |
| PATCH | /groups/{id}/project | member | FR-GRP-04 |
| GET | /groups/{id}/progress | member or advisor | FR-TSK-05 |
| GET | /slots | advisor: own; student: own advisor's | FR-MTG-01/02 |
| POST | /slots | advisor | FR-MTG-01 |
| DELETE | /slots/{id} | slot owner | FR-MTG-01 |
| GET | /meetings | student: group's; advisor: own slots' | FR-MTG-06 |
| POST | /meetings | student | FR-MTG-03 |
| POST | /meetings/{id}/approve | slot owner | FR-MTG-04 |
| POST | /meetings/{id}/reject | slot owner | FR-MTG-04 |
| POST | /meetings/{id}/cancel | member | FR-MTG-05 |
| POST | /groups/{id}/tasks | group's advisor | FR-TSK-01 |
| GET | /groups/{id}/tasks | member or advisor | FR-TSK-03 |
| GET | /tasks/{id} | member or advisor | FR-TSK-03 |
| PATCH | /tasks/{id} | group's advisor | FR-TSK-02 |
| DELETE | /tasks/{id} | group's advisor | FR-TSK-02 |
| PATCH | /tasks/{id}/status | member | FR-TSK-04 |
| POST | /tasks/{id}/submissions | member | FR-SUB-01 |
| GET | /tasks/{id}/submissions | member or advisor | FR-SUB-03 |
| GET | /submissions/{id}/file | member or advisor | FR-SUB-04 |
| POST | /submissions/{id}/review | group's advisor | FR-SUB-02 |
| GET | /health | anyone | – |

Error responses (NFR-05): `400` broken business rule, `401` not logged in, `403` not allowed, `404` not found, `409` conflict with current state, `422` invalid input. Body: `{"error": "<code>", "message": "<text>"}`.
