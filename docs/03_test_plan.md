# 3. Test Plan

## 3.1 Objective

Show that Advisor Tracker meets every requirement in `01_requirements.md` (verification: "are we building the product right?") and that it meets the users' needs (validation: "are we building the right product?", see the acceptance evaluation in `08_user_acceptance.md`). Following the brief, tests were designed together with each requirement, not as a separate phase at the end: every requirement ID has at least one test case written for it (`05_traceability.md`).

## 3.2 Test levels

| Level | What | Where | Tool |
|---|---|---|---|
| Static testing | Code review against a checklist; linting; security scan. No program execution. | `06_static_testing.md` | Manual review, ruff, bandit |
| Unit | Each business rule (BR-01..BR-14, NFR-04) on its own, no database or HTTP | `tests/test_rules.py` | pytest |
| Integration | Each endpoint through HTTP against a real PostgreSQL database: request → authorization → rules → database → response | `tests/test_auth.py`, `test_groups.py`, `test_meetings.py`, `test_tasks.py` | pytest + FastAPI TestClient |
| System | Full scenarios across features (e.g. group → project → slot → meeting → task → upload → revision → approval) | TC-I35, TC-I50, TC-I55 and the UAT scenarios | pytest, Swagger UI |
| Acceptance | Scenarios from the users' point of view, checked against the acceptance criteria of each user story | `08_user_acceptance.md` | Swagger UI with demo data |
| Regression | The whole suite runs after every fix; each bug got a test that failed before the fix | `07_bug_reports.md` | pytest |

## 3.3 Test design techniques

- **Equivalence partitioning:** valid and invalid inputs per field (e.g. valid email vs. not an email, TC-I04).
- **Boundary value analysis:** group size 1/2/3 (TC-U01, TC-U02, TC-I14); file size 0 / limit / limit+1 (TC-U15, TC-I53); slots that touch vs. overlap (TC-U07); due date exactly now (TC-U11); submission exactly at the due date (TC-U13).
- **State transition testing:** every allowed and forbidden transition of meeting requests, tasks and submissions (TC-U10, TC-U12, TC-I38, TC-I55, TC-I57, TC-I63), based on the state diagrams in `02_design.md`.
- **Decision tables:** review decision × comment present (TC-U17); meeting approval with other pending requests (TC-I35).
- **Negative and security testing:** access to another group's data, wrong role, missing/expired token, header injection through file names (TC-I20..I24, TC-I08, TC-I09, TC-I60).
- **Exploratory testing:** free exploration with Swagger UI found BUG-01..BUG-03 (see `07_bug_reports.md`).

## 3.4 Test environment

- Python 3.12 (Docker image) / 3.13 (development), FastAPI, SQLAlchemy 2, PostgreSQL 16.
- Tests use the separate database `advisor_tracker_test`; every table is emptied after each test so tests are independent and can run in any order.
- Test data: each test creates its own users and records through the API (helpers in `tests/conftest.py`). The demo data for acceptance testing is created by `python -m app.seed`.

## 3.5 Entry and exit criteria

- **Entry:** the code builds, the database starts, static analysis has no open high-severity findings.
- **Exit:** all test cases pass; every requirement is covered (`05_traceability.md`); code coverage ≥ 80% (NFR-07); no open bugs of severity High or Critical; all bug fixes re-tested and the full suite re-run (regression).

## 3.6 Results (latest run)

- **90 automated tests** (82 test cases; some are parameterised): **all pass** (`docs/evidence/pytest_full_run.txt`, `junit.xml`).
- **Coverage: 96%** of statements in `app/` (branch coverage on).
- **Requirements:** 49 of 49 verified.
- **Static analysis:** ruff 17 findings fixed → 0; bandit 0 findings in application code, 3 low/medium findings in demo/tooling code triaged as accepted.
- **Bugs:** 3 found, 3 fixed, 3 re-tested (`07_bug_reports.md`).

## 3.7 How to run

```bash
docker compose up -d --build                 # start database and app
docker compose run --rm app pytest --cov     # run all tests with coverage
docker compose run --rm app ruff check .     # static analysis: lint
docker compose run --rm app bandit -r app -c pyproject.toml   # static analysis: security
```
