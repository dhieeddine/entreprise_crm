import logging
from typing import Any
from fastapi import APIRouter, Depends, Request
from prometheus_client import Counter
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Notification, ProcessedEvent
from app.schemas import DomainEvent

router = APIRouter(tags=["Événements Dapr"])
settings = get_settings()
logger = logging.getLogger(settings.service_name)

EVENTS_CONSUMED_TOTAL = Counter(
    "crm_events_consumed_total",
    "Nombre total d'événements consommés par notification-service",
    ["event_type", "status"],
)
NOTIFICATIONS_CREATED_TOTAL = Counter(
    "crm_notifications_created_total",
    "Nombre total de notifications créées",
    ["event_type"],
)


@router.get("/dapr/subscribe", include_in_schema=False)
def dapr_subscribe() -> list[dict[str, str]]:
    """Déclaration programmatique des abonnements Dapr Pub/Sub."""
    pubsub = settings.dapr_pubsub_name
    return [
        {"pubsubname": pubsub, "topic": "customer-created", "route": "/events/customer-created"},
        {"pubsubname": pubsub, "topic": "opportunity-created", "route": "/events/opportunity-created"},
        {
            "pubsubname": pubsub,
            "topic": "opportunity-status-changed",
            "route": "/events/opportunity-status-changed",
        },
        {"pubsubname": pubsub, "topic": "opportunity-assigned", "route": "/events/opportunity-assigned"},
    ]


def _extract_domain_event(raw_body: Any) -> DomainEvent:
    """Extrait l'événement métier depuis une enveloppe CloudEvents Dapr ou un payload JSON direct."""
    if not isinstance(raw_body, dict):
        raise ValueError("Payload JSON invalide")

    # Dapr enveloppe le message dans {"id": ..., "data": <notre_event>, ...}
    if "data" in raw_body and isinstance(raw_body["data"], dict) and "event_id" in raw_body["data"]:
        return DomainEvent.model_validate(raw_body["data"])

    return DomainEvent.model_validate(raw_body)


def _build_notification(event: DomainEvent) -> Notification:
    data = event.data
    etype = event.event_type

    if etype == "CustomerCreated":
        company = data.get("company", "Entreprise inconnue")
        full_name = f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
        return Notification(
            event_id=event.event_id,
            event_type=etype,
            title="Nouveau client créé",
            message=f"Le client {full_name} ({company}) a été ajouté au CRM.",
            recipient_user_id=data.get("assigned_to"),
            resource_type="customer",
            resource_id=data.get("id"),
            correlation_id=event.correlation_id,
        )

    if etype == "OpportunityCreated":
        title_opp = data.get("title", "Opportunité")
        amount = data.get("amount", 0)
        return Notification(
            event_id=event.event_id,
            event_type=etype,
            title="Nouvelle opportunité commerciale",
            message=f"L'opportunité « {title_opp} » ({amount} €) a été créée.",
            recipient_user_id=data.get("assigned_to"),
            resource_type="opportunity",
            resource_id=data.get("id"),
            correlation_id=event.correlation_id,
        )

    if etype == "OpportunityStatusChanged":
        title_opp = data.get("title", "Opportunité")
        old_s = data.get("old_status", "?")
        new_s = data.get("new_status", "?")
        return Notification(
            event_id=event.event_id,
            event_type=etype,
            title="Statut d'opportunité modifié",
            message=f"L'opportunité « {title_opp} » est passée de {old_s} à {new_s}.",
            recipient_user_id=data.get("assigned_to"),
            resource_type="opportunity",
            resource_id=data.get("id"),
            correlation_id=event.correlation_id,
        )

    if etype == "OpportunityAssigned":
        title_opp = data.get("title", "Opportunité")
        return Notification(
            event_id=event.event_id,
            event_type=etype,
            title="Opportunité attribuée",
            message=f"L'opportunité « {title_opp} » vous a été attribuée.",
            recipient_user_id=data.get("assigned_to"),
            resource_type="opportunity",
            resource_id=data.get("id"),
            correlation_id=event.correlation_id,
        )

    raise ValueError(f"Type d'événement inconnu: {etype}")


async def _handle_event(request: Request, db: Session, expected_type: str) -> dict[str, str]:
    try:
        raw_body = await request.json()
        event = _extract_domain_event(raw_body)
        if event.event_type != expected_type:
            raise ValueError(f"Type attendu {expected_type}, reçu {event.event_type}")
    except (ValueError, ValidationError) as exc:
        EVENTS_CONSUMED_TOTAL.labels(event_type=expected_type, status="invalid").inc()
        logger.error("Événement invalide ignoré (DROP) sur %s: %s", expected_type, exc)
        return {"status": "DROP"}

    # Vérification d'idempotence
    already_processed = db.query(ProcessedEvent).filter(ProcessedEvent.event_id == event.event_id).first()
    if already_processed:
        EVENTS_CONSUMED_TOTAL.labels(event_type=event.event_type, status="duplicate").inc()
        logger.info(
            "Événement déjà traité (idempotence), ignoré sans doublon",
            extra={"event_id": event.event_id},
        )
        return {"status": "SUCCESS"}

    try:
        notification = _build_notification(event)
        processed = ProcessedEvent(event_id=event.event_id, event_type=event.event_type)
        db.add(processed)
        db.add(notification)
        db.commit()

        EVENTS_CONSUMED_TOTAL.labels(event_type=event.event_type, status="success").inc()
        NOTIFICATIONS_CREATED_TOTAL.labels(event_type=event.event_type).inc()
        logger.info(
            "Notification créée pour %s (resource_id=%s)",
            event.event_type,
            notification.resource_id,
            extra={"event_id": event.event_id},
        )
        return {"status": "SUCCESS"}
    except Exception as exc:
        db.rollback()
        EVENTS_CONSUMED_TOTAL.labels(event_type=event.event_type, status="error").inc()
        logger.exception("Erreur lors du traitement de l'événement: %s", exc, extra={"event_id": event.event_id})
        return {"status": "RETRY"}


@router.post("/events/customer-created")
async def on_customer_created(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return await _handle_event(request, db, "CustomerCreated")


@router.post("/events/opportunity-created")
async def on_opportunity_created(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return await _handle_event(request, db, "OpportunityCreated")


@router.post("/events/opportunity-status-changed")
async def on_opportunity_status_changed(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return await _handle_event(request, db, "OpportunityStatusChanged")


@router.post("/events/opportunity-assigned")
async def on_opportunity_assigned(request: Request, db: Session = Depends(get_db)) -> dict[str, str]:
    return await _handle_event(request, db, "OpportunityAssigned")
