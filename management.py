from uuid import uuid4
import re
from database import db
from domain import Problem, STAGES, TYPES, choice, date_value, integer, now, registration, text

# Field definitions drive both create and edit forms. Linked keys stay immutable on edit.
RESOURCES = {
    "vehicles": (
        "vehicles",
        [
            "registration_no",
            "owner_id",
            "manufacturer",
            "model",
            "vehicle_type",
            "engine_cc",
            "year",
            "color",
            "registration_date",
        ],
        ["registration_no", "manufacturer", "model", "owner_id"],
    ),
    "owners": ("owners", ["name", "cnic", "city", "area"], ["_id", "name", "cnic", "city"]),
    "plates": (
        "number_plates",
        ["vehicle_id", "status", "application_date", "delivery_date"],
        ["vehicle_id", "plate_number", "status", "application_date"],
    ),
    "tax-records": (
        "tax_records",
        ["vehicle_id", "tax_year", "tax_amount", "paid_amount"],
        ["vehicle_id", "tax_year", "tax_amount", "paid_amount", "status"],
    ),
}


def listing(kind, args):
    coll, _, _ = RESOURCES[kind]
    page = integer({"page": args.get("page", 1)}, "page", 1, 100000)
    query = {"archived_at": None} if kind == "vehicles" else {}
    if args.get("q"):
        q = text(args, "q")
        if kind == "vehicles":
            if re.fullmatch(r"[A-Za-z]+-\d+", q):
                query["registration_no"] = registration(q)
            else:
                query["$text"] = {"$search": q}
        else:
            fields = set(RESOURCES[kind][2]) | {"_id"}
            query["$or"] = [{f: q} for f in fields if f not in ("tax_year", "tax_amount", "paid_amount")]
    total = db[coll].count_documents(query)
    rows = list(db[coll].find(query).sort("_id", 1).skip((page - 1) * 20).limit(20))
    return dict(rows=rows, total=total, page=page)


def save(kind, data, ident=None, archive=False):
    collection = db[RESOURCES[kind][0]]
    old = collection.find_one({"_id": ident}) if ident else {}
    if ident and (not old or old.get("archived_at")):
        raise Problem("Record unavailable.", 404)
    if archive:
        fields = {"archived_at": now()}
    elif kind == "owners":
        cnic = text(data, "cnic").upper()
        if not re.fullmatch(r"DEMO-CNIC-\d{3,8}", cnic):
            raise Problem("Use a dummy CNIC such as DEMO-CNIC-501.")
        fields = dict(
            name=text(data, "name"),
            cnic=cnic,
            city=text(data, "city"),
            address={"area": text(data, "area"), "province": "Sindh"},
        )
    elif kind == "vehicles":
        owner = text(data, "owner_id")
        if not db.owners.find_one({"_id": owner}):
            raise Problem("Owner ID does not exist. Select an ID from Owners.")
        reg = registration(data.get("registration_no"))
        if old and reg != old["registration_no"]:
            raise Problem("Registration numbers cannot be changed.")
        fields = dict(
            registration_no=reg,
            owner_id=owner,
            manufacturer=text(data, "manufacturer"),
            model=text(data, "model"),
            color=text(data, "color"),
            year=integer(data, "year", 1886, now().year + 1),
            vehicle_type=choice(data, "vehicle_type", TYPES),
            engine_cc=integer(data, "engine_cc", 1, 30000),
            registration_date=date_value(data, "registration_date"),
        )
    else:
        vid = text(data, "vehicle_id")
        if old and vid != old["vehicle_id"]:
            raise Problem("Linked vehicle cannot be changed.")
        vehicle = db.vehicles.find_one({"_id": vid, "archived_at": None})
        if not vehicle:
            raise Problem("Enter an active vehicle ID from Vehicles.")
        if kind == "plates":
            stage = choice(data, "status", STAGES)
            if old and STAGES.index(stage) < STAGES.index(old["status"]):
                raise Problem("Plate status cannot move backwards.")
            applied = date_value(data, "application_date")
            delivered = date_value(data, "delivery_date") if stage == "Delivered" else None
            if delivered and delivered < applied:
                raise Problem("Delivery cannot precede the application.")
            fields = dict(
                vehicle_id=vid,
                plate_number=vehicle["registration_no"],
                status=stage,
                application_date=applied,
                delivery_date=delivered,
            )
        else:
            amount = integer(data, "tax_amount", 1, 999999999)
            paid = integer(data, "paid_amount", 0, amount)
            fields = dict(
                vehicle_id=vid,
                tax_year=integer(data, "tax_year", 1900, now().year + 1),
                tax_amount=amount,
                paid_amount=paid,
                status="Paid" if paid == amount else "Partial" if paid else "Unpaid",
            )
    if ident:
        version = integer(data, "version", 1, 999999999)
        result = collection.update_one(
            {"_id": ident, "version": version}, {"$set": fields, "$inc": {"version": 1}}
        )
        if not result.matched_count:
            raise Problem("Record changed. Reload before editing again.", 409)
    else:
        ident = uuid4().hex[:16]
        collection.insert_one(dict(fields, _id=ident, version=1))
    return collection.find_one({"_id": ident})
