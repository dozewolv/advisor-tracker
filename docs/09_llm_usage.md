# 9. Use of LLM Tools

As the brief requires, this note lists which LLM tools were used, for what, and the important corrections made to their output.

## Tools

| Tool | Used for |
|---|---|
| Claude (Anthropic), in the Claude app | Drafting requirements and business rules, application code, automated tests, UML diagrams (Mermaid), JIRA import file and documentation |

## How the output was checked

- **Code:** every line was run, not just generated. The full test suite runs against a real PostgreSQL database; static analysis (ruff, bandit) runs on all code.
- **Requirements and rules:** each business rule was compared with the brief and the instructor's notes (no SQLite, students in their own table, dynamic group size, CRUD, static testing).
- **Tests:** each test was linked to a requirement ID; the traceability matrix is generated from the tests so it cannot drift from the code.
- **Diagrams:** checked against the actual models and endpoints.

## Important corrections

| # | What the LLM produced or assumed | Problem | Correction |
|---|---|---|---|
| 1 | First plan: Java / Spring Boot | The generated Java code could not be compiled and tested in the generation environment, so it would have been delivered untested. | Switched to Python / FastAPI, where every test was actually run on PostgreSQL. |
| 2 | Test data used a one-letter group name (`"T"`) | Failed the app's own validation (minimum 2 characters), so 4 tests failed for the wrong reason. | Fixed the test data. Kept as a reminder that failing tests must be read, not just re-run. |
| 3 | A test expected a quote in an uploaded file name to reach the server unchanged | The HTTP client already encodes it, so the test checked the client, not our code. | Rewrote TC-I60 to put a malicious name directly in the database and check the response header. |
| 4 | Name and title fields used plain `min_length` | Accepted names made only of spaces. | Found in review, logged as BUG-01, fixed with whitespace stripping. |
| 5 | Slot deletion ignored existing meeting requests | Server crash (500) when deleting a slot with requests. | Logged as BUG-02, fixed, two regression tests added. |
| 6 | Submission states had no "replaced" state | Old unreviewed versions stayed SUBMITTED forever. | Logged as BUG-03, new state SUPERSEDED and rule BR-16 added. |
| 7 | Linter configuration flagged `token_type = "bearer"` as a hard-coded password | False positive. | Suppressed on that line only, with the reason written next to it. |
| 8 | Coverage at first included the demo-data script | Lowered the coverage figure with code that is not application logic. | Excluded `app/seed.py` from coverage, with a comment in `pyproject.toml`. |

## Responsibility

The generated material was reviewed, run and corrected before submission, and I can explain each part: the business rules, the authorization checks, the tests and the bug fixes.
