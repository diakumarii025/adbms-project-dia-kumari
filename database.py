import os
from dotenv import load_dotenv
from pymongo import MongoClient
from domain import STAGES, TYPES

load_dotenv()
client = MongoClient(os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=3000)
db = client[os.getenv("DATABASE_NAME", "vehicle_management_system")]


def initialize(database=db):
    string = {"bsonType": "string", "minLength": 1}
    positive = {"bsonType": "int", "minimum": 1}
    schemas = {
        "owners": dict(name=string, cnic=string, city=string, address={"bsonType": "object"}),
        "vehicles": dict(
            owner_id=string,
            registration_no=string,
            manufacturer=string,
            model=string,
            color=string,
            year=positive,
            vehicle_type={"enum": TYPES},
            engine_cc=positive,
            registration_date={"bsonType": "date"},
        ),
        "number_plates": dict(
            vehicle_id=string,
            plate_number=string,
            status={"enum": STAGES},
            application_date={"bsonType": "date"},
        ),
        "tax_records": dict(
            vehicle_id=string,
            tax_year=positive,
            tax_amount=positive,
            paid_amount={"bsonType": "int", "minimum": 0},
            status={"enum": ["Unpaid", "Partial", "Paid"]},
        ),
        "users": dict(username=string, password_hash=string, role={"enum": ["citizen", "admin"]}),
    }
    existing = database.list_collection_names()
    for name, fields in schemas.items():
        validator = {
            "$jsonSchema": {"bsonType": "object", "required": list(fields), "properties": fields}
        }
        if name not in existing:
            database.create_collection(name, validator=validator)
        else:
            database.command("collMod", name, validator=validator)
    for collection, key in [
        ("owners", "cnic"),
        ("vehicles", "registration_no"),
        ("users", "username"),
        ("number_plates", "vehicle_id"),
        ("tax_records", [("vehicle_id", 1), ("tax_year", 1)]),
    ]:
        database[collection].create_index(key, unique=True)
    database.vehicles.create_index("owner_id")
    database.vehicles.create_index([(key, "text") for key in ("manufacturer", "model", "color")])
