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


async def publish_sales_event(topic: str, event_type: str, data: dict[str, Any]) -> bool:
    """Publie un événement commercial sur Dapr Pub/Sub (Redis)."""
    event_id = str(uuid.uuid4())
    corr_id = correlation_id_ctx.get()
    event_payload = {
        "event_id": event_id,
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "correlation_id": corr_id,
        "data": data,
    }
    url = f"{settings.dapr_base_url}/v1.0/publish/{settings.dapr_pubsub_name}/{topic}"
    headers = {"Content-Type": "application/json", "X-Correlation-ID": corr_id}

    try:
        async with httpx.AsyncClient(timeout=settings.dapr_timeout_seconds) as client:
            response = await client.post(url, json=event_payload, headers=headers)
        if response.status_code in (200, 204):
            EVENTS_PUBLISHED_TOTAL.labels(
                service=settings.service_name,
                event_type=event_type,
                status="success",
            ).inc()
            logger.info(
                "Événement %s publié sur %s (opportunity_id=%s)",
                event_type,
                topic,
                data.get("id"),
                extra={"event_id": event_id},
            )
            return True

        EVENTS_PUBLISHED_TOTAL.labels(
            service=settings.service_name,
            event_type=event_type,
            status="error",
        ).inc()
        logger.error(
            "Échec publication %s (HTTP %s)",
            event_type,
            response.status_code,
            extra={"event_id": event_id},
        )
        return False
    except httpx.HTTPError as exc:
        EVENTS_PUBLISHED_TOTAL.labels(
            service=settings.service_name,
            event_type=event_type,
            status="error",
        ).inc()
        logger.error(
            "Erreur réseau lors de la publication %s: %s",
            event_type,
            exc,
            extra={"event_id": event_id},
        )
        return False
