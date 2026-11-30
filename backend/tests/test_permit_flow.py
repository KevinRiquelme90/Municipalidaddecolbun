import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import Base, get_db
from app.main import app
from app.models import Client, Municipality, Surcharge, Tariff, Vehicle


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    with TestingSession() as db:
        municipality = Municipality(name="Colbún test", address="Colbún")
        db.add(municipality)
        db.flush()
        maria = Client(rut="11.111.111-1", name="María Test", email="maria@example.test", municipality_id=municipality.id)
        otro = Client(rut="22.222.222-2", name="Javier Test", email="javier@example.test", municipality_id=municipality.id)
        db.add_all([maria, otro])
        db.flush()
        db.add_all([
            Vehicle(client_id=maria.id, municipality_id=municipality.id, plate="TEST01", vehicle_type="Sedan", brand="Toyota", model="Yaris", year=2020, complete=True),
            Vehicle(client_id=maria.id, municipality_id=municipality.id, plate="TEST02", vehicle_type="SUV", brand="Kia", model="Rio", year=2021, complete=True),
            Vehicle(client_id=maria.id, municipality_id=municipality.id, plate="TEST03", vehicle_type="Pickup", brand="Ford", model="Ranger", year=2022, complete=True),
            Vehicle(client_id=otro.id, municipality_id=municipality.id, plate="TEST04", vehicle_type="Sedan", brand="Hyundai", model="i10", year=2019, complete=True),
        ])
        db.add_all([
            Tariff(municipality_id=municipality.id, period="2026", vehicle_type="Sedan", base_amount=10001, active=True),
            Tariff(municipality_id=municipality.id, period="2026", vehicle_type="SUV", base_amount=10000, active=True),
            Tariff(municipality_id=municipality.id, period="2026", vehicle_type="Pickup", base_amount=25000, active=True),
        ])
        db.add(Surcharge(municipality_id=municipality.id, period="2026", description="Cargo inactivo", amount=3000, is_percentage=False, active=False))
        db.commit()
        municipality_id, maria_id = municipality.id, maria.id

    def override_get_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr("app.main.engine", engine)
    os.environ["ADMIN_API_KEY"] = "test-admin-key"
    with TestClient(app) as test_client:
        test_client.test_municipality_id = municipality_id
        test_client.test_client_id = maria_id
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def make_quote(client: TestClient, vehicle_ids: list[int]):
    response = client.post("/quotes", json={"client_id": client.test_client_id, "vehicle_ids": vehicle_ids, "period": "2026"})
    assert response.status_code == 200, response.text
    return response.json()


def test_clients_vehicles_and_quote_use_database(client: TestClient):
    clients = client.get("/clients?q=María").json()
    assert len(clients) == 1
    clients_without_accent = client.get("/clients?q=Maria").json()
    assert len(clients_without_accent) == 1
    assert clients_without_accent[0]["name"] == "María Test"
    vehicles = client.get(f"/clients/{client.test_client_id}/vehicles?period=2026").json()
    assert len(vehicles) == 3
    quote = make_quote(client, [vehicles[0]["id"], vehicles[1]["id"]])
    assert len(quote["lines"]) == 2
    assert quote["total"] == sum(line["baseAmount"] for line in quote["lines"])
    assert all(not line["surcharges"] for line in quote["lines"])


