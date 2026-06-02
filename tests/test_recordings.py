from tests.conftest import auth_headers


def test_parent_lists_own_recordings(client, graph):
    res = client.get("/video/recordings", headers=auth_headers(graph.jenny))
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 1
    assert body[0]["child_id"] == graph.mia.id


def test_other_parent_has_no_recordings(client, graph):
    res = client.get("/video/recordings", headers=auth_headers(graph.david))
    assert res.status_code == 200
    assert res.json() == []


def test_recording_access_returns_signed_url(client, graph):
    res = client.post(
        f"/video/recordings/{graph.rec.id}/access", headers=auth_headers(graph.jenny)
    )
    assert res.status_code == 200
    body = res.json()
    assert "sig=" in body["url"] and "exp=" in body["url"]
    assert body["expires_at"]


def test_recording_access_denied_for_other_parent(client, graph):
    res = client.post(
        f"/video/recordings/{graph.rec.id}/access", headers=auth_headers(graph.david)
    )
    assert res.status_code == 403
