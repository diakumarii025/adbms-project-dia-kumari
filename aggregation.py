from database import db
from domain import STAGES


def join(collection, local, foreign, alias):
    return {"$lookup": {"from": collection, "localField": local, "foreignField": foreign, "as": alias}}


def counts(field):
    return [{"$group": {"_id": "$" + field, "count": {"$sum": 1}}}, {"$sort": {"count": -1, "_id": 1}}]


def analytics(database=db):
    active = [{"$match": {"archived_at": None}}]
    linked = [
        join("vehicles", "vehicle_id", "_id", "vehicle"),
        {"$unwind": "$vehicle"},
        {"$match": {"vehicle.archived_at": None}},
    ]
    fleet = list(database.vehicles.aggregate(active + counts("vehicle_type")))
    brands = list(database.vehicles.aggregate(active + counts("manufacturer") + [{"$limit": 8}]))
    cities = list(
        database.vehicles.aggregate(
            active
            + [join("owners", "owner_id", "_id", "owner"), {"$unwind": "$owner"}]
            + counts("owner.city")
        )
    )
    plate_counts = {
        r["_id"]: r["count"] for r in database.number_plates.aggregate(linked + counts("status"))
    }
    collected = next(
        database.tax_records.aggregate(
            linked + [{"$group": {"_id": None, "amount": {"$sum": "$paid_amount"}}}]
        ),
        {},
    )
    debts = list(
        database.tax_records.aggregate(
            [{"$match": {"status": {"$in": ["Partial", "Unpaid"]}}}]
            + linked
            + [
                {
                    "$group": {
                        "_id": "$vehicle.registration_no",
                        "balance": {"$sum": {"$subtract": ["$tax_amount", "$paid_amount"]}},
                    }
                },
                {"$sort": {"balance": -1, "_id": 1}},
            ]
        )
    )
    return dict(
        fleet=fleet,
        brands=brands,
        cities=cities,
        plates=[{"_id": s, "count": plate_counts.get(s, 0)} for s in STAGES],
        vehicles=sum(r["count"] for r in fleet),
        collected=collected.get("amount", 0),
        outstanding=sum(r["balance"] for r in debts),
        debtors=len(debts),
        top_debts=debts[:10],
    )
