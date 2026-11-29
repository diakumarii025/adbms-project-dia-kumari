import unittest
from uuid import uuid4
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from app import app
from database import db, initialize
from aggregation import analytics
from domain import Problem, estimate, now


class TaxTest(unittest.TestCase):
    def test_private_boundaries(self):
        for cc, rate in [
            (1, 1500),
            (1000, 1500),
            (1001, 3000),
            (1300, 3000),
            (1301, 5000),
            (1600, 5000),
            (1601, 8000),
            (2000, 8000),
            (2001, 15000),
        ]:
            with self.subTest(cc=cc):
                result = estimate(
                    dict(category="Four Wheeler", tax_category="Annual token tax", engine_cc=cc, years=2)
                )
                self.assertEqual(result["total"], rate * 2)

    def test_other_categories_and_invalid_inputs(self):
        data = dict(category="Motorcycle", tax_category="Annual token tax", engine_cc=125, years=1)
        for category, cc, rate in [
            ("Motorcycle", 125, 500),
            ("Motorcycle", 126, 1000),
            ("Commercial Goods", 3000, 10000),
            ("Public Transport", 3000, 8000),
        ]:
            self.assertEqual(estimate(dict(data, category=category, engine_cc=cc))["total"], rate)
        for bad in [
            dict(years=1.5),
            dict(years=0),
            dict(engine_cc=-1),
            dict(engine_cc=0),
            dict(category="Other"),
        ]:
            with self.assertRaises(Problem):
                estimate(dict(data, **bad))


class RegistryTest(unittest.TestCase):
    def setUp(self):
        self.db = db.client["svmvs_test_" + uuid4().hex]
        self.addCleanup(db.client.drop_database, self.db.name)
        initialize(self.db)
        for target in ["app.db", "management.db"]:
            p = patch(target, self.db)
            p.start()
            self.addCleanup(p.stop)
        self.client = app.test_client()
        for i in (1, 2):
            self.db.owners.insert_one(
                dict(
                    _id=f"O{i}",
                    name=f"Demo {i}",
                    cnic=f"DEMO-CNIC-00{i}",
                    city="Sukkur",
                    address={"province": "Sindh", "area": "Sector 1"},
                    version=1,
                )
            )
        for username, role, owner in [
            ("a", "citizen", "O1"),
            ("b", "citizen", "O2"),
            ("admin", "admin", None),
        ]:
            self.db.users.insert_one(
                dict(
                    username=username,
                    role=role,
                    owner_id=owner,
                    password_hash=generate_password_hash("testing"),
                )
            )
        self.vehicle = dict(
            owner_id="O1",
            registration_no="TEST-1",
            manufacturer="Toyota",
            model="Corolla",
            color="White",
            year=2022,
            engine_cc=1300,
            vehicle_type="Four Wheeler",
            registration_date="2022-01-01",
        )

    def call(self, method, path, data):
        csrf = self.client.get("/api/session").json["csrf"]
        return self.client.open(path, method=method, json=data, headers={"X-CSRF-Token": csrf})

    def login(self, username):
        self.assertEqual(
            self.call(
                "POST", "/api/login", dict(username=username, password="testing", role="admin")
            ).status_code,
            200,
        )

    def test_identity_and_privacy(self):
        self.assertEqual(self.client.get("/api/me/vehicles").status_code, 401)
        self.assertEqual(self.client.post("/api/login", json={}).status_code, 403)
        self.login("admin")
        self.call("POST", "/api/vehicles", self.vehicle)
        self.login("a")
        result = self.call("POST", "/api/owner/verify", {"cnic": "DEMO-CNIC-001"}).json
        self.assertEqual(len(result["vehicles"]), 1)
        self.assertEqual(self.client.get("/admin").status_code, 403)
        self.assertEqual(self.client.get("/api/analytics").status_code, 403)
        denied = self.call("POST", "/api/owner/verify", {"cnic": "DEMO-CNIC-002"})
        unknown = self.call("POST", "/api/owner/verify", {"cnic": "DEMO-CNIC-999"})
        self.assertEqual((denied.status_code, denied.json), (unknown.status_code, unknown.json))
        self.login("b")
        self.assertEqual(self.client.get("/api/me/vehicles").json["vehicles"], [])
        self.call("POST", "/api/logout", {})
        self.assertEqual(self.client.get("/citizen").status_code, 302)
        record = self.client.get("/api/vehicle/test-1?category=Four+Wheeler").json
        self.assertEqual(record["tax_status"], "No assessment recorded")
        self.assertFalse({"_id", "owner_id", "cnic", "name", "address"} & record.keys())
        self.assertEqual(self.client.get("/api/vehicle/TEST-1?category=Motorcycle").status_code, 404)
        self.assertIn("No plate application", self.client.get("/api/plate/TEST-1").json["error"])

    def test_management_and_accounting(self):
        self.login("admin")
        vehicle = self.call("POST", "/api/vehicles", self.vehicle).json
        key = vehicle["_id"]
        self.assertEqual(self.call("POST", "/api/vehicles", self.vehicle).status_code, 409)
        self.assertEqual(self.client.get("/api/search?q=Corolla").json["total"], 1)
        self.assertEqual(
            self.call(
                "PUT", f"/api/vehicles/{key}", dict(self.vehicle, color="Red", version=1)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.call("PUT", f"/api/vehicles/{key}", dict(self.vehicle, version=1)).status_code, 409
        )
        application = dict(vehicle_id=key, status="Pending", application_date="2022-01-01")
        plate = self.call("POST", "/api/plates", application).json
        self.call("PUT", "/api/plates/" + plate["_id"], dict(application, status="Ready", version=1))
        self.assertEqual(self.client.get("/api/plate/TEST-1").json["status"], "Ready")
        for year, paid in [(now().year, 3000), (now().year - 1, 0)]:
            self.assertEqual(
                self.call(
                    "POST",
                    "/api/tax-records",
                    dict(vehicle_id=key, tax_year=year, tax_amount=5000, paid_amount=paid),
                ).status_code,
                201,
            )
        totals = analytics(self.db)
        self.assertEqual(
            (totals["collected"], totals["outstanding"], totals["debtors"]), (3000, 7000, 1)
        )
        self.assertEqual(totals["cities"], [{"_id": "Sukkur", "count": 1}])
        self.assertEqual(self.call("DELETE", f"/api/vehicles/{key}", {"version": 2}).status_code, 200)
        self.assertEqual(analytics(self.db)["collected"], 0)
        self.assertEqual(self.client.get("/api/plate/TEST-1").status_code, 404)
        self.assertEqual(self.db.tax_records.count_documents({"vehicle_id": key}), 2)
        self.assertEqual(self.call("POST", "/api/plates", application).status_code, 400)
