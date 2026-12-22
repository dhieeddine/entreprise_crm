# Sécurité de l'application et des communications

## 1. Authentification et Autorisation (RBAC)
- **Hachage des mots de passe** : `Argon2` via `pwdlib[argon2]` dans `auth-service`. Aucun mot de passe en clair n'est stocké ni journalisé.
- **JWT** : jetons signés `HS256` avec expiration (`JWT_EXPIRE_MINUTES=60`) contenant `sub`, `email`, `role`, `full_name`.
- **RBAC** :
  - `ADMIN` : accès complet (gestion des utilisateurs, réattribution, tous les clients et opportunités).
  - `COMMERCIAL` : accès strictement filtré aux clients et opportunités qui lui sont attribués (`assigned_to == user.id`).
- **Déconnexion** : suppression du jeton JWT du `localStorage` côté frontend + audit côté `auth-service`.

## 2. Protection des données et configuration
- Aucun secret en dur dans le code source : utilisation de variables d'environnement (`.env` ignoré par Git, modèle `.env.example`) et `Secret` Kubernetes (`crm-secrets`).
- Requêtes paramétrées SQLAlchemy ORM contre les injections SQL.
- Validation stricte des entrées via Pydantic v2.
- CORS restreint aux origines autorisées (`CORS_ORIGINS`).

## 3. Sécurité interservices et limites de confiance Dapr
- Utiliser Dapr ne rend pas automatiquement les appels sûrs :
  1. Les jetons JWT utilisateurs (`Authorization: Bearer ...`) sont propagés lors des appels synchrones (`customer-service` -> `sales-service`), et `sales-service` re-vérifie la signature et les droits RBAC.
  2. Dans Kubernetes, l'activation de **mTLS Dapr** (activé par défaut avec le service `dapr-sentry` lors de `dapr init -k`) chiffre et authentifie les communications entre sidecars.
  3. Les ports internes et bases PostgreSQL ne doivent pas être exposés publiquement en production (NetworkPolicies / pare-feu).