def test_two_installments_split_odd_total_and_block_duplicates(client: TestClient):
    vehicles = client.get(f"/clients/{client.test_client_id}/vehicles?period=2026").json()
    quote = make_quote(client, [vehicles[0]["id"], vehicles[1]["id"]])
    created = client.post("/purchases", json={"quote_id": quote["id"], "plan": "two_installments", "idempotency_key": "odd-total-purchase-01"})
    assert created.status_code == 200, created.text
    purchase = created.json()
    assert purchase["total"] == 20001
    assert [item["amount"] for item in purchase["installments"]] == [10001, 10000]
    assert purchase["installments"][0]["status"] == "paid"
    assert purchase["installments"][1]["status"] == "pending"
    second = purchase["installments"][1]
    wrong = client.post(f"/purchases/{purchase['id']}/payments", json={"installment_id": second["id"], "amount": 9999, "idempotency_key": "wrong-amount-key-001"})
    assert wrong.status_code == 422
    paid = client.post(f"/purchases/{purchase['id']}/payments", json={"installment_id": second["id"], "amount": 10000, "idempotency_key": "second-payment-key-001"})
    assert paid.status_code == 200
    assert paid.json()["status"] == "paid"
    assert paid.json()["balance"] == 0
    duplicate = client.post(f"/purchases/{purchase['id']}/payments", json={"installment_id": second["id"], "amount": 10000, "idempotency_key": "duplicate-payment-key-001"})
    assert duplicate.status_code == 409


def test_full_payment_receipt_and_pdf_are_persisted(client: TestClient):
    vehicles = client.get(f"/clients/{client.test_client_id}/vehicles?period=2026").json()
    quote = make_quote(client, [vehicles[2]["id"]])
    created = client.post("/purchases", json={"quote_id": quote["id"], "plan": "full", "idempotency_key": "full-purchase-key-001"})
    assert created.status_code == 200
    purchase = created.json()
    assert purchase["status"] == "paid"
    payment_id = purchase["installments"][0]["payment"]["id"]
    receipt = client.get(f"/receipts/{payment_id}")
    assert receipt.status_code == 200
    assert receipt.json()["total"] == purchase["total"]
    assert receipt.json()["vehicles"][0]["plate"] == "TEST03"
    pdf = client.get(f"/receipts/{payment_id}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_quote_rejects_vehicle_owned_by_another_client_and_duplicate_permit(client: TestClient):
    other = client.get("/clients?q=Javier").json()[0]
    maria_vehicles = client.get(f"/clients/{client.test_client_id}/vehicles?period=2026").json()
    wrong_owner = client.post("/quotes", json={"client_id": other["id"], "vehicle_ids": [maria_vehicles[0]["id"]], "period": "2026"})
    assert wrong_owner.status_code == 422
    quote = make_quote(client, [maria_vehicles[0]["id"]])
    purchase = client.post("/purchases", json={"quote_id": quote["id"], "plan": "full", "idempotency_key": "permit-first-buy-001"})
    assert purchase.status_code == 200
    duplicate_quote = client.post("/quotes", json={"client_id": client.test_client_id, "vehicle_ids": [maria_vehicles[0]["id"]], "period": "2026"})
    assert duplicate_quote.status_code == 409


def test_admin_key_required_and_tariff_change_affects_future_quotes(client: TestClient):
    denied = client.post("/admin/tariffs", json={"municipality_id": client.test_municipality_id, "period": "2026", "vehicle_type": "Sedan", "base_amount": 15000})
    assert denied.status_code == 403
    accepted = client.post("/admin/tariffs", headers={"X-Admin-Key": "test-admin-key"}, json={"municipality_id": client.test_municipality_id, "period": "2026", "vehicle_type": "Sedan", "base_amount": 15000, "active": True})
    assert accepted.status_code == 200
    vehicles = client.get(f"/clients/{client.test_client_id}/vehicles?period=2026").json()
    quote = make_quote(client, [vehicles[0]["id"]])
    assert quote["lines"][0]["baseAmount"] == 15000
    history = client.get(f"/tariffs/history?municipality_id={client.test_municipality_id}&period=2026")
    assert history.status_code == 200
    assert any(row["baseAmount"] == 10001 for row in history.json())


def test_alembic_initial_migration_creates_relational_schema(tmp_path, monkeypatch):
    database = tmp_path / "migration.sqlite"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database.as_posix()}")
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    command.upgrade(config, "head")
    from sqlalchemy import create_engine, inspect
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    tables = set(inspect(engine).get_table_names())
    assert {"municipalities", "clients", "vehicles", "tariffs", "tariff_history", "purchases", "purchase_details", "permit_records", "installments", "payments"} <= tables
    engine.dispose()
