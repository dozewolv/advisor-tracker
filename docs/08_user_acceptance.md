# 8. User Acceptance Testing

**Purpose:** check that the system meets the users' needs and the acceptance criteria of each user story (validation), from the point of view of a student and an advisor.

**How:** start the system with demo data, open Swagger UI at http://localhost:8000/docs, log in as the demo users and follow each scenario. Every scenario also has an automated equivalent that passes.

```bash
docker compose up -d --build
docker compose run --rm app python -m app.seed
```

Demo accounts (password `Demo12345` for all): advisor `emre.hoca@demo.edu`; students `ali@demo.edu` and `zeynep@demo.edu` (group "Team Atlas"), `can@demo.edu` (no group). To log in through Swagger UI: call `POST /auth/login`, copy `access_token`, click **Authorize** and paste it.

| # | User story (JIRA) | Scenario and acceptance criteria | Automated equivalent | Manual result |
|---|---|---|---|---|
| UAT-01 | As a student I want to form a group with a classmate | Can logs in, creates a group; a third student cannot join a full group (409 "group_full"). | TC-I12, TC-I14 | ☐ Pass ☐ Fail |
| UAT-02 | As a student I want to register our project and choose an advisor | Can creates a project and picks Dr. Ayşe from `GET /auth/advisors`; a second project is refused. | TC-I17, TC-I25 | ☐ Pass ☐ Fail |
| UAT-03 | As an advisor I want to publish my available meeting times | Emre adds a slot for tomorrow; an overlapping slot is refused; a slot in the past is refused. | TC-I26, TC-I27, TC-I28 | ☐ Pass ☐ Fail |
| UAT-04 | As a student I want to request a meeting in a free slot | Ali lists the slots (sees only Emre's future slots) and requests one; status is PENDING. | TC-I30, TC-I32 | ☐ Pass ☐ Fail |
| UAT-05 | As an advisor I want to approve or reject requests | Emre approves Ali's request; the slot shows `is_booked = true`; other pending requests for it are rejected. | TC-I35, TC-I37 | ☐ Pass ☐ Fail |
| UAT-06 | As a student I want to cancel a request I no longer need | Zeynep cancels a pending request; it becomes CANCELLED and the slot can be requested again. | TC-I40, TC-I41 | ☐ Pass ☐ Fail |
| UAT-07 | As an advisor I want to assign tasks with a deadline | Emre assigns "Use case diagrams" with a due date to Team Atlas; Ali sees it as TODO. A past due date is refused. | TC-I44, TC-I45 | ☐ Pass ☐ Fail |
| UAT-08 | As a student I want to upload my work | Ali uploads a PDF; it is version 1, not late; the task becomes IN_PROGRESS. An empty file is refused. | TC-I51, TC-I53 | ☐ Pass ☐ Fail |
| UAT-09 | As an advisor I want to request corrections | Emre requests a revision without a comment (refused) and then with a comment (accepted). | TC-I55 | ☐ Pass ☐ Fail |
| UAT-10 | As a student I want to see all versions and feedback | Ali uploads version 2; `GET /tasks/{id}/submissions` shows both versions and Emre's comment. | TC-I55, TC-I63 | ☐ Pass ☐ Fail |
| UAT-11 | As an advisor I want to approve final work | Emre approves version 2; the task becomes DONE; a new upload is refused. | TC-I55, TC-I56 | ☐ Pass ☐ Fail |
| UAT-12 | As an advisor I want to see each group's progress | `GET /groups/{id}/progress` shows counts per status, percent done and the next deadline. | TC-I50 | ☐ Pass ☐ Fail |
| UAT-13 | As a student my group's data must stay private | Can (another group) gets 403 for Team Atlas's group, tasks and files. | TC-I20, TC-I54 | ☐ Pass ☐ Fail |

## Evaluation

Fill in after running the scenarios:

- Scenarios passed: __ / 13
- Problems found during acceptance (log each as a JIRA Bug):
- Decision: ☐ Accepted ☐ Accepted with notes ☐ Not accepted

**Known limitations, accepted for this version:** there is no graphical interface beyond Swagger UI; no email notifications for new meeting requests or feedback; advisors register themselves instead of being created by an administrator. These are outside the scope defined in `01_requirements.md` §1.3.
