import logging
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.config import get_settings
from app.dapr_client import invoke_sales_opportunities, publish_customer_created
from app.database import get_db
from app.models import Customer, CustomerStatus
from app.schemas import CustomerCreate, CustomerDetailOut, CustomerOut, CustomerStatsOut, CustomerUpdate
from app.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/api/customers", tags=["Clients"])
logger = logging.getLogger(get_settings().service_name)


def _check_customer_access(customer: Customer, current_user: AuthenticatedUser) -> None:
    if current_user.role != "ADMIN" and customer.assigned_to != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous n'êtes pas autorisé à accéder à ce client.",
        )


@router.get("/stats", response_model=CustomerStatsOut)
def get_customer_stats(
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CustomerStatsOut:
    """Retourne les statistiques réelles des clients pour le tableau de bord."""
    query = db.query(Customer)
    if current_user.role != "ADMIN":
        query = query.filter(Customer.assigned_to == current_user.id)

    total = query.count()
    rows = query.with_entities(Customer.status, func.count(Customer.id)).group_by(Customer.status).all()
    by_status = {s.value: 0 for s in CustomerStatus}
    for st, count in rows:
        by_status[st] = count

    return CustomerStatsOut(total_customers=total, by_status=by_status)


@router.get("", response_model=list[CustomerOut])
def list_customers(
    q: str | None = Query(default=None, description="Recherche par nom, prénom, entreprise, e-mail ou ville"),
    status_filter: CustomerStatus | None = Query(default=None, alias="status"),
    assigned_to: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[CustomerOut]:
    """Liste les clients avec recherche et filtres (filtrage automatique pour COMMERCIAL)."""
    query = db.query(Customer)
    if current_user.role != "ADMIN":
        query = query.filter(Customer.assigned_to == current_user.id)
    elif assigned_to is not None:
        query = query.filter(Customer.assigned_to == assigned_to)

    if status_filter is not None:
        query = query.filter(Customer.status == status_filter.value)

    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Customer.first_name.ilike(pattern),
                Customer.last_name.ilike(pattern),
                Customer.company.ilike(pattern),
                Customer.email.ilike(pattern),
                Customer.city.ilike(pattern),
            )
        )

    customers = query.order_by(Customer.id.desc()).all()
    return [CustomerOut.model_validate(c) for c in customers]


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
async def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CustomerOut:
    """Crée un client et publie l'événement CustomerCreated via Dapr Pub/Sub."""
    assigned_to = payload.assigned_to
    if current_user.role != "ADMIN":
        assigned_to = current_user.id
    elif assigned_to is None:
        assigned_to = current_user.id

    customer = Customer(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        company=payload.company.strip(),
        email=payload.email.lower(),
        phone=payload.phone.strip(),
        address=payload.address.strip(),
        city=payload.city.strip(),
        country=payload.country.strip(),
        status=payload.status.value,
        assigned_to=assigned_to,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)

    logger.info("Client créé customer_id=%s par user_id=%s", customer.id, current_user.id)
    await publish_customer_created(
        {
            "id": customer.id,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "company": customer.company,
            "email": customer.email,
            "assigned_to": customer.assigned_to,
            "created_by": current_user.id,
        }
    )
    return CustomerOut.model_validate(customer)


@router.get("/{customer_id}", response_model=CustomerDetailOut)
async def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CustomerDetailOut:
    """Consulte la fiche détaillée d'un client avec ses opportunités via Dapr Service Invocation."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable.")
    _check_customer_access(customer, current_user)

    opportunities, available, err_msg = await invoke_sales_opportunities(customer_id, current_user.token)
    base_data = CustomerOut.model_validate(customer).model_dump()
    return CustomerDetailOut(
        **base_data,
        opportunities=opportunities,
        sales_service_available=available,
        sales_service_error=err_msg,
    )


@router.put("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CustomerOut:
    """Met à jour les informations d'un client."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable.")
    _check_customer_access(customer, current_user)

    updates = payload.model_dump(exclude_unset=True)
    if "assigned_to" in updates and current_user.role != "ADMIN":
        updates.pop("assigned_to")
    if "status" in updates and updates["status"] is not None:
        updates["status"] = updates["status"].value
    if "email" in updates and updates["email"] is not None:
        updates["email"] = updates["email"].lower()

    for field, value in updates.items():
        setattr(customer, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(customer)
    logger.info("Client mis à jour customer_id=%s par user_id=%s", customer.id, current_user.id)
    return CustomerOut.model_validate(customer)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> None:
    """Supprime un client."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable.")
    _check_customer_access(customer, current_user)

    db.delete(customer)
    db.commit()
    logger.info("Client supprimé customer_id=%s par user_id=%s", customer_id, current_user.id)
