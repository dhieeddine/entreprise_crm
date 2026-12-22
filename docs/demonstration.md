# Guide de démonstration en classe (pas à pas)

## Préparation avant la séance
```powershell
.\scripts\start.ps1 -Monitoring
.\scripts\health-check.ps1
.\.venv\Scripts\python.exe scripts\seed.py
```

## Déroulé de la démonstration (12 étapes)
1. **Connexion en administrateur** : ouvrir `http://localhost:3000`, se connecter avec `admin@crm-cloud.com` / `Admin1234!`.
2. **Tableau de bord** : montrer les statistiques réelles (10 clients, 15 opportunités, CA estimé).
3. **Création d'un client** : créer un nouveau client dans `/customers/new`.
4. **Publication `CustomerCreated` & Réception** : consulter les logs de `customer-service` et `notification-service`, puis ouvrir `/notifications` pour montrer la notification générée via Dapr + Redis.
5. **Création d'une opportunité** : associer une opportunité à ce client dans `/opportunities`.
6. **Communication synchrone Dapr** : ouvrir la fiche détaillée du client (`/customers/:id`) et montrer les opportunités chargées via `customer-service` → Dapr → `sales-service`.
7. **Arrêt de `sales-service`** : `docker-compose stop sales-service`, recharger la fiche client -> montrer le bandeau de mode dégradé Dapr.
8. **Redémarrage de `sales-service`** : `docker-compose start sales-service`, recharger -> retour à la normale.
9. **Supervision technique & Grafana** : ouvrir `/monitoring`, puis Grafana (`http://localhost:3001`) et montrer les courbes Prometheus en direct.
10. **Traçage distribué (optionnel)** : activer `.\scripts\start.ps1 -Monitoring -Tracing` et ouvrir `http://localhost:16686`.
11. **Kubernetes (`k3d`)** : après `.\scripts\stop.ps1`, démarrer `k3d` et démontrer `kubectl get pods -n crm`, `kubectl scale deployment customer-service --replicas=3 -n crm`, puis `kubectl rollout undo`.
12. **Indicateurs de fiabilité** : présenter le tableau **MTTF / MTBF / MTTR / Disponibilité** calculé à partir des scénarios de panne observés (`docs/monitoring.md`).
