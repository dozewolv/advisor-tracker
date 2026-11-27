"""Integration tests: groups, projects and authorization between groups."""


def test_student_creates_group_and_becomes_member(api):
    """TC-I12 [FR-GRP-01] A student creates a group and is automatically its first member."""
    s = api.student()
    r = api.post(s, "/groups", json={"name": "Team Wolf"})
    assert r.status_code == 201
    assert [m["id"] for m in r.json()["students"]] == [s["id"]]


def test_second_student_joins_group(api):
    """TC-I13 [FR-GRP-02, BR-01] A second student can join a group of one."""
    s1, s2 = api.student(), api.student()
    gid = api.post(s1, "/groups", json={"name": "Team"}).json()["id"]
    r = api.post(s2, f"/groups/{gid}/join")
    assert r.status_code == 200
    assert len(r.json()["students"]) == 2


def test_third_student_cannot_join(api):
    """TC-I14 [FR-GRP-02, BR-01] A third student cannot join a full group (409)."""
    s1, s2, s3 = api.student(), api.student(), api.student()
    gid = api.post(s1, "/groups", json={"name": "Team"}).json()["id"]
    api.post(s2, f"/groups/{gid}/join")
    r = api.post(s3, f"/groups/{gid}/join")
    assert r.status_code == 409
    assert r.json()["error"] == "group_full"


def test_student_cannot_be_in_two_groups(api):
    """TC-I15 [BR-02] A student already in a group cannot create or join another."""
    s1, s2 = api.student(), api.student()
    g1 = api.post(s1, "/groups", json={"name": "Alpha"}).json()["id"]
    api.post(s2, "/groups", json={"name": "Beta"})
    assert api.post(s1, "/groups", json={"name": "Gamma"}).status_code == 409
    assert api.post(s2, f"/groups/{g1}/join").status_code == 409


def test_join_missing_group_returns_404(api):
    """TC-I16 [FR-GRP-02] Joining a group that does not exist returns 404."""
    s = api.student()
    assert api.post(s, "/groups/9999/join").status_code == 404


def test_create_project_with_advisor(api):
    """TC-I17 [FR-GRP-03, BR-03] A member creates the group's project and picks an advisor; a second project is rejected."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    group = api.get(s, f"/groups/{gid}").json()
    assert group["project"]["advisor_id"] == a["id"]
    r = api.post(s, f"/groups/{gid}/project", json={"title": "Second", "advisor_id": a["id"]})
    assert r.status_code == 409


def test_create_project_unknown_advisor(api):
    """TC-I18 [FR-GRP-03] Picking an advisor who does not exist returns 404."""
    s = api.student()
    gid = api.post(s, "/groups", json={"name": "Team"}).json()["id"]
    r = api.post(s, f"/groups/{gid}/project", json={"title": "Proj", "advisor_id": 999})
    assert r.status_code == 404


def test_update_project(api):
    """TC-I19 [FR-GRP-04] A member can edit the project title and description."""
    a, s = api.advisor(), api.student()
    gid = api.group_with_project(a, s)
    r = api.patch(s, f"/groups/{gid}/project", json={"title": "New Title"})
    assert r.status_code == 200
    assert r.json()["title"] == "New Title"


def test_student_cannot_see_other_group(api):
    """TC-I20 [FR-AUTH-03] A student gets 403 for another group's details, tasks and progress."""
    a = api.advisor()
    s1, s2 = api.student(), api.student()
    g1 = api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    for url in (f"/groups/{g1}", f"/groups/{g1}/tasks", f"/groups/{g1}/progress"):
        assert api.get(s2, url).status_code == 403, url


def test_student_cannot_edit_other_groups_project(api):
    """TC-I21 [FR-AUTH-03] A student cannot change another group's project."""
    a = api.advisor()
    s1, s2 = api.student(), api.student()
    g1 = api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    assert api.patch(s2, f"/groups/{g1}/project", json={"title": "Hacked"}).status_code == 403


def test_advisor_sees_only_assigned_groups(api):
    """TC-I22 [FR-AUTH-04, FR-GRP-05] An advisor's group list contains only groups assigned to them."""
    a1, a2 = api.advisor(), api.advisor()
    s1, s2 = api.student(), api.student()
    g1 = api.group_with_project(a1, s1)
    g2 = api.group_with_project(a2, s2)
    assert [g["id"] for g in api.get(a1, "/groups").json()] == [g1]
    assert api.get(a1, f"/groups/{g2}").status_code == 403


def test_student_group_list_shows_only_own_group(api):
    """TC-I23 [FR-AUTH-03, FR-GRP-05] A student's group list shows only their own group (or nothing)."""
    a = api.advisor()
    s1, s2, s3 = api.student(), api.student(), api.student()
    g1 = api.group_with_project(a, s1)
    api.group_with_project(a, s2)
    assert [g["id"] for g in api.get(s1, "/groups").json()] == [g1]
    assert api.get(s3, "/groups").json() == []


def test_advisor_cannot_create_group(api):
    """TC-I24 [FR-AUTH-05] Only students can create groups (advisor gets 403)."""
    a = api.advisor()
    assert api.post(a, "/groups", json={"name": "Team"}).status_code == 403


def test_advisor_list_available_to_students(api):
    """TC-I25 [FR-GRP-03] Students can list advisors to pick one for their project."""
    api.advisor("Dr. B")
    s = api.student()
    names = [a["full_name"] for a in api.get(s, "/auth/advisors").json()]
    assert names == ["Dr. B"]


def test_whitespace_only_names_rejected(api, client):
    """TC-I61 [FR-AUTH-01, FR-GRP-01, NFR-05] Names made only of spaces are rejected (regression test for BUG-01)."""
    body = {"student_no": "12345", "full_name": "   ", "email": "ws@test.edu", "password": "Password123"}
    assert client.post("/auth/register/student", json=body).status_code == 422
    s = api.student()
    assert api.post(s, "/groups", json={"name": "    "}).status_code == 422
