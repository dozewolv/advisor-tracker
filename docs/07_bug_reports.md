# 7. Bug Reports

Each bug is also a **Bug** issue in JIRA (Epic "Testing and Quality"). Process: reproduce → write a test that fails (proof) → fix → the test passes (re-test) → run the whole suite (regression). Raw outputs: `docs/evidence/bugs_before_fix.txt` and `bugs_after_fix.txt`.

---

## BUG-01: Names and titles made only of spaces are accepted

| Field | Value |
|---|---|
| Severity / Priority | Medium / Medium |
| Found by | Static review (finding R-1), confirmed with exploratory testing in Swagger UI |
| Requirement | FR-AUTH-01, FR-GRP-01, NFR-05 |
| Environment | Local Docker, PostgreSQL 16 |

**Steps to reproduce**
1. `POST /auth/register/student` with `{"student_no": "12345", "full_name": "   ", "email": "ws@test.edu", "password": "Password123"}`
2. Log in as any student and `POST /groups` with `{"name": "    "}`

**Expected:** 422, because the name is empty after removing spaces.
**Actual:** 201 Created. A student and a group with blank names are saved.

**Cause:** `min_length` counted spaces as characters.
**Fix:** text fields are stripped of surrounding whitespace before their length is checked (`app/schemas.py`: `Name`, `Title`, `LongText`, `StudentNo` types).
**Re-test:** TC-I61 failed before the fix (`assert 201 == 422`) and passes after. Full suite: 90/90 pass.

---

## BUG-02: Deleting a slot that has meeting requests crashes the server (500)

| Field | Value |
|---|---|
| Severity / Priority | **High** / High |
| Found by | Static review (finding R-2), confirmed by a test |
| Requirement | FR-MTG-01, FR-MTG-06 |

**Steps to reproduce**
1. Advisor creates a slot (`POST /slots`).
2. A student of that advisor's group requests it (`POST /meetings`) → PENDING.
3. Advisor deletes the slot (`DELETE /slots/{id}`).

**Expected:** the deletion is refused with 409 and a clear message, and the student's request is not lost.
**Actual:** **500 Internal Server Error.** Log: `psycopg.errors.NotNullViolation: null value in column "slot_id" of relation "meeting_requests" violates not-null constraint`. The same code path also runs for a slot whose requests were all rejected, so that case would crash too.

**Cause:** the ORM tried to unlink the requests by setting `slot_id = NULL` instead of deleting or refusing.
**Fix:** a slot with a PENDING request cannot be deleted (409 `slot_has_requests`); a slot whose requests are all closed (rejected or cancelled) is deleted together with those requests (`cascade="all, delete-orphan"` in `app/models.py`).
**Re-test:** TC-I62 (pending → 409, request kept) and TC-I64 (closed requests → 204, no crash). Both failed or crashed before and pass after. Full suite passes.

---

## BUG-03: An unreviewed older submission stays "SUBMITTED" forever

| Field | Value |
|---|---|
| Severity / Priority | Medium / Medium |
| Found by | State transition review (finding R-3) |
| Requirement | FR-SUB-01, FR-SUB-03, BR-13 |

**Steps to reproduce**
1. Advisor assigns a task.
2. Student uploads version 1, then uploads version 2 before the advisor reviews version 1.
3. `GET /tasks/{id}/submissions`

**Expected:** version 1 is clearly marked as replaced; only version 2 waits for review.
**Actual:** both versions show `SUBMITTED`. Version 1 can never be reviewed (BR-13 allows only the latest), so it waits for review forever and the history is misleading.

**Fix:** new state `SUPERSEDED` and new rule BR-16: when a new version is uploaded, any older unreviewed version becomes SUPERSEDED. SRS, class diagram and state diagram updated.
**Re-test:** TC-I63 failed before (`(1, 'SUBMITTED') != (1, 'SUPERSEDED')`) and passes after. Full suite passes.

---

## Summary

| Bug | Severity | Status | Regression test |
|---|---|---|---|
| BUG-01 | Medium | Fixed, verified | TC-I61 |
| BUG-02 | High | Fixed, verified | TC-I62, TC-I64 |
| BUG-03 | Medium | Fixed, verified | TC-I63 |
