from unittest.mock import AsyncMock, patch
from tests.conftest import make_headers


def test_create_list_search_update_delete_customer(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")

    with patch("app.routers.customers.publish_customer_created", new_callable=AsyncMock, return_value=True) as mock_pub:
        res = client.post(
            "/api/customers",
            headers=admin_headers,
            json={
                "first_name": "Nadia",
                "last_name": "Mansouri",
                "company": "Atlas Tech",
                "email": "nadia@atlastech.com",
                "phone": "+33 6 11 22 33 44",
                "city": "Lyon",
                "country": "France",
                "status": "ACTIF",
                "assigned_to": 2,
            },
        )
        assert res.status_code == 201
        mock_pub.assert_awaited_once()
        customer = res.json()
        assert customer["company"] == "Atlas Tech"
        assert customer["assigned_to"] == 2

    # Recherche et filtre
    search_res = client.get("/api/customers?q=Atlas&status=ACTIF", headers=admin_headers)
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # Update
    upd_res = client.put(
        f"/api/customers/{customer['id']}",
        headers=admin_headers,
        json={"city": "Paris", "status": "PROSPECT"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["city"] == "Paris"

    # Stats
    stats = client.get("/api/customers/stats", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.json()["total_customers"] == 1

    # Delete
    del_res = client.delete(f"/api/customers/{customer['id']}", headers=admin_headers)
    assert del_res.status_code == 204


def test_commercial_only_sees_assigned_customers(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")
    comm2_headers = make_headers(user_id=2, role="COMMERCIAL")
    comm3_headers = make_headers(user_id=3, role="COMMERCIAL")

    with patch("app.routers.customers.publish_customer_created", new_callable=AsyncMock, return_value=True):
        c2 = client.post(
            "/api/customers",
            headers=admin_headers,
            json={
                "first_name": "Ali",
                "last_name": "Bennani",
                "company": "Maghreb Cloud",
                "email": "ali@maghrebcloud.com",
                "assigned_to": 2,
            },
        ).json()

    assert len(client.get("/api/customers", headers=comm2_headers).json()) == 1
    assert len(client.get("/api/customers", headers=comm3_headers).json()) == 0

    with patch(
        "app.routers.customers.invoke_sales_opportunities",
        new_callable=AsyncMock,
        return_value=([], True, None),
    ):
        forbidden = client.get(f"/api/customers/{c2['id']}", headers=comm3_headers)
        assert forbidden.status_code == 403


def test_customer_detail_dapr_sync_success_and_degraded(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")
    with patch("app.routers.customers.publish_customer_created", new_callable=AsyncMock, return_value=True):
        c = client.post(
            "/api/customers",
            headers=admin_headers,
            json={
                "first_name": "Lina",
                "last_name": "Dupont",
                "company": "Nova SAS",
                "email": "lina@novasas.com",
            },
        ).json()

    # Succès Dapr
    with patch(
        "app.routers.customers.invoke_sales_opportunities",
        new_callable=AsyncMock,
        return_value=([{"id": 10, "title": "Licence Cloud", "amount": 12000}], True, None),
    ):
        detail = client.get(f"/api/customers/{c['id']}", headers=admin_headers)
        assert detail.status_code == 200
        data = detail.json()
        assert data["sales_service_available"] is True
        assert len(data["opportunities"]) == 1

    # Panne sales-service -> dégradation gracieuse
    with patch(
        "app.routers.customers.invoke_sales_opportunities",
        new_callable=AsyncMock,
        return_value=([], False, "Impossible de joindre sales-service via Dapr"),
    ):
        degraded = client.get(f"/api/customers/{c['id']}", headers=admin_headers)
        assert degraded.status_code == 200
        data = degraded.json()
        assert data["sales_service_available"] is False
        assert data["opportunities"] == []
        assert "sales-service" in data["sales_service_error"]
