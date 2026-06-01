from tests.conftest import auth_headers


def test_parent_sees_only_own_children(client, graph):
    res = client.get("/video/children", headers=auth_headers(graph.jenny))
    assert res.status_code == 200
    names = [c["first_name"] for c in res.json()]
    assert names == ["Mia"]


def test_cameras_for_own_child(client, graph):
    res = client.get(
        f"/video/children/{graph.mia.id}/cameras", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 200
    assert {c["name"] for c in res.json()} == {"Room A", "Playground"}


def test_cameras_for_other_child_forbidden(client, graph):
    res = client.get(
        f"/video/children/{graph.sophia.id}/cameras", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 403


def test_live_access_granted_for_authorized_active_camera(client, graph):
    res = client.post(
        f"/video/live/{graph.room_a.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 200
    body = res.json()
    assert body["stream_token"]
    assert body["child_id"] == graph.mia.id
    assert body["expires_at"]


def test_live_access_denied_for_other_parents_camera(client, graph):
    # Jenny is not authorized for Room B (Sophia's camera).
    res = client.post(
        f"/video/live/{graph.room_b.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 403


def test_live_access_unavailable_for_maintenance_camera(client, graph):
    res = client.post(
        f"/video/live/{graph.playground.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 409


def test_live_access_not_found(client, graph):
    res = client.post("/video/live/9999/access", headers=auth_headers(graph.jenny))
    assert res.status_code == 404


def test_live_access_requires_parent_role(client, graph):
    # An admin is not a parent and has no child links → forbidden.
    res = client.post(
        f"/video/live/{graph.room_a.id}/access", headers=auth_headers(graph.admin)
    )
    assert res.status_code == 403


def test_access_attempts_are_logged(client, graph):
    client.post(f"/video/live/{graph.room_a.id}/access", headers=auth_headers(graph.jenny))
    client.post(f"/video/live/{graph.room_b.id}/access", headers=auth_headers(graph.jenny))
    logs = client.get("/admin/access-logs", headers=auth_headers(graph.admin)).json()
    results = {log["result"] for log in logs}
    assert "granted" in results and "denied" in results
