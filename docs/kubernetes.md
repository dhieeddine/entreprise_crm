# Déploiement Kubernetes (`k3d`) et Administration

## 1. Création du cluster léger mono-nœud (`k3d`)
> Arrêter d'abord Docker Compose (`.\scripts\stop.ps1`) pour préserver les 8 Go de RAM.

```powershell
# Créer un cluster k3d mono-nœud avec mapping du port 3000
k3d cluster create crm-cluster --servers 1 --agents 0 -p "8080:80@loadbalancer"

# Initialiser Dapr sur Kubernetes (nécessite dapr-cli)
dapr init -k --wait
```

## 2. Construction et import des images locales dans `k3d`
```powershell
docker build -t crm/auth-service:latest ./services/auth-service
docker build -t crm/customer-service:latest ./services/customer-service
docker build -t crm/sales-service:latest ./services/sales-service
docker build -t crm/notification-service:latest ./services/notification-service
docker build -t crm/frontend:latest ./frontend

k3d image import crm/auth-service:latest crm/customer-service:latest crm/sales-service:latest crm/notification-service:latest crm/frontend:latest -c crm-cluster
```

## 3. Déploiement des manifestes
```powershell
kubectl apply -f infrastructure/kubernetes/namespace.yaml
kubectl apply -f infrastructure/kubernetes/configmaps/
kubectl apply -f infrastructure/kubernetes/secrets/
kubectl apply -f infrastructure/kubernetes/postgres/
kubectl apply -f infrastructure/kubernetes/redis/
kubectl apply -f infrastructure/dapr/
kubectl apply -f infrastructure/kubernetes/auth-service/
kubectl apply -f infrastructure/kubernetes/customer-service/deployment.yaml
kubectl apply -f infrastructure/kubernetes/sales-service/
kubectl apply -f infrastructure/kubernetes/notification-service/
kubectl apply -f infrastructure/kubernetes/frontend/
kubectl apply -f infrastructure/kubernetes/ingress/
```

## 4. Gestion du cycle de vie et Scaling
```powershell
kubectl get pods -n crm
kubectl logs deployment/customer-service -n crm

# Scaling manuel
kubectl scale deployment customer-service --replicas=3 -n crm
kubectl scale deployment customer-service --replicas=1 -n crm

# Arrêt contrôlé et redémarrage
kubectl scale deployment customer-service --replicas=0 -n crm
kubectl scale deployment customer-service --replicas=1 -n crm
```

## 5. HPA (HorizontalPodAutoscaler)
Le manifeste [`hpa.yaml`](../infrastructure/kubernetes/customer-service/hpa.yaml) configure un autoscaling modéré (`minReplicas: 1`, `maxReplicas: 3`, cible CPU `75%`).
Prérequis : Metrics Server actif (`k3s` l'inclut par défaut) et `resources.requests` définis sur le Deployment.

## 6. Stratégies de déploiement
- **Rolling Update** (implémentée dans tous nos Deployments : `maxUnavailable: 0, maxSurge: 1`) : remplace les pods progressivement sans interruption de service, avec rollback immédiat via `kubectl rollout undo deployment/customer-service -n crm`.
- **Blue-Green Deployment** : deux environnements complets (`blue` et `green`), bascule instantanée du `Service` via son sélecteur de label. Double temporairement la RAM requise (non activé par défaut sur 8 Go).
- **Canary Deployment** : exposition progressive (ex. 10% puis 50% du trafic) vers une nouvelle révision avant généralisation.

## 7. Scénario pédagogique : ajout de `Invoice Service`
1. Code minimal dans [`services/invoice-service/`](../services/invoice-service/app/main.py).
2. Build et import dans `k3d` :
   ```powershell
   docker build -t crm/invoice-service:latest ./services/invoice-service
   k3d image import crm/invoice-service:latest -c crm-cluster
   ```
3. Déploiement K8s + Dapr :
   ```powershell
   kubectl apply -f infrastructure/kubernetes/invoice-service/deployment.yaml
   kubectl get pods -n crm -l app=invoice-service
   ```
4. Test via port-forward : `kubectl port-forward svc/invoice-service 8005:8005 -n crm` puis `GET http://localhost:8005/api/invoices`.
