from tests.conftest import auth_headers


def test_admin_required(client, graph):
    # A parent cannot use admin endpoints.
    assert client.get("/admin/parents", headers=auth_headers(graph.jenny)).status_code == 403


def test_create_parent_child_and_link_grants_access(client, graph):
    admin = auth_headers(graph.admin)

    parent = client.post(
        "/admin/parents",
        json={"name": "Pat Roe", "username": "pat", "password": "password"},
        headers=admin,
    ).json()
    child = client.post(
        "/admin/children", json={"first_name": "Sam", "last_name": "Roe"}, headers=admin
    ).json()
    camera = client.post(
        "/admin/cameras", json={"name": "Room C", "status": "active"}, headers=admin
    ).json()

    # Before linking: Pat cannot see the camera.
    token = client.post(
        "/auth/login", json={"username": "pat", "password": "password"}
    ).json()["access_token"]
    pat_headers = {"Authorization": f"Bearer {token}"}
    denied = client.post(f"/video/live/{camera['id']}/access", headers=pat_headers)
    assert denied.status_code == 403

    # Link parent->child and camera->child.
    assert client.post(
        f"/admin/parents/{parent['id']}/children/{child['id']}", headers=admin
    ).status_code == 204
    assert client.post(
        f"/admin/cameras/{camera['id']}/children/{child['id']}", headers=admin
    ).status_code == 204

    # Now access is granted.
    granted = client.post(f"/video/live/{camera['id']}/access", headers=pat_headers)
    assert granted.status_code == 200
    assert granted.json()["child_id"] == child["id"]


def test_unlink_revokes_access(client, graph):
    admin = auth_headers(graph.admin)
    # Jenny currently has access to Room A; unlink the camera->child mapping.
    assert client.delete(
        f"/admin/cameras/{graph.room_a.id}/children/{graph.mia.id}", headers=admin
    ).status_code == 204
    res = client.post(
        f"/video/live/{graph.room_a.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 403


def test_camera_status_update_blocks_live(client, graph):
    admin = auth_headers(graph.admin)
    client.patch(
        f"/admin/cameras/{graph.room_a.id}", json={"status": "maintenance"}, headers=admin
    )
    res = client.post(
        f"/video/live/{graph.room_a.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 409


def test_invalid_camera_status_rejected(client, graph):
    res = client.post(
        "/admin/cameras",
        json={"name": "Bad", "status": "exploded"},
        headers=auth_headers(graph.admin),
    )
    assert res.status_code == 422
