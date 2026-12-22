# Architecture du CRM Cloud Native

## 1. Vue d'ensemble des microservices

```mermaid
flowchart TB
    UI["Frontend React + Vite + TS (:3000)"]
    AUTH["Auth Service (:8001)"]
    CUST["Customer Service (:8002)"]
    SALES["Sales Service (:8003)"]
    NOTIF["Notification Service (:8004)"]
    PG[("PostgreSQL 16\nauth_db | customer_db | sales_db | notification_db")]
    REDIS[("Redis 7\nBroker Pub/Sub")]

    UI -->|JWT / REST| AUTH
    UI -->|JWT / REST| CUST
    UI -->|JWT / REST| SALES
    UI -->|JWT / REST| NOTIF

    AUTH --> PG
    CUST --> PG
    SALES --> PG
    NOTIF --> PG

    CUST <-->|Dapr Service Invocation| SALES
    CUST -->|Dapr Pub/Sub| REDIS
    SALES -->|Dapr Pub/Sub| REDIS
    REDIS -->|Dapr Pub/Sub| NOTIF
```

## 2. Communication synchrone (Dapr Service Invocation)

```mermaid
sequenceDiagram
    participant U as Utilisateur (Frontend)
    participant C as Customer Service
    participant DC as Sidecar Dapr (customer)
    participant DS as Sidecar Dapr (sales)
    participant S as Sales Service

    U->>C: GET /api/customers/1 (JWT + X-Correlation-ID)
    C->>DC: GET /v1.0/invoke/sales-service/method/api/opportunities/by-customer/1
    DC->>DS: Résolution App ID + Appel HTTP
    DS->>S: GET /api/opportunities/by-customer/1
    S-->>DS: 200 OK [opportunités]
    DS-->>DC: 200 OK
    DC-->>C: 200 OK
    C-->>U: Fiche client + opportunités (ou mode dégradé si timeout/panne)
```

## 3. Communication asynchrone (Dapr Pub/Sub Redis)

```mermaid
sequenceDiagram
    participant C as Customer / Sales Service
    participant D as Sidecar Dapr
    participant R as Redis Streams (pubsub)
    participant N as Notification Service

    C->>D: POST /v1.0/publish/pubsub/customer-created
    D->>R: XADD customer-created (event_id, correlation_id, data)
    R-->>N: POST /events/customer-created (CloudEvent)
    N->>N: Vérifie processed_events (Idempotence)
    N->>N: Insère Notification dans notification_db
    N-->>R: {"status": "SUCCESS"} (ACK)
```
