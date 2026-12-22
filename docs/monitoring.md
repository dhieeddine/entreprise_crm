# Supervision, Observabilité et Indicateurs MTTF / MTBF / MTTR

## 1. Monitoring vs Supervision vs Observabilité
- **Monitoring** : collecte continue de métriques techniques et métier (CPU, mémoire, requêtes HTTP, latence, erreurs) et déclenchement d'alertes sur seuils.
- **Supervision** : vision opérationnelle globale de l'état de santé du système (disponibilité des microservices, bases, files de messages) permettant d'agir rapidement (redémarrage, scaling, rollback).
- **Observabilité** : capacité à comprendre *pourquoi* un système dysfonctionne à partir de ses signaux externes (**3 piliers** : Métriques Prometheus + Logs JSON structurés avec `correlation_id` + Traces distribuées Jaeger).

## 2. Prometheus, Alertes et Grafana
- Chaque microservice expose `/metrics` via `prometheus-fastapi-instrumentator`.
- Configuration Prometheus : [`infrastructure/monitoring/prometheus/prometheus.yml`](../infrastructure/monitoring/prometheus/prometheus.yml).
- Règles d'alerte : [`infrastructure/monitoring/prometheus/alerts.yml`](../infrastructure/monitoring/prometheus/alerts.yml) (`MicroserviceDown`, `HighHttpErrorRate`, `HighHttpLatencyP95`, `DaprEventsFailed`, `HighProcessMemory`).
- Dashboard Grafana provisionné : [`crm-overview.json`](../infrastructure/monitoring/grafana/dashboards/crm-overview.json).

## 3. Indicateurs de fiabilité : MTTF, MTBF, MTTR et Disponibilité

### Formules retenues (systèmes réparables)
```text
MTTR = Temps total de réparation / Nombre de réparations
MTBF = Temps total de fonctionnement / Nombre de pannes
(Note : certains cours utilisent MTBF = MTTF + MTTR ; ici nous utilisons la convention temps de fonctionnement moyen entre deux pannes, ou MTTF = MTBF - MTTR)
Disponibilité = Temps de fonctionnement / (Temps de fonctionnement + Temps d'arrêt)
```

### Tableau de suivi (Exemples pédagogiques à compléter lors des scénarios exécutés)
> *Les lignes ci-dessous servent de modèle pédagogique prêt à être rempli avec les horodatages exacts relevés lors de vos tests de panne en classe.*

| Date | Service | Détection | Début réparation | Retour à la normale | Durée arrêt (MTTR) | Fonctionnement avant panne | Type |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Exemple pédagogique | `customer-service` | 10:05:00 | 10:05:30 | 10:06:30 | 90 s (1,5 min) | 3 600 s (60 min) | Panne simulée |
| Exemple pédagogique | `sales-service` | 11:10:00 | 11:10:20 | 11:11:10 | 70 s (1,17 min) | 3 870 s (64,5 min) | Panne simulée |

Sur cet exemple pédagogique :
- **MTTR moyen** = `(90 + 70) / 2 = 80 secondes`
- **MTBF (temps moyen de fonctionnement)** = `(3600 + 3870) / 2 = 3 735 secondes`
- **Disponibilité** = `7470 / (7470 + 160) = 97,90 %`
