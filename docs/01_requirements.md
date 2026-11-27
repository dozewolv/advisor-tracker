# 1. Software Requirements Specification: Advisor Tracker

**Project:** Öğrenci–Danışman Görüşme ve Proje Takip Sistemi (Student–Advisor Meeting and Project Tracking System)
**Course:** SE 342 Software Validation and Testing, Fall 2026, Dr. Emre Atlıer Olca
**Author:** Mert Meriç Birgül (individual project)
**Version:** 1.0

## 1.1 Problem

In capstone and similar student projects, meeting plans, assigned tasks, submitted files and feedback are spread over email, messaging apps and shared drives. It is hard to see which task is due when, which submission is waiting for a correction, and how far a project has progressed. Advisor Tracker keeps all of this in one place.

## 1.2 Stakeholders and users

| Stakeholder | Role in the system | Main need |
|---|---|---|
| Student | User (STUDENT) | Form a group, meet the advisor, see tasks, submit work, read feedback |
| Advisor (faculty member) | User (ADVISOR) | Offer meeting times, assign tasks, review submissions, follow progress |
| Course instructor | Reviewer of this project | Traceable requirements and evidence that they are met |

## 1.3 Scope

**In scope:** accounts and login for the two roles; groups of at most two students; one project per group with an assigned advisor; advisor availability slots and meeting requests; tasks with description and due date; file submissions with versions, review and feedback; progress summary; role- and group-based authorization; a REST API with interactive documentation (Swagger UI).

**Out of scope (project boundaries):** a graphical front end beyond Swagger UI; email or push notifications; calendar integration; an administrator role and university single sign-on; grading; virus scanning of uploaded files.

## 1.4 Business rules decided during analysis

The brief leaves several rules open ("how are meetings approved, how are late submissions handled, can an approved submission be changed"). These are the decisions, and each is enforced in `app/rules.py` and tested:

| ID | Rule | Decision and reason |
|---|---|---|
| BR-01 | Group size | At most 2 students. A group with 2 members rejects new members. |
| BR-02 | One group per student | A student can belong to only one group at a time. |
| BR-03 | One project per group | A group has exactly one project; a second one is rejected. |
| BR-04 | Valid slot times | A slot must start in the future and end after it starts. |
| BR-05 | No overlapping slots | An advisor's slots must not overlap. Slots that only touch (10:00–10:30, 10:30–11:00) are allowed. |
| BR-06 | Meeting approval | Students request a slot; the **advisor approves or rejects**. A slot is booked by one approved request; approving it automatically rejects the other pending requests for that slot. Past or booked slots cannot be requested. |
| BR-07 | No duplicate requests | A group can have only one open (pending or approved) request per slot. After cancelling, it can request again. |
| BR-08 | Final meeting states | Only PENDING requests can be approved, rejected or cancelled. APPROVED, REJECTED and CANCELLED are final. |
| BR-09 | Due dates | A task's due date must be in the future when it is created or changed. |
| BR-10 | Task status changes by students | Students may only move a task from TODO to IN_PROGRESS. A task becomes DONE only when the advisor approves a submission. |
| BR-11 | **Late submissions** | Late submissions are **accepted but flagged** (`is_late = true`) so the advisor decides how to treat them. Rejecting them outright would hide work from the advisor. |
| BR-12 | **Approved submissions are final** | After a version is approved, **no new versions can be uploaded** and the approved version cannot be changed. |
| BR-13 | Reviewing | Only the latest version, still waiting for review, can be reviewed. |
| BR-14 | Revision comment | A revision request must include a comment saying what to fix. Approval may have an empty comment. |
| BR-15 | History is kept | Every version and every piece of feedback is kept. A task with submissions cannot be deleted. |
| BR-16 | Replacing an unreviewed version | If a student uploads a new version before the previous one is reviewed, the previous one becomes SUPERSEDED. (Added after BUG-03.) |

## 1.5 Functional requirements

### Authentication and authorization (Epic E1)
| ID | Requirement |
|---|---|
| FR-AUTH-01 | Students (student number, name, email, password) and advisors (name, email, password) can register. Emails and student numbers are unique. |
| FR-AUTH-02 | Users log in with email, password and role and receive a token; they can log out, which invalidates the token. |
| FR-AUTH-03 | A student can only read or change records (group, project, tasks, meetings, submissions, files) of their own group. |
| FR-AUTH-04 | An advisor can only manage groups whose project is assigned to them, and only their own slots and meeting requests. |
| FR-AUTH-05 | Actions are limited by role: only students create/join groups, request meetings and upload; only advisors create slots, decide meetings, assign tasks and review. |

