from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class QuoteRequest(ApiModel):
    client_id: int
    vehicle_ids: list[int] = Field(min_length=1, max_length=10)
    period: str = Field(min_length=4, max_length=4)

    @field_validator("vehicle_ids")
    @classmethod
    def distinct_vehicles(cls, value: list[int]) -> list[int]:
        if len(set(value)) != len(value):
            raise ValueError("No repitas vehículos en la cotización.")
        return value

    @field_validator("period")
    @classmethod
    def numeric_period(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("El período debe tener formato de año.")
        return value


class PurchaseRequest(ApiModel):
    quote_id: str
    plan: Literal["full", "two_installments"]
    idempotency_key: str = Field(min_length=8, max_length=80)


class PaymentRequest(ApiModel):
    installment_id: int
    amount: int = Field(gt=0)
    idempotency_key: str = Field(min_length=8, max_length=80)


class TariffWrite(ApiModel):
    municipality_id: int
    period: str = Field(min_length=4, max_length=4)
    vehicle_type: str = Field(min_length=2, max_length=50)
    base_amount: int = Field(gt=0)
    active: bool = True

    @field_validator("period")
    @classmethod
    def numeric_period(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("El período debe tener formato de año.")
        return value


class SurchargeWrite(ApiModel):
    municipality_id: int
    period: str = Field(min_length=4, max_length=4)
    description: str = Field(min_length=3, max_length=140)
    amount: float = Field(gt=0)
    is_percentage: bool = False
    active: bool = True
    valid_from: datetime | None = None
    valid_to: datetime | None = None

    @field_validator("period")
    @classmethod
    def numeric_period(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("El período debe tener formato de año.")
        return value


class QuoteLine(ApiModel):
    vehicle_id: int
    plate: str
    vehicle_type: str
    brand: str
    model: str
    year: int
    base_amount: int
    surcharges: list[dict]
    total: int


class QuoteOut(ApiModel):
    id: str
    client_id: int
    municipality_id: int
    period: str
    lines: list[QuoteLine]
    total: int
    created_at: datetime
    expires_at: datetime
    consumed: bool


class ReceiptOut(ApiModel):
    id: int
    folio: str
    amount: int
    paid_at: datetime
    installment_id: int


class InstallmentOut(ApiModel):
    id: int
    number: int
    amount: int
    status: str
    paid_at: datetime | None
    payment: ReceiptOut | None


class PurchaseOut(ApiModel):
    id: int
    client_id: int
    municipality_id: int
    period: str
    payment_plan: str
    total: int
    amount_paid: int
    status: str
    created_at: datetime
    details: list[dict]
    installments: list[InstallmentOut]
