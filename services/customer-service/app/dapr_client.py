from datetime import datetime, timezone
import logging
from typing import Any
import uuid
import httpx
from prometheus_client import Counter

from app.config import get_settings
from app.logging_config import correlation_id_ctx

settings = get_settings()
logger = logging.getLogger(settings.service_name)

EVENTS_PUBLISHED_TOTAL = Counter(
    "crm_events_published_total",
    "Nombre total d'événements publiés via Dapr Pub/Sub",
    ["service", "event_type", "status"],
)

SYNC_INVOCATIONS_TOTAL = Counter(
    "crm_dapr_sync_invocations_total",
    "Nombre total d'invocations synchrones Dapr",
    ["caller", "target", "status"],
)


async def invoke_sales_opportunities(
    customer_id: int,
    auth_token: str,
) -> tuple[list[dict[str, Any]], bool, str | None]:
    """
    Appelle sales-service de manière synchrone via le sidecar Dapr Service Invocation.
    Retourne (liste_opportunites, service_disponible, message_erreur).
    """
    url = (
        f"{settings.dapr_base_url}/v1.0/invoke/{settings.sales_service_app_id}"
        f"/method/api/opportunities/by-customer/{customer_id}"
    )
    corr_id = correlation_id_ctx.get()
    headers = {
        "Authorization": f"Bearer {auth_token}",
        "X-Correlation-ID": corr_id,
    }
    try:
        async with httpx.AsyncClient(timeout=settings.dapr_timeout_seconds) as client:
            response = await client.get(url, headers=headers)
        if response.status_code == 200:
            SYNC_INVOCATIONS_TOTAL.labels(
                caller=settings.service_name,
                target=settings.sales_service_app_id,
                status="success",
            ).inc()
            logger.info(
                "Invocation Dapr réussie vers %s pour customer_id=%s",
                settings.sales_service_app_id,
                customer_id,
            )
            return response.json(), True, None

        SYNC_INVOCATIONS_TOTAL.labels(
            caller=settings.service_name,
            target=settings.sales_service_app_id,
            status="http_error",
        ).inc()
        msg = f"Le service des ventes a répondu avec le statut HTTP {response.status_code}."
        logger.warning("Invocation Dapr en erreur (%s): %s", response.status_code, msg)
        return [], False, msg
    except httpx.TimeoutException:
        SYNC_INVOCATIONS_TOTAL.labels(
            caller=settings.service_name,
            target=settings.sales_service_app_id,
            status="timeout",
        ).inc()
        msg = "Délai d'attente dépassé lors de l'appel à sales-service via Dapr."
        logger.error(msg)
        return [], False, msg
    except httpx.RequestError as exc:
        SYNC_INVOCATIONS_TOTAL.labels(
            caller=settings.service_name,
            target=settings.sales_service_app_id,
            status="unreachable",
        ).inc()
        msg = f"Impossible de joindre sales-service via Dapr ({type(exc).__name__})."
        logger.error("%s", msg)
        return [], False, msg


async def publish_customer_created(customer_data: dict[str, Any]) -> bool:
    """Publie l'événement CustomerCreated sur le topic customer-created via Dapr Pub/Sub."""
    event_id = str(uuid.uuid4())
    corr_id = correlation_id_ctx.get()
    event_payload = {
        "event_id": event_id,
        "event_type": "CustomerCreated",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "correlation_id": corr_id,
        "data": customer_data,
    }
    url = f"{settings.dapr_base_url}/v1.0/publish/{settings.dapr_pubsub_name}/customer-created"
    headers = {"Content-Type": "application/json", "X-Correlation-ID": corr_id}

    try:
        async with httpx.AsyncClient(timeout=settings.dapr_timeout_seconds) as client:
            response = await client.post(url, json=event_payload, headers=headers)
        if response.status_code in (200, 204):
            EVENTS_PUBLISHED_TOTAL.labels(
                service=settings.service_name,
                event_type="CustomerCreated",
                status="success",
            ).inc()
            logger.info(
                "Événement CustomerCreated publié (customer_id=%s)",
                customer_data.get("id"),
                extra={"event_id": event_id},
            )
            return True

        EVENTS_PUBLISHED_TOTAL.labels(
            service=settings.service_name,
            event_type="CustomerCreated",
            status="error",
        ).inc()
        logger.error(
            "Échec publication CustomerCreated (HTTP %s)",
            response.status_code,
            extra={"event_id": event_id},
        )
        return False
    except httpx.HTTPError as exc:
        EVENTS_PUBLISHED_TOTAL.labels(
            service=settings.service_name,
            event_type="CustomerCreated",
            status="error",
        ).inc()
        logger.error(
            "Erreur réseau lors de la publication CustomerCreated: %s",
            exc,
            extra={"event_id": event_id},
        )
        return False
