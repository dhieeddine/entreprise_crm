from datetime import date, datetime, timezone
from decimal import Decimal
from enum import Enum
from sqlalchemy import Date, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class OpportunityStatus(str, Enum):
    NOUVEAU = "NOUVEAU"
    EN_COURS = "EN_COURS"
    EN_NEGOCIATION = "EN_NEGOCIATION"
    GAGNE = "GAGNE"
    PERDU = "PERDU"


class Opportunity(Base):
    """Modèle opportunité commerciale géré exclusivement par sales-service."""

    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    customer_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    assigned_to: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(String(32), default=OpportunityStatus.NOUVEAU.value, nullable=False, index=True)
    expected_close_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
