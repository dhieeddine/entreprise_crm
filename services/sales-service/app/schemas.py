from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models import OpportunityStatus


class OpportunityBase(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=2000)
    customer_id: int = Field(gt=0)
    assigned_to: int | None = None
    amount: Decimal = Field(ge=Decimal("0.00"), max_digits=12, decimal_places=2)
    status: OpportunityStatus = OpportunityStatus.NOUVEAU
    expected_close_date: date | None = None


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    customer_id: int | None = Field(default=None, gt=0)
    assigned_to: int | None = None
    amount: Decimal | None = Field(default=None, ge=Decimal("0.00"), max_digits=12, decimal_places=2)
    status: OpportunityStatus | None = None
    expected_close_date: date | None = None


class OpportunityStatusUpdate(BaseModel):
    status: OpportunityStatus


class OpportunityAssignUpdate(BaseModel):
    assigned_to: int = Field(gt=0)


class OpportunityOut(BaseModel):
    id: int
    title: str
    description: str
    customer_id: int
    assigned_to: int | None
    amount: float
    status: OpportunityStatus
    expected_close_date: date | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SalesStatsOut(BaseModel):
    total_opportunities: int
    won_opportunities: int
    lost_opportunities: int
    estimated_revenue: float
    won_revenue: float
    by_status: dict[str, int]
