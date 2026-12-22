"""
Tests d'intégration bout-en-bout (à exécuter lorsque l'environnement Docker Compose est démarré).
Vérifie :
1. Disponibilité (/health et /ready) des 4 microservices + Frontend
2. Authentification JWT
3. Création d'un client -> publication Dapr CustomerCreated -> réception dans notification-service
4. Création d'une opportunité -> consultation fiche client (invocation synchrone Dapr -> sales-service)
"""
import os
import time
import httpx

AUTH_API = os.getenv("VITE_AUTH_API_URL", "http://localhost:8001")
CUSTOMER_API = os.getenv("VITE_CUSTOMER_API_URL", "http://localhost:8002")
SALES_API = os.getenv("VITE_SALES_API_URL", "http://localhost:8003")
NOTIFICATION_API = os.getenv("VITE_NOTIFICATION_API_URL", "http://localhost:8004")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")


def run_integration_checks() -> None:
    with httpx.Client(timeout=10.0) as client:
        # 1. Santé des APIs et bases PostgreSQL
        for name, url in [
            ("auth-service", f"{AUTH_API}/ready"),
            ("customer-service", f"{CUSTOMER_API}/ready"),
            ("sales-service", f"{SALES_API}/ready"),
            ("notification-service", f"{NOTIFICATION_API}/ready"),
            ("frontend", FRONTEND_URL),
        ]:
            resp = client.get(url)
            assert resp.status_code == 200, f"{name} non prêt ({resp.status_code})"
            print(f"[OK] {name} prêt")

        # 2. Connexion administrateur
        login = client.post(
            f"{AUTH_API}/api/auth/login",
            json={"email": "admin@crm-cloud.com", "password": "Admin1234!"},
        )
        assert login.status_code == 200, f"Échec login: {login.text}"
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        print("[OK] Authentification JWT réussie")

        # 3. Création client + événement asynchrone Dapr
        cust_res = client.post(
            f"{CUSTOMER_API}/api/customers",
            headers=headers,
            json={
                "first_name": "Test",
                "last_name": "Integration",
                "company": "IntegraCloud",
                "email": "test@integracloud.com",
                "status": "PROSPECT",
            },
        )
        assert cust_res.status_code == 201
        customer_id = cust_res.json()["id"]
        print(f"[OK] Client #{customer_id} créé")

        # 4. Création opportunité associée
        opp_res = client.post(
            f"{SALES_API}/api/opportunities",
            headers=headers,
            json={
                "title": "Contrat Intégration Dapr",
                "customer_id": customer_id,
                "amount": 10000.0,
            },
        )
        assert opp_res.status_code == 201
        print("[OK] Opportunité créée")

        # 5. Vérification invocation synchrone Dapr (customer -> sales)
        detail = client.get(f"{CUSTOMER_API}/api/customers/{customer_id}", headers=headers)
        assert detail.status_code == 200
        detail_json = detail.json()
        assert detail_json["sales_service_available"] is True
        assert len(detail_json["opportunities"]) >= 1
        print("[OK] Invocation synchrone Dapr customer-service -> sales-service vérifiée")

        # 6. Vérification consommation asynchrone Dapr Pub/Sub (avec courte attente)
        time.sleep(1.5)
        notifs = client.get(f"{NOTIFICATION_API}/api/notifications", headers=headers)
        assert notifs.status_code == 200
        assert any(n["resource_id"] == customer_id for n in notifs.json())
        print("[OK] Notification asynchrone Dapr Pub/Sub reçue")


if __name__ == "__main__":
    run_integration_checks()
    print("\nTous les contrôles d'intégration ont réussi !")
