"""
Script d'insertion des données de démonstration (environnement de développement uniquement).
Insère :
- 1 administrateur + 2 commerciaux dans auth_db (si absents)
- 10 clients via customer-service API
- 15 opportunités via sales-service API (générant de vraies notifications via Dapr Pub/Sub)
"""
import json
import os
import subprocess
import sys
from dotenv import load_dotenv
import httpx
import psycopg2
from pwdlib import PasswordHash

load_dotenv()

POSTGRES_USER = os.getenv("POSTGRES_USER", "crm_admin")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "changeme_dev_password")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
AUTH_DB_URL = os.getenv(
    "AUTH_DB_URL_HOST",
    f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@localhost:{POSTGRES_PORT}/auth_db",
)
AUTH_API = os.getenv("VITE_AUTH_API_URL", "http://localhost:8001")
CUSTOMER_API = os.getenv("VITE_CUSTOMER_API_URL", "http://localhost:8002")
SALES_API = os.getenv("VITE_SALES_API_URL", "http://localhost:8003")

password_hash = PasswordHash.recommended()

DEMO_USERS = [
    ("admin@crm-cloud.com", "Admin1234!", "Amine Administrateur", "ADMIN"),
    ("karim@crm-cloud.com", "Comm1234!", "Karim Benali", "COMMERCIAL"),
    ("sara@crm-cloud.com", "Comm1234!", "Sara Mansouri", "COMMERCIAL"),
]

DEMO_CUSTOMERS = [
    ("Nadia", "Ziani", "Atlas Cloud SAS", "nadia@atlascloud.fr", "+33 6 12 34 56 01", "12 Rue de la Paix", "Paris", "France", "ACTIF", 1),
    ("Lucas", "Moreau", "HexaTech", "lucas@hexatech.fr", "+33 6 12 34 56 02", "45 Avenue Jean Jaurès", "Lyon", "France", "ACTIF", 1),
    ("Inès", "Berrada", "Maghreb Digital", "ines@maghrebdigital.ma", "+212 6 11 22 33 03", "88 Bd d'Anfa", "Casablanca", "Maroc", "PROSPECT", 2),
    ("Thomas", "Lefèvre", "Nova Logistics", "thomas@novalogistics.fr", "+33 6 12 34 56 04", "3 Rue Nationale", "Lille", "France", "ACTIF", 1),
    ("Salma", "Idrissi", "DataPulse", "salma@datapulse.io", "+33 6 12 34 56 05", "19 Rue Alsace", "Toulouse", "France", "PROSPECT", 2),
    ("Marc", "Dubois", "Alpinia Retail", "marc@alpinia.fr", "+33 6 12 34 56 06", "7 Place Grenette", "Grenoble", "France", "ACTIF", 1),
    ("Yasmine", "Tazi", "KubeWorks", "yasmine@kubeworks.eu", "+33 6 12 34 56 07", "102 Rue Garibaldi", "Marseille", "France", "ACTIF", 2),
    ("Olivier", "Petit", "FinOps Conseil", "olivier@finops.fr", "+33 6 12 34 56 08", "22 Cours Vitton", "Lyon", "France", "INACTIF", 1),
    ("Chloé", "Bernard", "BioSante Lab", "chloe@biosante.fr", "+33 6 12 34 56 09", "5 Rue Pasteur", "Nantes", "France", "PROSPECT", 2),
    ("Mehdi", "Alami", "SecureNet", "mehdi@securenet.fr", "+33 6 12 34 56 10", "64 Rue de Rennes", "Paris", "France", "ACTIF", 2),
]

DEMO_OPPORTUNITIES = [
    ("Migration Kubernetes k3s", "Cluster haute disponibilité", 0, 1, 35000, "EN_NEGOCIATION"),
    ("Licence CRM Enterprise", "100 utilisateurs annuels", 1, 1, 24000, "GAGNE"),
    ("Audit Sécurité Cloud", "Pentest et conformité", 2, 2, 12500, "EN_COURS"),
    ("Intégration Dapr Pub/Sub", "Architecture événementielle", 3, 1, 18000, "NOUVEAU"),
    ("Plateforme Data Analytics", "Pipeline temps réel", 4, 2, 42000, "EN_NEGOCIATION"),
    ("Support 24/7 Infrastructure", "Contrat annuel SLA 99.9%", 5, 1, 15000, "GAGNE"),
    ("Supervision Prometheus/Grafana", "Dashboards et alerting", 6, 2, 9500, "GAGNE"),
    ("Refonte Portail Client", "Application React TypeScript", 7, 1, 28000, "PERDU"),
    ("Automatisation CI/CD GitLab", "Pipelines Docker & K8s", 8, 2, 14000, "NOUVEAU"),
    ("Stockage Objet S3 Privé", "Sauvegarde multi-sites", 9, 2, 19500, "EN_COURS"),
    ("Extension Licences Q2", "50 postes supplémentaires", 0, 1, 11000, "NOUVEAU"),
    ("Formation DevOps Équipe", "Session 5 jours sur site", 1, 1, 7500, "GAGNE"),
    ("Déploiement Redis Cluster", "Cache distribué haute perf", 3, 1, 16000, "EN_COURS"),
    ("Conformité RGPD & Logs", "Chiffrement et audit", 6, 2, 13000, "EN_NEGOCIATION"),
    ("Maintenance Préventive", "Contrat trimestriel", 9, 2, 6500, "PERDU"),
]


