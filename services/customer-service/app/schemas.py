from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import CustomerStatus


class CustomerBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    company: str = Field(min_length=1, max_length=150)
    email: EmailStr
    phone: str = Field(default="", max_length=40)
    address: str = Field(default="", max_length=255)
    city: str = Field(default="", max_length=100)
    country: str = Field(default="France", max_length=100)
    status: CustomerStatus = CustomerStatus.PROSPECT
    assigned_to: int | None = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    company: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    status: CustomerStatus | None = None
    assigned_to: int | None = None


class CustomerOut(BaseModel):
    id: int
    first_name: str
    last_name: str
    company: str
    email: EmailStr
    phone: str
    address: str
    city: str
    country: str
    status: CustomerStatus
    assigned_to: int | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CustomerDetailOut(CustomerOut):
    opportunities: list[dict[str, Any]] = Field(default_factory=list)
    sales_service_available: bool = True
    sales_service_error: str | None = None


class CustomerStatsOut(BaseModel):
    total_customers: int
    by_status: dict[str, int]
