# Communication interservices avec Dapr

## 1. Qu'est-ce que Dapr ?
**Dapr** (*Distributed Application Runtime*) fournit des briques Cloud Native via un **sidecar** (`daprd`) exécuté aux côtés de chaque microservice : découverte de services, invocation synchrone, messagerie Pub/Sub, résilience et observabilité sans coupler le code métier au broker ou au réseau.

## 2. App IDs et ports
- `auth-service` : port applicatif `8001`
- `customer-service` : port applicatif `8002`, sidecar Dapr HTTP `3500`
- `sales-service` : port applicatif `8003`, sidecar Dapr HTTP `3500`
- `notification-service` : port applicatif `8004`, sidecar Dapr HTTP `3500`

## 3. Scénario A : Communication synchrone (Service Invocation)
- **Implémentation** : [`services/customer-service/app/dapr_client.py`](../services/customer-service/app/dapr_client.py)
- Lors de `GET /api/customers/{id}`, `customer-service` interroge `http://localhost:3500/v1.0/invoke/sales-service/method/api/opportunities/by-customer/{id}` avec un timeout de `3.0s`.
- **Test de panne** :
  1. Arrêter `sales-service` (`docker-compose stop sales-service` ou `kubectl scale deployment sales-service --replicas=0 -n crm`).
  2. Consulter une fiche client dans l'interface ou via `GET /api/customers/1`.
  3. **Comportement observé** : `customer-service` journalise l'erreur en JSON avec le `correlation_id`, incrémente `crm_dapr_sync_invocations_total{status="unreachable"}` et renvoie la fiche client avec `sales_service_available: false` et un bandeau d'avertissement clair dans le frontend.

## 4. Scénario B : Communication asynchrone (Pub/Sub Redis)
- **Composant** : [`infrastructure/dapr/pubsub-redis.yaml`](../infrastructure/dapr/pubsub-redis.yaml) (`pubsub.redis`).
- **Topics** : `customer-created`, `opportunity-created`, `opportunity-status-changed`, `opportunity-assigned`.
- **Idempotence** : `notification-service` enregistre chaque `event_id` dans `processed_events`. Si Redis redlivre un message déjà traité, aucune notification en double n'est créée.
- **Événements invalides** : un payload mal formé retourne `{"status": "DROP"}` pour éviter les boucles infinies de retry.
- **Comportement réel du broker Redis lors d'une coupure de `notification-service`** :
  - Dapr `pubsub.redis` s'appuie sur **Redis Streams** avec des *Consumer Groups*.
  - Tant que Redis reste actif (avec `appendonly yes`), les messages publiés pendant l'arrêt de `notification-service` sont **conservés dans le Stream Redis** et livrés au redémarrage de `notification-service` (dans la limite de `maxLenApprox: 1000`).
  - En revanche, si Redis lui-même était redémarré sans persistance AOF/RDB, les messages non consommés seraient perdus.
