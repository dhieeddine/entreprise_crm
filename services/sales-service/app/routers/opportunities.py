import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import get_settings
from app.dapr_client import publish_sales_event
from app.database import get_db
from app.models import Opportunity, OpportunityStatus
from app.schemas import (
    OpportunityAssignUpdate,
    OpportunityCreate,
    OpportunityOut,
    OpportunityStatusUpdate,
    OpportunityUpdate,
    SalesStatsOut,
)
from app.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/api/opportunities", tags=["Opportunités"])
logger = logging.getLogger(get_settings().service_name)


def _check_opportunity_access(opp: Opportunity, current_user: AuthenticatedUser) -> None:
    if current_user.role != "ADMIN" and opp.assigned_to != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'êtes pas autorisé à accéder à cette opportunité.",
        )


@router.get("/stats", response_model=SalesStatsOut)
def get_sales_stats(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> SalesStatsOut:
    """Calcule les statistiques commerciales réelles depuis la base sales_db."""
    query = db.query(Opportunity)
    if current_user.role != "ADMIN":
        query = query.filter(Opportunity.assigned_to == current_user.id)

    opportunities = query.all()
    by_status = {s.value: 0 for s in OpportunityStatus}
    estimated_revenue = 0.0
    won_revenue = 0.0

    for opp in opportunities:
        by_status[opp.status] = by_status.get(opp.status, 0) + 1
        amount = float(opp.amount or 0)
        if opp.status != OpportunityStatus.PERDU.value:
            estimated_revenue += amount
        if opp.status == OpportunityStatus.GAGNE.value:
            won_revenue += amount

    return SalesStatsOut(
        total_opportunities=len(opportunities),
        won_opportunities=by_status[OpportunityStatus.GAGNE.value],
        lost_opportunities=by_status[OpportunityStatus.PERDU.value],
        estimated_revenue=round(estimated_revenue, 2),
        won_revenue=round(won_revenue, 2),
        by_status=by_status,
    )


@router.get("/by-customer/{customer_id}", response_model=list[OpportunityOut])
def get_opportunities_by_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[OpportunityOut]:
    """Retourne les opportunités d'un client (utilisé notamment par customer-service via Dapr)."""
    query = db.query(Opportunity).filter(Opportunity.customer_id == customer_id)
    if current_user.role != "ADMIN":
        query = query.filter(Opportunity.assigned_to == current_user.id)
    opportunities = query.order_by(Opportunity.id.desc()).all()
    return [OpportunityOut.model_validate(o) for o in opportunities]


@router.get("", response_model=list[OpportunityOut])
def list_opportunities(
    q: str | None = Query(default=None),
    status_filter: OpportunityStatus | None = Query(default=None, alias="status"),
    customer_id: int | None = Query(default=None),
    assigned_to: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[OpportunityOut]:
    """Liste les opportunités commerciales avec filtres."""
    query = db.query(Opportunity)
    if current_user.role != "ADMIN":
        query = query.filter(Opportunity.assigned_to == current_user.id)
    elif assigned_to is not None:
        query = query.filter(Opportunity.assigned_to == assigned_to)

    if status_filter is not None:
        query = query.filter(Opportunity.status == status_filter.value)
    if customer_id is not None:
        query = query.filter(Opportunity.customer_id == customer_id)
    if q:
        query = query.filter(Opportunity.title.ilike(f"%{q.strip()}%"))

    opportunities = query.order_by(Opportunity.id.desc()).all()
    return [OpportunityOut.model_validate(o) for o in opportunities]


@router.post("", response_model=OpportunityOut, status_code=status.HTTP_201_CREATED)
async def create_opportunity(
    payload: OpportunityCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> OpportunityOut:
    """Crée une opportunité et publie OpportunityCreated."""
    assigned_to = payload.assigned_to
    if current_user.role != "ADMIN":
        assigned_to = current_user.id
    elif assigned_to is None:
        assigned_to = current_user.id

    opp = Opportunity(
        title=payload.title.strip(),
        description=payload.description.strip(),
        customer_id=payload.customer_id,
        assigned_to=assigned_to,
        amount=payload.amount,
        status=payload.status.value,
        expected_close_date=payload.expected_close_date,
    )
    db.add(opp)
    db.commit()
    db.refresh(opp)

    logger.info("Opportunité créée opportunity_id=%s par user_id=%s", opp.id, current_user.id)
    await publish_sales_event(
        "opportunity-created",
        "OpportunityCreated",
        {
            "id": opp.id,
            "title": opp.title,
            "customer_id": opp.customer_id,
            "assigned_to": opp.assigned_to,
            "amount": float(opp.amount),
            "status": opp.status,
            "created_by": current_user.id,
        },
    )
    return OpportunityOut.model_validate(opp)


@router.get("/{opportunity_id}", response_model=OpportunityOut)
def get_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> OpportunityOut:
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunité introuvable.")
    _check_opportunity_access(opp, current_user)
    return OpportunityOut.model_validate(opp)


@router.put("/{opportunity_id}", response_model=OpportunityOut)
async def update_opportunity(
    opportunity_id: int,
    payload: OpportunityUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> OpportunityOut:
    """Met à jour une opportunité et publie les événements si statut ou commercial change."""
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunité introuvable.")
    _check_opportunity_access(opp, current_user)

    old_status = opp.status
    old_assigned = opp.assigned_to
    updates = payload.model_dump(exclude_unset=True)

    if "assigned_to" in updates and current_user.role != "ADMIN":
        updates.pop("assigned_to")
    if "status" in updates and updates["status"] is not None:
        updates["status"] = updates["status"].value

    for field, value in updates.items():
        setattr(opp, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(opp)

    if opp.status != old_status:
        await publish_sales_event(
            "opportunity-status-changed",
            "OpportunityStatusChanged",
            {
                "id": opp.id,
                "title": opp.title,
                "customer_id": opp.customer_id,
                "assigned_to": opp.assigned_to,
                "old_status": old_status,
                "new_status": opp.status,
                "changed_by": current_user.id,
            },
        )
    if opp.assigned_to != old_assigned and opp.assigned_to is not None:
        await publish_sales_event(
            "opportunity-assigned",
            "OpportunityAssigned",
            {
                "id": opp.id,
                "title": opp.title,
                "customer_id": opp.customer_id,
                "assigned_to": opp.assigned_to,
                "assigned_by": current_user.id,
            },
        )

    return OpportunityOut.model_validate(opp)


@router.patch("/{opportunity_id}/status", response_model=OpportunityOut)
async def update_opportunity_status(
    opportunity_id: int,
    payload: OpportunityStatusUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> OpportunityOut:
    """Met à jour le statut d'une opportunité et publie OpportunityStatusChanged."""
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunité introuvable.")
    _check_opportunity_access(opp, current_user)

    old_status = opp.status
    new_status = payload.status.value
    opp.status = new_status
    db.commit()
    db.refresh(opp)

    if old_status != new_status:
        await publish_sales_event(
            "opportunity-status-changed",
            "OpportunityStatusChanged",
            {
                "id": opp.id,
                "title": opp.title,
                "customer_id": opp.customer_id,
                "assigned_to": opp.assigned_to,
                "old_status": old_status,
                "new_status": new_status,
                "changed_by": current_user.id,
            },
        )
    return OpportunityOut.model_validate(opp)


@router.patch("/{opportunity_id}/assign", response_model=OpportunityOut)
async def assign_opportunity(
    opportunity_id: int,
    payload: OpportunityAssignUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> OpportunityOut:
    """Attribue une opportunité à un commercial (réservé à ADMIN) et publie OpportunityAssigned."""
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seul un administrateur peut réattribuer une opportunité.",
        )
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunité introuvable.")

    opp.assigned_to = payload.assigned_to
    db.commit()
    db.refresh(opp)

    await publish_sales_event(
        "opportunity-assigned",
        "OpportunityAssigned",
        {
            "id": opp.id,
            "title": opp.title,
            "customer_id": opp.customer_id,
            "assigned_to": opp.assigned_to,
            "assigned_by": current_user.id,
        },
    )
    return OpportunityOut.model_validate(opp)


@router.delete("/{opportunity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_opportunity(
    opportunity_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    opp = db.query(Opportunity).filter(Opportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunité introuvable.")
    _check_opportunity_access(opp, current_user)

    db.delete(opp)
    db.commit()
    logger.info("Opportunité supprimée opportunity_id=%s par user_id=%s", opportunity_id, current_user.id)
