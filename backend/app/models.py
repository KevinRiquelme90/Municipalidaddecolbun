from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Municipality(Base):
    __tablename__ = "municipalities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    address: Mapped[str] = mapped_column(String(200), default="")
    clients: Mapped[list["Client"]] = relationship(back_populates="municipality")
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="municipality")


class Client(Base):
    __tablename__ = "clients"
    id: Mapped[int] = mapped_column(primary_key=True)
    rut: Mapped[str] = mapped_column(String(12), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    email: Mapped[str] = mapped_column(String(180), default="")
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"))
    municipality: Mapped[Municipality] = relationship(back_populates="clients")
    vehicles: Mapped[list["Vehicle"]] = relationship(back_populates="client")


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"), index=True)
    plate: Mapped[str] = mapped_column(String(8), unique=True, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(50), index=True)
    brand: Mapped[str] = mapped_column(String(80), default="")
    model: Mapped[str] = mapped_column(String(80), default="")
    year: Mapped[int] = mapped_column(Integer)
    complete: Mapped[bool] = mapped_column(Boolean, default=True)
    client: Mapped[Client] = relationship(back_populates="vehicles")
    municipality: Mapped[Municipality] = relationship(back_populates="vehicles")


class Tariff(Base):
    __tablename__ = "tariffs"
    __table_args__ = (UniqueConstraint("municipality_id", "period", "vehicle_type", name="uq_tariff_period_type"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"), index=True)
    period: Mapped[str] = mapped_column(String(4), index=True)
    vehicle_type: Mapped[str] = mapped_column(String(50))
    base_amount: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TariffHistory(Base):
    __tablename__ = "tariff_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    tariff_id: Mapped[int] = mapped_column(ForeignKey("tariffs.id"), index=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"), index=True)
    period: Mapped[str] = mapped_column(String(4), index=True)
    vehicle_type: Mapped[str] = mapped_column(String(50))
    base_amount: Mapped[int] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    changed_by: Mapped[str] = mapped_column(String(80), default="municipal-admin")


class Surcharge(Base):
    __tablename__ = "surcharges"
    id: Mapped[int] = mapped_column(primary_key=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"), index=True)
    period: Mapped[str] = mapped_column(String(4), index=True)
    description: Mapped[str] = mapped_column(String(140))
    amount: Mapped[float] = mapped_column(Numeric(12, 2))
    is_percentage: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Quote(Base):
    __tablename__ = "quotes"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"))
    period: Mapped[str] = mapped_column(String(4))
    lines: Mapped[list[dict]] = mapped_column(JSON)
    total: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed: Mapped[bool] = mapped_column(Boolean, default=False)


class Purchase(Base):
    __tablename__ = "purchases"
    id: Mapped[int] = mapped_column(primary_key=True)
    quote_id: Mapped[str] = mapped_column(ForeignKey("quotes.id"), unique=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    municipality_id: Mapped[int] = mapped_column(ForeignKey("municipalities.id"))
    period: Mapped[str] = mapped_column(String(4))
    payment_plan: Mapped[str] = mapped_column(String(20))
    total: Mapped[int] = mapped_column(Integer)
    amount_paid: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    details: Mapped[list["PurchaseDetail"]] = relationship(back_populates="purchase", cascade="all, delete-orphan")
    installments: Mapped[list["Installment"]] = relationship(back_populates="purchase", cascade="all, delete-orphan")


class PurchaseDetail(Base):
    __tablename__ = "purchase_details"
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"), index=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    plate: Mapped[str] = mapped_column(String(8))
    vehicle_type: Mapped[str] = mapped_column(String(50))
    brand: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(80))
    year: Mapped[int] = mapped_column(Integer)
    base_amount: Mapped[int] = mapped_column(Integer)
    surcharge_snapshot: Mapped[list[dict]] = mapped_column(JSON)
    total: Mapped[int] = mapped_column(Integer)
    purchase: Mapped[Purchase] = relationship(back_populates="details")


class PermitRecord(Base):
    __tablename__ = "permit_records"
    __table_args__ = (UniqueConstraint("vehicle_id", "period", name="uq_vehicle_permit_period"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), index=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"), index=True)
    period: Mapped[str] = mapped_column(String(4))
    status: Mapped[str] = mapped_column(String(30), default="partially_paid")


class Installment(Base):
    __tablename__ = "installments"
    __table_args__ = (UniqueConstraint("purchase_id", "number", name="uq_installment_number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("purchases.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    amount: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    purchase: Mapped[Purchase] = relationship(back_populates="installments")
    payment: Mapped["Payment | None"] = relationship(back_populates="installment", uselist=False)


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(primary_key=True)
    installment_id: Mapped[int] = mapped_column(ForeignKey("installments.id"), unique=True, index=True)
    folio: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True)
    amount: Mapped[int] = mapped_column(Integer)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    installment: Mapped[Installment] = relationship(back_populates="payment")
