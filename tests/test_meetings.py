"""Integration tests: availability slots and meeting requests."""

from datetime import timedelta

from tests.conftest import future, iso


def test_advisor_creates_slot(api):
    """TC-I26 [FR-MTG-01] An advisor creates a future availability slot."""
    a = api.advisor()
    sid = api.slot(a)
    slots = api.get(a, "/slots").json()
    assert [s["id"] for s in slots] == [sid]
    assert slots[0]["is_booked"] is False


def test_overlapping_slot_rejected(api):
    """TC-I27 [FR-MTG-01, BR-05] A slot overlapping one of the advisor's own slots is rejected."""
    a = api.advisor()
    start = future(2)
    body = {"start_at": iso(start), "end_at": iso(start + timedelta(hours=1))}
    assert api.post(a, "/slots", json=body).status_code == 201
    body = {"start_at": iso(start + timedelta(minutes=30)), "end_at": iso(start + timedelta(hours=2))}
    r = api.post(a, "/slots", json=body)
    assert r.status_code == 409
    assert r.json()["error"] == "slot_overlap"


def test_past_slot_rejected(api):
    """TC-I28 [FR-MTG-01, BR-04] A slot in the past is rejected (400)."""
    a = api.advisor()
    start = future(-1)
    r = api.post(a, "/slots", json={"start_at": iso(start), "end_at": iso(start + timedelta(hours=1))})
    assert r.status_code == 400


def test_slot_without_timezone_rejected(api):
    """TC-I29 [FR-MTG-01, NFR-05] A slot time without a timezone is rejected (422)."""
    a = api.advisor()
    r = api.post(a, "/slots", json={"start_at": "2030-01-01T10:00:00", "end_at": "2030-01-01T11:00:00"})
    assert r.status_code == 422


def test_student_sees_only_own_advisors_slots(api):
    """TC-I30 [FR-MTG-02, FR-AUTH-03] A student lists only their own advisor's slots."""
    a1, a2, s = api.advisor(), api.advisor(), api.student()
    api.group_with_project(a1, s)
    mine = api.slot(a1)
    api.slot(a2)
    assert [x["id"] for x in api.get(s, "/slots").json()] == [mine]


def test_student_without_project_cannot_list_slots(api):
    """TC-I31 [FR-MTG-02] A student without a group project gets 400 when listing slots."""
    s = api.student()
    r = api.get(s, "/slots")
    assert r.status_code == 400
    assert r.json()["error"] == "no_group"


def test_student_requests_meeting(api):
    """TC-I32 [FR-MTG-03, FR-MTG-06] A student requests a meeting; it is PENDING and visible to both sides."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    sid = api.slot(a)
    r = api.post(s, "/meetings", json={"slot_id": sid, "note": "Discuss SRS"})
    assert r.status_code == 201
    assert r.json()["status"] == "PENDING"
    assert len(api.get(s, "/meetings").json()) == 1
    assert len(api.get(a, "/meetings").json()) == 1


def test_duplicate_request_rejected(api):
    """TC-I33 [FR-MTG-03, BR-07] The same group cannot request the same slot twice while open."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    sid = api.slot(a)
    api.post(s, "/meetings", json={"slot_id": sid})
    r = api.post(s, "/meetings", json={"slot_id": sid})
    assert r.status_code == 409
    assert r.json()["error"] == "duplicate_request"


def test_cannot_request_other_advisors_slot(api):
    """TC-I34 [FR-MTG-03, FR-AUTH-03] A student cannot request a slot of an advisor who is not theirs."""
    a1, a2, s = api.advisor(), api.advisor(), api.student()
    api.group_with_project(a1, s)
    other = api.slot(a2)
    assert api.post(s, "/meetings", json={"slot_id": other}).status_code == 403


def test_approve_rejects_other_pending_requests(api):
    """TC-I35 [FR-MTG-04, BR-06] Approving one request books the slot and auto-rejects other pending requests."""
    a, s1, s2 = api.advisor(), api.student(), api.student()
    api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    sid = api.slot(a)
    m1 = api.post(s1, "/meetings", json={"slot_id": sid}).json()["id"]
    m2 = api.post(s2, "/meetings", json={"slot_id": sid}).json()["id"]
    r = api.post(a, f"/meetings/{m1}/approve")
    assert r.status_code == 200
    assert r.json()["status"] == "APPROVED"
    statuses = {m["id"]: m["status"] for m in api.get(a, "/meetings").json()}
    assert statuses == {m1: "APPROVED", m2: "REJECTED"}
    assert api.get(a, "/slots").json()[0]["is_booked"] is True


