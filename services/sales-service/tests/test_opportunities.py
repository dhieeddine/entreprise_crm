from unittest.mock import AsyncMock, patch
from tests.conftest import make_headers


def test_opportunity_crud_status_assign_and_stats(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")

    with patch("app.routers.opportunities.publish_sales_event", new_callable=AsyncMock, return_value=True) as mock_pub:
        res1 = client.post(
            "/api/opportunities",
            headers=admin_headers,
            json={
                "title": "Déploiement Cloud Atlas",
                "description": "Migration Kubernetes",
                "customer_id": 10,
                "assigned_to": 2,
                "amount": 25000.0,
                "status": "NOUVEAU",
            },
        )
        assert res1.status_code == 201
        opp1 = res1.json()
        assert mock_pub.await_count == 1

        # Changement de statut -> GAGNE
        st_res = client.patch(
            f"/api/opportunities/{opp1['id']}/status",
            headers=admin_headers,
            json={"status": "GAGNE"},
        )
        assert st_res.status_code == 200
        assert st_res.json()["status"] == "GAGNE"
        assert mock_pub.await_count == 2

        # Attribution à un autre commercial
        as_res = client.patch(
            f"/api/opportunities/{opp1['id']}/assign",
            headers=admin_headers,
            json={"assigned_to": 3},
        )
        assert as_res.status_code == 200
        assert as_res.json()["assigned_to"] == 3
        assert mock_pub.await_count == 3

        # Seconde opportunité perdue
        client.post(
            "/api/opportunities",
            headers=admin_headers,
            json={
                "title": "Audit Sécurité",
                "customer_id": 10,
                "assigned_to": 2,
                "amount": 5000.0,
                "status": "PERDU",
            },
        )

    # Stats
    stats = client.get("/api/opportunities/stats", headers=admin_headers).json()
    assert stats["total_opportunities"] == 2
    assert stats["won_opportunities"] == 1
    assert stats["lost_opportunities"] == 1
    assert stats["won_revenue"] == 25000.0
    assert stats["estimated_revenue"] == 25000.0

    # By customer
    by_cust = client.get("/api/opportunities/by-customer/10", headers=admin_headers).json()
    assert len(by_cust) == 2


def test_commercial_rbac_on_opportunities(client):
    admin_headers = make_headers(user_id=1, role="ADMIN")
    comm2_headers = make_headers(user_id=2, role="COMMERCIAL")
    comm3_headers = make_headers(user_id=3, role="COMMERCIAL")

    with patch("app.routers.opportunities.publish_sales_event", new_callable=AsyncMock, return_value=True):
        opp = client.post(
            "/api/opportunities",
            headers=admin_headers,
            json={
                "title": "Licence CRM Pro",
                "customer_id": 5,
                "assigned_to": 2,
                "amount": 8000.0,
            },
        ).json()

    assert len(client.get("/api/opportunities", headers=comm2_headers).json()) == 1
    assert len(client.get("/api/opportunities", headers=comm3_headers).json()) == 0
    assert client.get(f"/api/opportunities/{opp['id']}", headers=comm3_headers).status_code == 403
    assert (
        client.patch(
            f"/api/opportunities/{opp['id']}/assign",
            headers=comm2_headers,
            json={"assigned_to": 3},
        ).status_code
        == 403
    )
