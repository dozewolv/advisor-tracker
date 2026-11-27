# 6. Static Testing

Static testing checks the code without running it: reviews, walkthroughs and analysis tools. Three activities were done.

## 6.1 Code review (manual, against a checklist)

Each file in `app/` was reviewed with this checklist. Findings are listed with what was done.

| # | Checklist item | Result |
|---|---|---|
| 1 | Every endpoint checks authentication | OK. All routers use `get_current_user`, `require_student` or `require_advisor`, except register/login/health. |
| 2 | Every endpoint that reads group data checks the group (FR-AUTH-03/04) | OK after review: `ensure_group_access` / `ensure_student_member` / `ensure_group_advisor` used in every group, task, submission and meeting endpoint. |
| 3 | Business rules are in `rules.py`, not duplicated in routers | OK. Routers only call `rules.*`. |
| 4 | User input is validated (types, lengths, required fields) | **Finding R-1:** names and titles made only of spaces passed validation. Became BUG-01, fixed. |
| 5 | Database deletes cannot leave orphans or crash on foreign keys | **Finding R-2:** deleting a slot with requests is not handled. Confirmed by a test as BUG-02 (server error 500), fixed. |
| 6 | State changes follow the state diagrams | **Finding R-3:** an unreviewed older version could stay SUBMITTED forever after a new upload. Became BUG-03, fixed with the new SUPERSEDED state (BR-16). |
| 7 | Secrets are not stored in plain text | OK. Passwords PBKDF2 with salt; tokens stored as SHA-256 hashes. |
| 8 | Error responses do not leak internals | OK. Domain errors return a code and a short message; login gives the same message for unknown email and wrong password. |
| 9 | Values from users are not placed into HTTP headers unchecked | **Finding R-4:** the file name is put into `Content-Disposition`. Quotes and line breaks are removed before use; covered by TC-I60. |
| 10 | Race conditions on limited resources | Group join and meeting request lock the row (`SELECT ... FOR UPDATE`), so two parallel requests cannot both take the last place or the same slot. |
| 11 | Time handling | All times are timezone-aware; times without a timezone are rejected (TC-I29). |

## 6.2 Linting: ruff

Rules enabled: pycodestyle (E, W), pyflakes (F), import order (I), bugbear (B), pyupgrade (UP), flake8-bandit (S), simplify (SIM), comprehensions (C4).

| Stage | Findings | Evidence |
|---|---|---|
| First run | 17: 11× UP017 (use `datetime.UTC`), 5× UP042 (enums should inherit `StrEnum`), 1× S105 (possible hard-coded password) | `docs/evidence/ruff_before_fix.txt` |
| Action | UP017 and UP042 fixed in the code. S105 was a **false positive**: `token_type = "bearer"` is the OAuth2 token type name, not a password; suppressed on that line with a comment explaining why. | Git history |
| After fixes | 0 findings, code formatted with `ruff format` | `docs/evidence/ruff_after_fix.txt` |

## 6.3 Security scan: bandit

| Stage | Findings | Evidence |
|---|---|---|
| Application code (`app/`) | 0 issues | `docs/evidence/bandit_report.txt` |
| Including demo and tooling code | 3: B105 hard-coded password in `app/seed.py` (Low); B405 and B314 use of `xml.etree` in `tools/gen_traceability.py` (Low, Medium) | `docs/evidence/bandit_before_triage.txt` |
| Triage | B105: the demo password is intentionally public and only used for demo data → accepted. B405/B314: the XML parsed is our own pytest report, never user input → accepted. Each is marked with `# nosec` and a reason. | `docs/evidence/bandit_report.txt` (0 issues, 3 skipped with reason) |

## 6.4 Summary

Static testing found **4 review findings** (3 of them real defects, BUG-01..03, and one hardening item) and **20 tool findings** (17 ruff, 3 bandit). All were fixed or triaged with a written reason. Static testing found the defects earlier and more cheaply than the dynamic tests would have: R-2 would only have shown up as a 500 error in use.
