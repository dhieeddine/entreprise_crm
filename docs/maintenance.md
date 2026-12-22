# Scénarios de maintenance et d'exploitation

## Scénario 1 : Arrêt d'un microservice (`customer-service`)
1. `docker-compose stop customer-service` (ou `kubectl scale deployment customer-service --replicas=0 -n crm`).
2. Tenter d'ouvrir la page **Clients** dans le frontend -> message d'erreur clair (« Service momentanément inaccessible »).
3. Observer la page **Supervision technique** (`/monitoring`) : `customer-service` passe à `DOWN`.
4. Dans Prometheus (`http://localhost:9090`), vérifier `up{job="customer-service"} == 0` et l'alerte `MicroserviceDown`.
5. Redémarrer : `docker-compose start customer-service` et vérifier le retour à `UP`.

## Scénario 2 : Surcharge contrôlée et Scaling
1. Générer un trafic modéré (ex. boucle PowerShell de 50 requêtes `GET /health` ou `/api/customers`) sans saturer la machine.
2. Observer la latence et les requêtes/s dans Grafana.
3. Augmenter les réplicas dans `k3d` : `kubectl scale deployment customer-service --replicas=3 -n crm`.
4. Comparer la répartition de charge et réduire ensuite à `1` réplica.

## Scénario 3 : Panne de `notification-service` (Pub/Sub)
1. Arrêter `notification-service` (`docker-compose stop notification-service`).
2. Créer 2 nouveaux clients dans le CRM.
3. Redémarrer `notification-service` (`docker-compose start notification-service`).
4. Vérifier que les événements conservés dans **Redis Streams** sont livrés et qu'aucun doublon n'est créé grâce à `processed_events`.

## Scénario 4 : Panne de base de données (environnement de test uniquement)
1. `docker-compose stop postgres`
2. Vérifier `/ready` sur les services -> HTTP `503 Service Unavailable` et logs JSON d'erreur PostgreSQL.
3. `docker-compose start postgres` et vérifier le retour automatique à `200 OK` sur `/ready`.

## Scénario 5 : Mise à jour défectueuse et Rollback (Kubernetes)
1. Déployer une image volontairement erronée (`kubectl set image deployment/customer-service customer-service=crm/customer-service:broken -n crm`).
2. Observer `ErrImagePull` / `ImagePullBackOff` sur le nouveau pod tandis que l'ancien pod reste actif (`maxUnavailable: 0`).
3. Exécuter le rollback : `kubectl rollout undo deployment/customer-service -n crm`.
4. Vérifier que le déploiement revient immédiatement à l'état sain.