### Group and project management (Epic E2)
| ID | Requirement |
|---|---|
| FR-GRP-01 | A student can create a group and becomes its first member. |
| FR-GRP-02 | A student can join an existing group (BR-01, BR-02). |
| FR-GRP-03 | A group member can create the group's project (title, description) and choose an advisor from the list of advisors. |
| FR-GRP-04 | A group member can edit the project title and description. |
| FR-GRP-05 | Users can view group details: members and project. Advisors can list the groups assigned to them. |

### Meeting scheduling (Epic E3)
| ID | Requirement |
|---|---|
| FR-MTG-01 | An advisor can create availability slots and delete free slots (BR-04, BR-05). |
| FR-MTG-02 | A student can list the future slots of their group's advisor, with a "booked" flag. |
| FR-MTG-03 | A student can request a meeting for a slot, with an optional note (BR-06, BR-07). |
| FR-MTG-04 | An advisor can approve or reject a pending request (BR-06, BR-08). |
| FR-MTG-05 | A student can cancel their group's pending request. |
| FR-MTG-06 | Students and advisors can track meeting requests and their status. |

### Task tracking (Epic E4)
| ID | Requirement |
|---|---|
| FR-TSK-01 | An advisor can assign a task with a title, description and due date to one of their groups (BR-09). |
| FR-TSK-02 | An advisor can edit a task and delete a task that has no submissions (BR-15). |
| FR-TSK-03 | Group members and the advisor can list the group's tasks with their status. |
| FR-TSK-04 | A group member can mark a task as started (BR-10). |
| FR-TSK-05 | A progress summary shows, per group: number of tasks per status, percent done, overdue tasks and the next due date. |

### Submission and feedback (Epic E5)
| ID | Requirement |
|---|---|
| FR-SUB-01 | A group member can upload a file for a task. Each upload is a new version (BR-11, BR-12, BR-16). |
| FR-SUB-02 | The group's advisor can review the latest version: approve it, or request a revision with a comment (BR-13, BR-14). |
| FR-SUB-03 | Members and the advisor can see the full submission history with all feedback (BR-15). |
| FR-SUB-04 | Members and the advisor can download a submitted file. |

## 1.6 Non-functional requirements

| ID | Category | Requirement | How it is verified |
|---|---|---|---|
| NFR-01 | Data | Data is stored in a relational PostgreSQL database (not SQLite). Students are kept in their own table and linked to groups, so group size is not fixed by the table structure. | Tests run on PostgreSQL; ER diagram |
| NFR-02 | Security | Passwords are stored as salted PBKDF2-SHA256 hashes; login errors do not reveal whether an email exists; tokens are stored hashed; response headers cannot be injected through file names. | TC-I05, TC-I07, TC-I60, bandit scan |
| NFR-03 | Security | Login tokens expire after 8 hours (configurable). | TC-I09 |
| NFR-04 | Reliability | Uploads must have a file name, must not be empty and must be at most 10 MB. | TC-U15, TC-I53 |
| NFR-05 | Usability of the API | Invalid input returns 422 with field details; rule violations return 400/401/403/404/409 with a JSON body `{"error", "message"}`. | TC-I04, TC-I08, TC-I29, TC-I61 |
| NFR-06 | Documentation | The API is self-documented with OpenAPI; Swagger UI at `/docs`. | TC-I11 |
| NFR-07 | Maintainability | Business rules are isolated in `app/rules.py`; automated tests cover at least 80% of the code. | Coverage report (96%) |
| NFR-08 | Code quality | No findings from the ruff linter and the bandit security scanner. | Static testing report |

## 1.7 Assumptions

- Advisors register themselves; in a real deployment an administrator or university SSO would create advisor accounts (out of scope).
- Times are stored with time zones (UTC in the database); clients must send times with a time zone, e.g. `2026-12-01T10:00:00+03:00`.
- "Stakeholder interviews" were simulated: the decisions above were taken from the brief, the instructor's notes in class (no SQLite, students in their own table, dynamic group size) and common practice in capstone supervision.