def ensure_users_via_docker() -> dict[str, int]:
    """Fallback fiable si un PostgreSQL local Windows occupe déjà le port 5432."""
    users_payload = [
        (email, password_hash.hash(raw_pwd), full_name, role)
        for email, raw_pwd, full_name, role in DEMO_USERS
    ]
    py_script = (
        "import json, os, psycopg2; "
        "users = json.loads(os.environ['SEED_USERS']); "
        "conn = psycopg2.connect(os.environ['DATABASE_URL']); "
        "ids = {}; "
        "cur = conn.cursor(); "
        "[cur.execute('SELECT id FROM users WHERE email = %s', (e,)) or "
        "(ids.__setitem__(e, cur.fetchone()[0]) if cur.rowcount else "
        "(cur.execute('INSERT INTO users (email, hashed_password, full_name, role, is_active, created_at, updated_at) "
        "VALUES (%s, %s, %s, %s, true, NOW(), NOW()) RETURNING id', (e, h, n, r)), "
        "ids.__setitem__(e, cur.fetchone()[0]))) "
        "for e, h, n, r in users]; "
        "conn.commit(); conn.close(); print(json.dumps(ids))"
    )
    res = subprocess.run(
        [
            "docker",
            "exec",
            "-e",
            f"SEED_USERS={json.dumps(users_payload)}",
            "crm-auth-service",
            "python",
            "-c",
            py_script,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(res.stdout.strip())


def ensure_users_in_db() -> dict[str, int]:
    """Insère les 3 utilisateurs de démo s'ils n'existent pas encore."""
    try:
        conn = psycopg2.connect(AUTH_DB_URL)
        user_ids: dict[str, int] = {}
        try:
            with conn.cursor() as cur:
                for email, raw_pwd, full_name, role in DEMO_USERS:
                    cur.execute("SELECT id FROM users WHERE email = %s", (email,))
                    row = cur.fetchone()
                    if row:
                        user_ids[email] = row[0]
                    else:
                        hashed = password_hash.hash(raw_pwd)
                        cur.execute(
                            """
                            INSERT INTO users (email, hashed_password, full_name, role, is_active, created_at, updated_at)
                            VALUES (%s, %s, %s, %s, true, NOW(), NOW())
                            RETURNING id
                            """,
                            (email, hashed, full_name, role),
                        )
                        user_ids[email] = cur.fetchone()[0]
            conn.commit()
        finally:
            conn.close()
        return user_ids
    except Exception:
        print("[Seed] Connexion directe PostgreSQL indisponible, bascule via conteneur crm-auth-service...")
        return ensure_users_via_docker()


def main() -> int:
    print("[Seed] Initialisation des utilisateurs dans auth_db...")
    user_ids = ensure_users_in_db()
    comm1_id = user_ids["karim@crm-cloud.com"]
    comm2_id = user_ids["sara@crm-cloud.com"]
    comm_map = {1: comm1_id, 2: comm2_id}

    with httpx.Client(timeout=10.0) as client:
        login_res = client.post(
            f"{AUTH_API}/api/auth/login",
            json={"email": "admin@crm-cloud.com", "password": "Admin1234!"},
        )
        if login_res.status_code != 200:
            print(f"[Seed] Échec connexion admin: {login_res.text}")
            return 1
        headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        existing_customers = client.get(f"{CUSTOMER_API}/api/customers", headers=headers).json()
        if len(existing_customers) >= 10:
            print("[Seed] Base déjà peuplée (>= 10 clients). Aucun doublon ajouté.")
            return 0

        print("[Seed] Création des 10 clients de démonstration...")
        created_customer_ids: list[int] = []
        for fn, ln, comp, email, phone, addr, city, country, st, comm_idx in DEMO_CUSTOMERS:
            res = client.post(
                f"{CUSTOMER_API}/api/customers",
                headers=headers,
                json={
                    "first_name": fn,
                    "last_name": ln,
                    "company": comp,
                    "email": email,
                    "phone": phone,
                    "address": addr,
                    "city": city,
                    "country": country,
                    "status": st,
                    "assigned_to": comm_map[comm_idx],
                },
            )
            res.raise_for_status()
            created_customer_ids.append(res.json()["id"])

        print("[Seed] Création des 15 opportunités de démonstration...")
        for title, desc, cust_idx, comm_idx, amount, st in DEMO_OPPORTUNITIES:
            res = client.post(
                f"{SALES_API}/api/opportunities",
                headers=headers,
                json={
                    "title": title,
                    "description": desc,
                    "customer_id": created_customer_ids[cust_idx],
                    "assigned_to": comm_map[comm_idx],
                    "amount": amount,
                    "status": st,
                },
            )
            res.raise_for_status()

    print("[Seed] Données de démonstration insérées avec succès !")
    return 0


if __name__ == "__main__":
    sys.exit(main())
