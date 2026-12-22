from tests.conftest import get_auth_headers


def test_health_and_metrics(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "http_requests_total" in metrics.text or "http_request" in metrics.text


def test_login_success_and_me(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "admin@crm-cloud.com", "password": "AdminPass123!"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "admin@crm-cloud.com"
    assert "hashed_password" not in body["user"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["role"] == "ADMIN"


def test_login_wrong_password(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "admin@crm-cloud.com", "password": "WrongPassword"},
    )
    assert res.status_code == 401


def test_me_requires_token(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401

    bad = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
    assert bad.status_code == 401


def test_logout(client):
    headers = get_auth_headers(client, "commercial@crm-cloud.com", "CommPass123!")
    res = client.post("/api/auth/logout", headers=headers)
    assert res.status_code == 200
