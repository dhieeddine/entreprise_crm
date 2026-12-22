from tests.conftest import get_auth_headers


def test_admin_can_crud_users(client):
    admin_headers = get_auth_headers(client, "admin@crm-cloud.com", "AdminPass123!")

    # Create
    create_res = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "email": "sara@crm-cloud.com",
            "password": "SaraPass123!",
            "full_name": "Sara Benali",
            "role": "COMMERCIAL",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["email"] == "sara@crm-cloud.com"
    assert "hashed_password" not in created

    # Duplicate email -> 409
    dup_res = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "email": "sara@crm-cloud.com",
            "password": "SaraPass123!",
            "full_name": "Sara Duplicate",
            "role": "COMMERCIAL",
        },
    )
    assert dup_res.status_code == 409

    # Update
    patch_res = client.patch(
        f"/api/users/{created['id']}",
        headers=admin_headers,
        json={"full_name": "Sara Benali-Pro", "is_active": False},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_active"] is False

    # Inactive user cannot login
    login_res = client.post(
        "/api/auth/login",
        json={"email": "sara@crm-cloud.com", "password": "SaraPass123!"},
    )
    assert login_res.status_code == 403

    # Delete
    del_res = client.delete(f"/api/users/{created['id']}", headers=admin_headers)
    assert del_res.status_code == 204


def test_commercial_cannot_manage_users(client):
    comm_headers = get_auth_headers(client, "commercial@crm-cloud.com", "CommPass123!")

    res_list = client.get("/api/users", headers=comm_headers)
    assert res_list.status_code == 403

    res_create = client.post(
        "/api/users",
        headers=comm_headers,
        json={
            "email": "autre@crm-cloud.com",
            "password": "AutrePass123!",
            "full_name": "Autre",
            "role": "COMMERCIAL",
        },
    )
    assert res_create.status_code == 403

    # Mais un commercial peut consulter la liste des commerciaux actifs
    res_comm = client.get("/api/users/commercials", headers=comm_headers)
    assert res_comm.status_code == 200
    assert len(res_comm.json()) >= 1
