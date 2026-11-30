import hmac
import io
import logging
import os
import re
import unicodedata
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .db import Base, engine, get_db
from . import models as m
from .schemas import PaymentRequest, PurchaseRequest, QuoteRequest, SurchargeWrite, TariffWrite

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("municipalidad.api")
DEFAULT_PERIOD = os.getenv("PERMIT_PERIOD", "2026")
@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Sistema Municipal de Permisos de Circulación", version="1.0.0", lifespan=lifespan)
origins = [origin.strip() for origin in os.getenv("WEB_ORIGINS", "http://localhost:4200,http://localhost:8100").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type", "X-Admin-Key"])


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    expected = os.getenv("ADMIN_API_KEY", "")
    if not expected or not x_admin_key or not hmac.compare_digest(x_admin_key, expected):
        raise HTTPException(status_code=403, detail="Se requiere una clave municipal válida para administrar tarifas y cargos.")


def as_client(client: m.Client) -> dict:
    return {"id": client.id, "rut": client.rut, "name": client.name, "email": client.email, "municipalityId": client.municipality_id, "municipalityName": client.municipality.name if client.municipality else ""}


def purchase_detail(db: Session, purchase_id: int) -> m.Purchase:
    item = db.execute(select(m.Purchase).options(joinedload(m.Purchase.details), joinedload(m.Purchase.installments).joinedload(m.Installment.payment)).where(m.Purchase.id == purchase_id)).unique().scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=404, detail="No se encontró la compra solicitada.")
    return item


def serialize_purchase(item: m.Purchase) -> dict:
    return {
        "id": item.id, "clientId": item.client_id, "municipalityId": item.municipality_id,
        "period": item.period, "paymentPlan": item.payment_plan, "total": item.total,
        "amountPaid": item.amount_paid, "balance": item.total - item.amount_paid,
        "status": item.status, "createdAt": item.created_at,
        "details": [{"id": d.id, "vehicleId": d.vehicle_id, "plate": d.plate, "vehicleType": d.vehicle_type,
                     "brand": d.brand, "model": d.model, "year": d.year, "baseAmount": d.base_amount,
                     "surcharges": d.surcharge_snapshot, "total": d.total} for d in item.details],
        "installments": [{"id": i.id, "number": i.number, "amount": i.amount, "status": i.status,
                          "paidAt": i.paid_at, "payment": ({"id": i.payment.id, "folio": i.payment.folio,
                          "amount": i.payment.amount, "paidAt": i.payment.paid_at, "installmentId": i.payment.installment_id}
                          if i.payment else None)} for i in sorted(item.installments, key=lambda row: row.number)],
    }


@app.exception_handler(IntegrityError)
def integrity_error_handler(_request, exc: IntegrityError):
    logger.warning("database_integrity_rejected constraint=%s", str(exc.orig)[:160])
    return Response(status_code=409, content='{"detail":"La operación duplica un registro existente o incumple una regla de integridad."}', media_type="application/json")


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(select(1))
    return {"status": "ok", "database": "connected"}


