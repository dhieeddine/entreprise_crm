from tests.conftest import make_headers


def test_dapr_subscribe_endpoints(client):
    res = client.get("/dapr/subscribe")
    assert res.status_code == 200
    topics = {item["topic"] for item in res.json()}
    assert topics == {
        "customer-created",
        "opportunity-created",
        "opportunity-status-changed",
        "opportunity-assigned",
    }


def test_consume_events_idempotency_and_read_flow(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")
    comm2_headers = make_headers(user_id=2, role="COMMERCIAL")
    comm3_headers = make_headers(user_id=3, role="COMMERCIAL")

    cloudevent = {
        "id": "dapr-msg-1",
        "data": {
            "event_id": "evt-001",
            "event_type": "CustomerCreated",
            "timestamp": "2026-12-22T10:00:00Z",
            "correlation_id": "corr-123",
            "data": {
                "id": 42,
                "first_name": "Yassine",
                "last_name": "Khelifi",
                "company": "MedCloud",
                "assigned_to": 2,
            },
        },
    }

    # Premier envoi -> SUCCESS
    r1 = client.post("/events/customer-created", json=cloudevent)
    assert r1.status_code == 200
    assert r1.json()["status"] == "SUCCESS"

    # Deuxième envoi identique -> idempotence (pas de doublon)
    r2 = client.post("/events/customer-created", json=cloudevent)
    assert r2.status_code == 200
    assert r2.json()["status"] == "SUCCESS"

    # Vérification côté API
    notifs_admin = client.get("/api/notifications", headers=admin_headers).json()
    assert len(notifs_admin) == 1
    assert notifs_admin[0]["event_id"] == "evt-001"
    assert notifs_admin[0]["is_read"] is False

    # Commercial 2 voit sa notification, Commercial 3 non
    assert len(client.get("/api/notifications", headers=comm2_headers).json()) == 1
    assert len(client.get("/api/notifications", headers=comm3_headers).json()) == 0

    # Marquer comme lu
    notif_id = notifs_admin[0]["id"]
    assert client.get("/api/notifications/unread-count", headers=comm2_headers).json()["unread_count"] == 1
    patch_res = client.patch(f"/api/notifications/{notif_id}/read", headers=comm2_headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["is_read"] is True
    assert client.get("/api/notifications/unread-count", headers=comm2_headers).json()["unread_count"] == 0


def test_invalid_event_returns_drop(client):
    res = client.post("/events/opportunity-created", json={"bad": "payload"})
    assert res.status_code == 200
    assert res.json()["status"] == "DROP"
