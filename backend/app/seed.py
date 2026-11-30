from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import Client, Municipality, Surcharge, Tariff, Vehicle


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        colbun = db.scalar(select(Municipality).where(Municipality.name == "Municipalidad de Colbún"))
        if not colbun:
            colbun = Municipality(name="Municipalidad de Colbún", address="Adolfo Novoa 419, Colbún")
            db.add(colbun)
            db.flush()
        linares = db.scalar(select(Municipality).where(Municipality.name == "Municipalidad de Linares"))
        if not linares:
            linares = Municipality(name="Municipalidad de Linares", address="Linares, Región del Maule")
            db.add(linares)
            db.flush()
        clients = [
            ("11.111.111-1", "María Elena Ruiz", "maria.demo@example.test"),
            ("22.222.222-2", "Javier Soto", "javier.demo@example.test"),
        ]
        for rut, name, email in clients:
            client = db.scalar(select(Client).where(Client.rut == rut))
            if not client:
                client = Client(rut=rut, name=name, email=email, municipality_id=colbun.id)
                db.add(client)
                db.flush()
            fleet = [("ABCD12", "Sedan", "Toyota", "Corolla", 2021), ("LMNO34", "SUV", "Kia", "Sportage", 2023),
                     ("PQRS56", "Pickup", "Ford", "Ranger", 2022)] if rut.startswith("11") else [("EFGH78", "Sedan", "Hyundai", "Accent", 2019)]
            for plate, kind, brand, model, year in fleet:
                if not db.scalar(select(Vehicle).where(Vehicle.plate == plate)):
                    db.add(Vehicle(client_id=client.id, municipality_id=colbun.id, plate=plate,
                                   vehicle_type=kind, brand=brand, model=model, year=year, complete=True))
        for municipality in (colbun, linares):
            for period, kind, amount in [("2026", "Sedan", 42000), ("2026", "SUV", 47000), ("2026", "Pickup", 52000)]:
                row = db.scalar(select(Tariff).where(Tariff.municipality_id == municipality.id,
                    Tariff.period == period, Tariff.vehicle_type == kind))
                if not row:
                    db.add(Tariff(municipality_id=municipality.id, period=period, vehicle_type=kind, base_amount=amount, active=True))
            if not db.scalar(select(Surcharge).where(Surcharge.municipality_id == municipality.id,
                Surcharge.period == "2026", Surcharge.description == "Aporte de gestión")):
                db.add(Surcharge(municipality_id=municipality.id, period="2026", description="Aporte de gestión", amount=1500, active=True))
            if not db.scalar(select(Surcharge).where(Surcharge.municipality_id == municipality.id,
                Surcharge.period == "2026", Surcharge.description == "Recargo de prueba inactivo")):
                db.add(Surcharge(municipality_id=municipality.id, period="2026", description="Recargo de prueba inactivo", amount=3000, active=False))
        db.commit()
    print("Datos de demostración cargados de forma idempotente.")


if __name__ == "__main__":
    seed()
