"""Insert missing synthetic fixtures. Re-running preserves operator edits."""

import os
import secrets
from datetime import datetime, timedelta
from pymongo import UpdateOne
from werkzeug.security import generate_password_hash
from database import db, initialize
from domain import STAGES, TYPES, now


def insert_missing(collection, rows):
    operations = [
        UpdateOne({"_id": row["_id"]}, {"$setOnInsert": dict(row, version=1)}, upsert=True)
        for row in rows
    ]
    collection.bulk_write(operations, ordered=False)


def seed():
    initialize()
    year = now().year
    cities = ["Karachi", "Hyderabad", "Sukkur", "Larkana", "Mirpurkhas"]
    owners = [
        dict(
            _id=f"O{i:03}",
            cnic=f"DEMO-CNIC-{i:03}",
            name=f"Demo Citizen {i:03}",
            city=cities[(i - 1) % 5],
            address={"area": f"Sector {i % 12 + 1}", "province": "Sindh"},
        )
        for i in range(1, 502)
    ]
    insert_missing(db.owners, owners)
    vehicles, plates, taxes = [], [], []
    catalog = [
        ("Toyota", "Corolla", 1300),
        ("Yamaha", "YBR", 125),
        ("Hino", "Dutro", 4000),
        ("Toyota", "Coaster", 4200),
        ("Suzuki", "Cultus", 1000),
    ]
    for i in range(2000):
        make, model, cc = catalog[i % 5]
        vehicle_id, reg = f"V{i+1:04}", f"DEMO-{123+i}"
        registered = datetime(year - 3, i % 12 + 1, i % 28 + 1)
        vehicles.append(
            dict(
                _id=vehicle_id,
                owner_id=owners[i % 500]["_id"],
                registration_no=reg,
                manufacturer=make,
                model=model,
                engine_cc=cc,
                color=["Pearl white", "Graphite", "Silver"][i % 3],
                year=year - 4,
                vehicle_type=TYPES[(i % 5) % 4],
                registration_date=registered,
            )
        )
        if i % 17 != 16:
            stage = STAGES[(i + 2) % 4]
            plates.append(
                dict(
                    _id=f"P{i}",
                    vehicle_id=vehicle_id,
                    plate_number=reg,
                    status=stage,
                    application_date=registered,
                    delivery_date=registered + timedelta(days=12) if stage == "Delivered" else None,
                )
            )
        for tax_year in range(year - 1, year + 1):
            if i % 13 == 12 and tax_year == year:
                continue
            paid = [3000, 1000, 0][i % 3]
            taxes.append(
                dict(
                    _id=f"T{i}-{tax_year}",
                    vehicle_id=vehicle_id,
                    tax_year=tax_year,
                    tax_amount=3000,
                    paid_amount=paid,
                    status=["Paid", "Partial", "Unpaid"][i % 3],
                )
            )
    for collection, rows in [
        (db.vehicles, vehicles),
        (db.number_plates, plates),
        (db.tax_records, taxes),
    ]:
        insert_missing(collection, rows)
    for username, owner in [("citizen", "O001"), ("citizen2", "O002"), ("admin", None)]:
        if db.users.find_one({"username": username}):
            continue
        password = "SindhDemo123!" if owner else os.getenv("ADMIN_PASSWORD") or secrets.token_urlsafe(18)
        db.users.insert_one(
            dict(
                username=username,
                owner_id=owner,
                role="citizen" if owner else "admin",
                password_hash=generate_password_hash(password),
            )
        )
        if not owner and not os.getenv("ADMIN_PASSWORD"):
            print("Private initial admin password:", password)
    print("Seed complete:", db.vehicles.count_documents({}), "vehicles.")


if __name__ == "__main__":
    seed()
