"""Measure a registration lookup on an isolated copy; leave the registry indexes intact."""

import json
from pathlib import Path
from uuid import uuid4
from database import db


def measure():
    scratch = db.client["svmvs_benchmark_" + uuid4().hex]
    try:
        docs = list(db.vehicles.find({"archived_at": None}))
        if not docs:
            raise SystemExit("Seed the registry before running the comparison.")
        scratch.vehicles.insert_many(docs)
        query = {"registration_no": docs[0]["registration_no"]}
        report = {
            "mongodb_version": db.client.server_info()["version"],
            "records": len(docs),
            "query": query,
        }
        for phase in ("before", "after"):
            if phase == "after":
                scratch.vehicles.create_index("registration_no", unique=True)
            result = scratch.command(
                "explain", {"find": "vehicles", "filter": query}, verbosity="executionStats"
            )
            stats = result["executionStats"]
            report[phase] = {
                key: stats[key]
                for key in ("nReturned", "totalDocsExamined", "totalKeysExamined", "executionTimeMillis")
            }
            report[phase]["winningPlan"] = result["queryPlanner"]["winningPlan"]
        dest = Path("docs/index-evidence.json")
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(
            dest,
            report["before"]["totalDocsExamined"],
            "->",
            report["after"]["totalDocsExamined"],
            "documents examined",
        )
    finally:
        db.client.drop_database(scratch.name)


if __name__ == "__main__":
    measure()