def test_booked_slot_cannot_be_requested(api):
    """TC-I36 [FR-MTG-03, BR-06] After a slot is booked, a new request for it is rejected."""
    a, s1, s2 = api.advisor(), api.student(), api.student()
    api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    sid = api.slot(a)
    m1 = api.post(s1, "/meetings", json={"slot_id": sid}).json()["id"]
    api.post(a, f"/meetings/{m1}/approve")
    r = api.post(s2, "/meetings", json={"slot_id": sid})
    assert r.status_code == 409
    assert r.json()["error"] == "slot_booked"


def test_advisor_rejects_request(api):
    """TC-I37 [FR-MTG-04] An advisor can reject a pending request."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    m = api.post(s, "/meetings", json={"slot_id": api.slot(a)}).json()["id"]
    assert api.post(a, f"/meetings/{m}/reject").json()["status"] == "REJECTED"


def test_decided_request_cannot_be_decided_again(api):
    """TC-I38 [FR-MTG-04, BR-08] An already approved request cannot be rejected or cancelled."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    m = api.post(s, "/meetings", json={"slot_id": api.slot(a)}).json()["id"]
    api.post(a, f"/meetings/{m}/approve")
    assert api.post(a, f"/meetings/{m}/reject").status_code == 409
    assert api.post(s, f"/meetings/{m}/cancel").status_code == 409


def test_other_advisor_cannot_decide(api):
    """TC-I39 [FR-MTG-04, FR-AUTH-04] An advisor cannot approve a request for another advisor's slot."""
    a1, a2, s = api.advisor(), api.advisor(), api.student()
    api.group_with_project(a1, s)
    m = api.post(s, "/meetings", json={"slot_id": api.slot(a1)}).json()["id"]
    assert api.post(a2, f"/meetings/{m}/approve").status_code == 403


def test_student_cancels_pending_request(api):
    """TC-I40 [FR-MTG-05, BR-08] A student cancels their group's pending request; another group cannot."""
    a, s1, s2 = api.advisor(), api.student(), api.student()
    api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    m = api.post(s1, "/meetings", json={"slot_id": api.slot(a)}).json()["id"]
    assert api.post(s2, f"/meetings/{m}/cancel").status_code == 403
    r = api.post(s1, f"/meetings/{m}/cancel")
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELLED"


def test_cancelled_request_allows_new_request(api):
    """TC-I41 [BR-07] After cancelling, the group can request the same slot again."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    sid = api.slot(a)
    m = api.post(s, "/meetings", json={"slot_id": sid}).json()["id"]
    api.post(s, f"/meetings/{m}/cancel")
    assert api.post(s, "/meetings", json={"slot_id": sid}).status_code == 201


def test_booked_slot_cannot_be_deleted(api):
    """TC-I42 [FR-MTG-01] An advisor can delete a free slot but not one with an approved meeting."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    free = api.slot(a, days=3)
    booked = api.slot(a, days=4)
    m = api.post(s, "/meetings", json={"slot_id": booked}).json()["id"]
    api.post(a, f"/meetings/{m}/approve")
    assert api.delete(a, f"/slots/{free}").status_code == 204
    assert api.delete(a, f"/slots/{booked}").status_code == 409


def test_student_cannot_create_slot(api):
    """TC-I43 [FR-AUTH-05] Only advisors can create slots (student gets 403)."""
    s = api.student()
    start = future(2)
    r = api.post(s, "/slots", json={"start_at": iso(start), "end_at": iso(start + timedelta(hours=1))})
    assert r.status_code == 403


def test_slot_with_pending_request_cannot_be_deleted(api):
    """TC-I62 [FR-MTG-01, FR-MTG-06] A slot with a pending request cannot be deleted, so students' requests are not silently lost (regression test for BUG-02)."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    sid = api.slot(a)
    api.post(s, "/meetings", json={"slot_id": sid})
    r = api.delete(a, f"/slots/{sid}")
    assert r.status_code == 409
    assert r.json()["error"] == "slot_has_requests"
    assert len(api.get(s, "/meetings").json()) == 1


def test_slot_with_only_closed_requests_can_be_deleted(api):
    """TC-I64 [FR-MTG-01] A slot whose requests were all rejected or cancelled can be deleted (regression test for BUG-02: no server error)."""
    a, s = api.advisor(), api.student()
    api.group_with_project(a, s)
    sid = api.slot(a)
    m = api.post(s, "/meetings", json={"slot_id": sid}).json()["id"]
    api.post(a, f"/meetings/{m}/reject")
    assert api.delete(a, f"/slots/{sid}").status_code == 204
    assert api.get(s, "/meetings").json() == []
