# Advisor Tracker

**Öğrenci–Danışman Görüşme ve Proje Takip Sistemi**: a system that keeps student project groups, advisor meetings, tasks, submissions and feedback in one place.
SE 342 Software Validation and Testing, Maltepe University, Fall 2026. Individual project by Mert Meriç Birgül.

| | |
|---|---|
| Stack | Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16, Docker |
| Tests | 90 automated tests (unit + integration on PostgreSQL), 96% coverage |
| Requirements | 49 requirements, all traced to tests: [docs/05_traceability.md](docs/05_traceability.md) |
| Static testing | Code review, ruff, bandit: [docs/06_static_testing.md](docs/06_static_testing.md) |

## Run it

Needs only Docker Desktop.

```bash
docker compose up -d --build                    # start PostgreSQL and the app
docker compose run --rm app python -m app.seed  # optional: demo data (password Demo12345)
```

Open **http://localhost:8000/docs** for the interactive API (Swagger UI). Log in with `POST /auth/login`, copy `access_token`, click **Authorize** and paste it.

## Test it

```bash
docker compose run --rm app pytest --cov                        # all tests + coverage
docker compose run --rm app ruff check .                        # lint
docker compose run --rm app bandit -r app -c pyproject.toml     # security scan
```

## Documentation

| # | Document | Content |
|---|---|---|
| 1 | [Requirements (SRS)](docs/01_requirements.md) | Problem, scope, business rules BR-01..16, FR and NFR |
| 2 | [Design](docs/02_design.md) | Architecture, use case, class, ER, sequence, state and activity diagrams, API |
| 3 | [Test plan](docs/03_test_plan.md) | Levels, techniques, environment, entry/exit criteria, results |
| 4 | [Test cases](docs/04_test_cases.md) | All 82 test cases with requirement links and results |
| 5 | [Traceability matrix](docs/05_traceability.md) | Requirement → test cases |
| 6 | [Static testing](docs/06_static_testing.md) | Review checklist, ruff and bandit findings |
| 7 | [Bug reports](docs/07_bug_reports.md) | BUG-01..03 with steps, expected/actual, fix, re-test |
| 8 | [User acceptance](docs/08_user_acceptance.md) | UAT-01..13 scenarios |
| 9 | [LLM usage](docs/09_llm_usage.md) | Tools used and corrections made |

Evidence (raw tool outputs) is in [docs/evidence](docs/evidence). The JIRA backlog import file is in [docs/jira](docs/jira).

## Project structure

```
app/
  main.py          FastAPI app
  models.py        database tables
  schemas.py       request/response validation
  rules.py         business rules (pure functions, unit tested)
  deps.py          authentication and authorization
  routers/         auth, groups, meetings, tasks
  seed.py          demo data
tests/             unit and integration tests
tools/             traceability and JIRA CSV generators
docs/              requirements, design, test documents, evidence
```