@app.get("/municipalities")
def municipalities(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": x.id, "name": x.name, "address": x.address} for x in db.scalars(select(m.Municipality).order_by(m.Municipality.name))]


@app.get("/clients")
def clients(q: str = "", db: Session = Depends(get_db)) -> list[dict]:
    if re.fullmatch(r"[0-9.]+-[0-9kK]", q.strip()) and not rut_is_valid(q):
        raise HTTPException(422, "El RUT ingresado no es válido.")
    query = select(m.Client).options(joinedload(m.Client.municipality)).order_by(m.Client.name)
    if q.strip():
        search_term = normalize_search_text(q)
        rows = [
            client for client in db.scalars(query).unique().all()
            if search_term in normalize_search_text(client.rut)
            or search_term in normalize_search_text(client.name)
            or search_term in normalize_search_text(client.email)
        ][:25]
    else:
        rows = db.scalars(query.limit(25)).unique().all()
    logger.info("operation=client_search count=%s query_length=%s", len(rows), len(q))
    return [as_client(x) for x in rows]


def normalize_search_text(value: str) -> str:
    text = unicodedata.normalize("NFKD", value)
    return "".join(character for character in text if not unicodedata.combining(character)).casefold()


def rut_is_valid(value: str) -> bool:
    normalized = value.replace(".", "").replace(" ", "").upper()
    match = re.fullmatch(r"([0-9]+)-([0-9K])", normalized)
    if not match:
        return False
    total = 0
    factor = 2
    for digit in reversed(match.group(1)):
        total += int(digit) * factor
        factor = 2 if factor == 7 else factor + 1
    result = 11 - total % 11
    verifier = "0" if result == 11 else "K" if result == 10 else str(result)
    return verifier == match.group(2)


@app.get("/clients/{client_id}")
def client_by_id(client_id: int, db: Session = Depends(get_db)) -> dict:
    item = db.scalar(select(m.Client).options(joinedload(m.Client.municipality)).where(m.Client.id == client_id))
    if not item:
        raise HTTPException(404, "No se encontró el cliente.")
    return as_client(item)


def active_purchase_for_vehicle(db: Session, vehicle_id: int, period: str) -> m.Purchase | None:
    permit = db.scalar(select(m.PermitRecord).where(m.PermitRecord.vehicle_id == vehicle_id,
        m.PermitRecord.period == period))
    if permit:
        return db.get(m.Purchase, permit.purchase_id)
    return db.scalar(select(m.Purchase).join(m.PurchaseDetail).where(
        m.PurchaseDetail.vehicle_id == vehicle_id, m.Purchase.period == period,
        m.Purchase.status.in_(["partially_paid", "paid"]),
    ).order_by(m.Purchase.id.desc()))


def serialize_vehicle(db: Session, item: m.Vehicle, period: str) -> dict:
    purchase = active_purchase_for_vehicle(db, item.id, period)
    return {"id": item.id, "clientId": item.client_id, "municipalityId": item.municipality_id,
            "municipalityName": item.municipality.name, "plate": item.plate,
            "vehicleType": item.vehicle_type, "brand": item.brand, "model": item.model,
            "year": item.year, "complete": item.complete,
            "permitStatus": purchase.status if purchase else "pending",
            "purchaseId": purchase.id if purchase else None, "period": period}


@app.get("/clients/{client_id}/vehicles")
def client_vehicles(client_id: int, period: str = DEFAULT_PERIOD, db: Session = Depends(get_db)) -> list[dict]:
    client = db.get(m.Client, client_id)
    if not client:
        raise HTTPException(404, "No se encontró el cliente.")
    rows = db.scalars(select(m.Vehicle).options(joinedload(m.Vehicle.municipality)).where(m.Vehicle.client_id == client_id).order_by(m.Vehicle.plate)).unique().all()
    logger.info("operation=vehicle_lookup client_id=%s count=%s", client_id, len(rows))
    return [serialize_vehicle(db, row, period) for row in rows]


@app.get("/vehicles/by-plate/{plate}")
def vehicle_by_plate(plate: str, period: str = DEFAULT_PERIOD, db: Session = Depends(get_db)) -> dict:
    normalized = "".join(ch for ch in plate.upper() if ch.isalnum())
    if not re.fullmatch(r"[A-Z0-9]{5,8}", normalized):
        raise HTTPException(422, "La patente debe contener entre 5 y 8 letras o números.")
    item = db.scalar(select(m.Vehicle).options(joinedload(m.Vehicle.municipality)).where(m.Vehicle.plate == normalized))
    if not item:
        raise HTTPException(404, "La patente no está registrada en la base de datos municipal.")
    vehicle = serialize_vehicle(db, item, period)
    client = db.get(m.Client, item.client_id)
    return {**vehicle, "clientName": client.name if client else "", "clientRut": client.rut if client else ""}


@app.get("/tariffs")
def tariffs(municipality_id: int | None = None, period: str | None = None, db: Session = Depends(get_db)) -> list[dict]:
    query = select(m.Tariff).order_by(m.Tariff.period, m.Tariff.vehicle_type)
    if municipality_id is not None:
        query = query.where(m.Tariff.municipality_id == municipality_id)
    if period:
        query = query.where(m.Tariff.period == period)
    return [{"id": x.id, "municipalityId": x.municipality_id, "period": x.period, "vehicleType": x.vehicle_type,
             "baseAmount": x.base_amount, "active": x.active, "updatedAt": x.updated_at} for x in db.scalars(query)]


@app.post("/admin/tariffs", dependencies=[Depends(require_admin)])
def upsert_tariff(payload: TariffWrite, db: Session = Depends(get_db)) -> dict:
    row = db.scalar(select(m.Tariff).where(m.Tariff.municipality_id == payload.municipality_id,
        m.Tariff.period == payload.period, m.Tariff.vehicle_type == payload.vehicle_type))
    if row is None:
        row = m.Tariff(**payload.model_dump())
        db.add(row)
    else:
        if row.base_amount != payload.base_amount or row.active != payload.active:
            db.add(m.TariffHistory(tariff_id=row.id, municipality_id=row.municipality_id, period=row.period,
                vehicle_type=row.vehicle_type, base_amount=row.base_amount, active=row.active))
        for key, value in payload.model_dump().items():
            setattr(row, key, value)
    db.commit()
    db.refresh(row)
    logger.info("operation=tariff_upsert id=%s period=%s", row.id, row.period)
    return {"id": row.id, "municipalityId": row.municipality_id, "period": row.period,
            "vehicleType": row.vehicle_type, "baseAmount": row.base_amount, "active": row.active}


@app.get("/tariffs/history")
def tariff_history(municipality_id: int | None = None, period: str | None = None, db: Session = Depends(get_db)) -> list[dict]:
    query = select(m.TariffHistory).order_by(m.TariffHistory.changed_at.desc())
    if municipality_id is not None:
        query = query.where(m.TariffHistory.municipality_id == municipality_id)
    if period:
        query = query.where(m.TariffHistory.period == period)
    return [{"id": x.id, "tariffId": x.tariff_id, "municipalityId": x.municipality_id, "period": x.period,
             "vehicleType": x.vehicle_type, "baseAmount": x.base_amount, "active": x.active,
             "changedAt": x.changed_at, "changedBy": x.changed_by} for x in db.scalars(query)]


@app.get("/surcharges")
def surcharges(municipality_id: int | None = None, period: str | None = None, db: Session = Depends(get_db)) -> list[dict]:
    query = select(m.Surcharge).order_by(m.Surcharge.description)
    if municipality_id is not None:
        query = query.where(m.Surcharge.municipality_id == municipality_id)
    if period:
        query = query.where(m.Surcharge.period == period)
    return [{"id": x.id, "municipalityId": x.municipality_id, "period": x.period, "description": x.description,
             "amount": float(x.amount), "isPercentage": x.is_percentage, "active": x.active,
             "validFrom": x.valid_from, "validTo": x.valid_to} for x in db.scalars(query)]


@app.post("/admin/surcharges", dependencies=[Depends(require_admin)])
def create_surcharge(payload: SurchargeWrite, db: Session = Depends(get_db)) -> dict:
    row = m.Surcharge(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    logger.info("operation=surcharge_create id=%s period=%s", row.id, row.period)
    return {"id": row.id, "municipalityId": row.municipality_id, "period": row.period,
            "description": row.description, "amount": float(row.amount), "isPercentage": row.is_percentage,
            "active": row.active, "validFrom": row.valid_from, "validTo": row.valid_to}


@app.put("/admin/surcharges/{surcharge_id}", dependencies=[Depends(require_admin)])
def update_surcharge(surcharge_id: int, payload: SurchargeWrite, db: Session = Depends(get_db)) -> dict:
    row = db.get(m.Surcharge, surcharge_id)
    if not row:
        raise HTTPException(404, "No se encontró el cargo municipal.")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    logger.info("operation=surcharge_update id=%s active=%s", row.id, row.active)
    return {"id": row.id, "municipalityId": row.municipality_id, "period": row.period,
            "description": row.description, "amount": float(row.amount), "isPercentage": row.is_percentage,
            "active": row.active, "validFrom": row.valid_from, "validTo": row.valid_to}


def money(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def to_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


@app.post("/quotes")
def create_quote(payload: QuoteRequest, db: Session = Depends(get_db)) -> dict:
    client = db.get(m.Client, payload.client_id)
    if not client:
        raise HTTPException(404, "No se encontró el cliente.")
    vehicles = db.scalars(select(m.Vehicle).options(joinedload(m.Vehicle.municipality)).where(
        m.Vehicle.id.in_(payload.vehicle_ids), m.Vehicle.client_id == payload.client_id)).unique().all()
    if len(vehicles) != len(payload.vehicle_ids):
        raise HTTPException(422, "Uno o más vehículos no pertenecen al cliente seleccionado.")
    municipality_ids = {vehicle.municipality_id for vehicle in vehicles}
    if len(municipality_ids) != 1:
        raise HTTPException(422, "La compra debe incluir vehículos de una misma municipalidad.")
    municipality_id = next(iter(municipality_ids))
    surcharge_rows = db.scalars(select(m.Surcharge).where(m.Surcharge.municipality_id == municipality_id,
        m.Surcharge.period == payload.period, m.Surcharge.active.is_(True))).all()
    now = datetime.now(timezone.utc)
    lines = []
    for vehicle in vehicles:
        if not vehicle.complete:
            raise HTTPException(422, f"El vehículo {vehicle.plate} requiere completar sus antecedentes.")
        if active_purchase_for_vehicle(db, vehicle.id, payload.period):
            raise HTTPException(409, f"El permiso {vehicle.plate} ya tiene una compra registrada para {payload.period}.")
        tariff = db.scalar(select(m.Tariff).where(m.Tariff.municipality_id == municipality_id,
            m.Tariff.period == payload.period, m.Tariff.vehicle_type == vehicle.vehicle_type, m.Tariff.active.is_(True)))
        if not tariff:
            raise HTTPException(422, f"No hay una tarifa activa para {vehicle.vehicle_type} en {payload.period}.")
        applied = []
        total = tariff.base_amount
        for charge in surcharge_rows:
            if charge.valid_from and charge.valid_from > now:
                continue
            if charge.valid_to and charge.valid_to < now:
                continue
            amount = money(Decimal(tariff.base_amount) * Decimal(str(charge.amount)) / Decimal("100")) if charge.is_percentage else money(Decimal(str(charge.amount)))
            total += amount
            applied.append({"description": charge.description, "amount": amount, "isPercentage": charge.is_percentage})
        lines.append({"vehicleId": vehicle.id, "plate": vehicle.plate, "vehicleType": vehicle.vehicle_type,
            "brand": vehicle.brand, "model": vehicle.model, "year": vehicle.year, "baseAmount": tariff.base_amount,
            "surcharges": applied, "total": total})
    quote = m.Quote(id=str(uuid.uuid4()), client_id=client.id, municipality_id=municipality_id,
        period=payload.period, lines=lines, total=sum(line["total"] for line in lines),
        expires_at=now + timedelta(minutes=15))
    db.add(quote)
    db.commit()
    logger.info("operation=quote_create quote_id=%s client_id=%s vehicle_count=%s total=%s", quote.id, client.id, len(lines), quote.total)
    return {"id": quote.id, "clientId": quote.client_id, "municipalityId": quote.municipality_id,
            "period": quote.period, "lines": quote.lines, "total": quote.total,
            "createdAt": quote.created_at, "expiresAt": quote.expires_at, "consumed": quote.consumed}


def record_payment(db: Session, installment: m.Installment, key: str) -> m.Payment:
    if installment.status != "pending":
        raise HTTPException(409, "Esta cuota ya fue pagada; se rechazó el pago duplicado.")
    installment.status = "paid"
    installment.paid_at = datetime.now(timezone.utc)
    payment = m.Payment(installment=installment, folio=f"PC-{datetime.now().year}-{uuid.uuid4().hex[:10].upper()}",
        idempotency_key=key, amount=installment.amount)
    db.add(payment)
    return payment


@app.post("/purchases")
def create_purchase(payload: PurchaseRequest, db: Session = Depends(get_db)) -> dict:
    existing = db.scalar(select(m.Purchase).where(m.Purchase.idempotency_key == payload.idempotency_key))
    if existing:
        if existing.quote_id != payload.quote_id or existing.payment_plan != payload.plan:
            raise HTTPException(409, "La clave de solicitud ya se utilizó para otra compra.")
        return serialize_purchase(purchase_detail(db, existing.id))
    quote = db.get(m.Quote, payload.quote_id)
    if not quote:
        raise HTTPException(404, "La cotización no existe.")
    if quote.consumed:
        raise HTTPException(409, "La cotización ya fue utilizada para otra compra.")
    if to_utc(quote.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(409, "La cotización venció. Solicita una nueva antes de confirmar.")
    for line in quote.lines:
        if active_purchase_for_vehicle(db, line["vehicleId"], quote.period):
            raise HTTPException(409, f"El permiso {line['plate']} ya fue comprado para este período.")
    now = datetime.now(timezone.utc)
    purchase = m.Purchase(quote_id=quote.id, idempotency_key=payload.idempotency_key,
        client_id=quote.client_id, municipality_id=quote.municipality_id, period=quote.period,
        payment_plan=payload.plan, total=quote.total, amount_paid=0, status="pending", created_at=now)
    db.add(purchase)
    db.flush()
    for line in quote.lines:
        db.add(m.PurchaseDetail(purchase_id=purchase.id, vehicle_id=line["vehicleId"], plate=line["plate"],
            vehicle_type=line["vehicleType"], brand=line["brand"], model=line["model"], year=line["year"],
            base_amount=line["baseAmount"], surcharge_snapshot=line["surcharges"], total=line["total"]))
        db.add(m.PermitRecord(vehicle_id=line["vehicleId"], purchase_id=purchase.id,
            period=quote.period, status="partially_paid"))
    amounts = [quote.total] if payload.plan == "full" else [(quote.total + 1) // 2, quote.total // 2]
    installments = [m.Installment(purchase_id=purchase.id, number=i + 1, amount=amounts[i], status="pending") for i in range(len(amounts))]
    db.add_all(installments)
    db.flush()
    payment = record_payment(db, installments[0], payload.idempotency_key[:76] + ":1")
    purchase.amount_paid = payment.amount
    purchase.status = "paid" if purchase.amount_paid == purchase.total else "partially_paid"
    db.query(m.PermitRecord).filter(m.PermitRecord.purchase_id == purchase.id).update({"status": purchase.status})
    quote.consumed = True
    db.commit()
    logger.info("operation=purchase_create purchase_id=%s client_id=%s plan=%s amount=%s", purchase.id, purchase.client_id, purchase.payment_plan, purchase.total)
    return serialize_purchase(purchase_detail(db, purchase.id))


@app.get("/purchases")
def purchases(client_id: int | None = None, db: Session = Depends(get_db)) -> list[dict]:
    query = select(m.Purchase).order_by(m.Purchase.created_at.desc())
    if client_id is not None:
        query = query.where(m.Purchase.client_id == client_id)
    items = db.scalars(query).all()
    return [serialize_purchase(purchase_detail(db, item.id)) for item in items]


@app.get("/purchases/{purchase_id}")
def get_purchase(purchase_id: int, db: Session = Depends(get_db)) -> dict:
    return serialize_purchase(purchase_detail(db, purchase_id))


@app.post("/purchases/{purchase_id}/payments")
def pay_installment(purchase_id: int, payload: PaymentRequest, db: Session = Depends(get_db)) -> dict:
    purchase = purchase_detail(db, purchase_id)
    installment = next((row for row in purchase.installments if row.id == payload.installment_id), None)
    if not installment:
        raise HTTPException(404, "La cuota no pertenece a esta compra.")
    previous = db.scalar(select(m.Payment).where(m.Payment.idempotency_key == payload.idempotency_key))
    if previous:
        if previous.installment_id != payload.installment_id or previous.installment.purchase_id != purchase.id:
            raise HTTPException(409, "La clave de solicitud ya se utilizó para otro pago.")
        return serialize_purchase(purchase_detail(db, purchase.id))
    if installment.status != "pending":
        raise HTTPException(409, "Esta cuota ya fue pagada; se rechazó el pago duplicado.")
    if payload.amount != installment.amount or payload.amount > purchase.total - purchase.amount_paid:
        raise HTTPException(422, "El importe no coincide con el saldo pendiente de la cuota.")
    payment = record_payment(db, installment, payload.idempotency_key)
    purchase.amount_paid += payment.amount
    if purchase.amount_paid > purchase.total:
        db.rollback()
        raise HTTPException(422, "El pago excede el total de la compra.")
    purchase.status = "paid" if purchase.amount_paid == purchase.total else "partially_paid"
    db.query(m.PermitRecord).filter(m.PermitRecord.purchase_id == purchase.id).update({"status": purchase.status})
    db.commit()
    logger.info("operation=payment_confirm purchase_id=%s installment=%s amount=%s", purchase_id, installment.number, payment.amount)
    return serialize_purchase(purchase_detail(db, purchase.id))


@app.get("/receipts/{payment_id}")
def receipt(payment_id: int, db: Session = Depends(get_db)) -> dict:
    payment = db.execute(select(m.Payment).options(joinedload(m.Payment.installment).joinedload(m.Installment.purchase).joinedload(m.Purchase.details)).where(m.Payment.id == payment_id)).unique().scalar_one_or_none()
    if not payment:
        raise HTTPException(404, "No se encontró el comprobante.")
    purchase = payment.installment.purchase
    client = db.get(m.Client, purchase.client_id)
    municipality = db.get(m.Municipality, purchase.municipality_id)
    return {"id": payment.id, "folio": payment.folio, "amount": payment.amount, "paidAt": payment.paid_at,
            "installmentNumber": payment.installment.number, "installmentCount": len(purchase.installments),
            "purchaseId": purchase.id, "total": purchase.total, "amountPaid": purchase.amount_paid,
            "balance": purchase.total - purchase.amount_paid, "period": purchase.period,
            "paymentPlan": purchase.payment_plan, "clientName": client.name if client else "",
            "clientRut": client.rut if client else "", "municipalityName": municipality.name if municipality else "",
            "vehicles": [{"plate": d.plate, "brand": d.brand, "model": d.model, "baseAmount": d.base_amount,
                          "surcharges": d.surcharge_snapshot, "total": d.total} for d in purchase.details]}


@app.get("/receipts/{payment_id}/pdf")
def receipt_pdf(payment_id: int, db: Session = Depends(get_db)) -> Response:
    data = receipt(payment_id, db)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle(f"Comprobante {data['folio']}")
    y = 750
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(48, y, "Municipalidad de Colbun")
    y -= 30
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(48, y, "Comprobante de pago de permiso de circulacion")
    pdf.setFont("Helvetica", 10)
    for line in [f"Folio: {data['folio']}", f"Fecha: {data['paidAt']}", f"Cliente: {data['clientName']} ({data['clientRut']})",
                 f"Periodo: {data['period']}", f"Municipalidad: {data['municipalityName']}",
                 f"Pago: cuota {data['installmentNumber']} de {data['installmentCount']}"]:
        y -= 22
        pdf.drawString(48, y, line)
    y -= 34
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(48, y, "Vehiculos incluidos")
    pdf.setFont("Helvetica", 10)
    for vehicle in data["vehicles"]:
        y -= 19
        pdf.drawString(60, y, f"{vehicle['plate']} - {vehicle['brand']} {vehicle['model']} - Base: ${vehicle['baseAmount']:,} - Total: ${vehicle['total']:,}")
        for surcharge in vehicle["surcharges"]:
            y -= 15
            pdf.drawString(78, y, f"Cargo {surcharge['description']}: ${surcharge['amount']:,}")
    y -= 32
    pdf.setFont("Helvetica-Bold", 11)
    for line in [f"Total compra: ${data['total']:,}", f"Pagado a la fecha: ${data['amountPaid']:,}",
                 f"Este pago: ${data['amount']:,}", f"Saldo: ${data['balance']:,}"]:
        y -= 22
        pdf.drawString(48, y, line)
    pdf.save()
    logger.info("operation=receipt_pdf payment_id=%s folio=%s", payment_id, data["folio"])
    return Response(content=buffer.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={data['folio']}.pdf"})
