def test_parent_login(client, graph):
    res = client.post("/auth/login", json={"username": "jenny", "password": "password"})
    assert res.status_code == 200
    assert res.json()["access_token"]


def test_admin_login(client, graph):
    res = client.post("/auth/login", json={"username": "morgan", "password": "password"})
    assert res.status_code == 200


def test_login_wrong_password(client, graph):
    res = client.post("/auth/login", json={"username": "jenny", "password": "nope"})
    assert res.status_code == 401


def test_me(client, graph):
    from tests.conftest import auth_headers

    res = client.get("/auth/me", headers=auth_headers(graph.jenny))
    assert res.status_code == 200
    assert res.json()["role"] == "parent"
    assert "password_hash" not in res.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
