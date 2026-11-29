import os
import secrets
import hmac
from datetime import datetime
from functools import wraps
from pathlib import Path
from time import monotonic
from threading import Lock
from flask import Flask, abort, g, jsonify, redirect, render_template, request, session
from pymongo.errors import DuplicateKeyError, PyMongoError
from werkzeug.security import check_password_hash
from aggregation import analytics
from database import db
from domain import Problem, TYPES, STAGES, choice, estimate, now, registration, text
from management import RESOURCES, listing, save

app = Flask(__name__)
key = os.getenv("SECRET_KEY")
if not key:
    local_key = Path(app.instance_path) / "session.key"
    local_key.parent.mkdir(exist_ok=True)
    if not local_key.exists():
        try:
            with local_key.open("x") as stream:
                stream.write(secrets.token_hex(32))
        except FileExistsError:
            pass
    key = local_key.read_text()
app.config.update(
    SECRET_KEY=key,
    MAX_CONTENT_LENGTH=16384,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "").lower() == "true",
)

SERVICES = [
    ("verify", "Vehicle verification", "Check a registration and view its vehicle dossier.", "car"),
    ("owner/verify", "CNIC verification", "Find the vehicles linked to your demo identity.", "identity"),
    ("plate-status", "Number plate status", "Follow your plate from application to delivery.", "plate"),
    ("tax-calculator", "Tax calculator", "Estimate your annual motor vehicle tax in PKR.", "calculator"),
]
app.jinja_env.globals.update(services=SERVICES, types=TYPES, stages=STAGES, resources=RESOURCES)
login_attempts = {}
attempt_lock = Lock()


def csrf():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


app.jinja_env.globals["csrf"] = csrf


@app.before_request
def context():
    g.user = None
    if request.endpoint != "static" and session.get("username"):
        g.user = db.users.find_one({"username": session["username"]}, {"password_hash": 0})
    if request.method in ("POST", "PUT", "DELETE"):
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf", "")
        if not session.get("csrf") or not hmac.compare_digest(sent.encode(), session["csrf"].encode()):
            raise Problem("This form expired. Refresh the page and try again.", 403)


@app.after_request
def headers(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    return response


def restricted(role):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not g.user:
                if request.path.startswith("/api/"):
                    raise Problem("Sign in to continue.", 401)
                return redirect("/login?next=" + request.path)
            if g.user["role"] != role:
                raise Problem("Your account does not have access to this service.", 403)
            return fn(*args, **kwargs)

        return wrapped

    return decorator


@app.errorhandler(Problem)
def error(exc):
    if request.path.startswith("/api/"):
        return jsonify(error=exc.message), exc.status
    return render_template("error.html", message=exc.message), exc.status


@app.errorhandler(DuplicateKeyError)
def duplicate(_):
    return error(Problem("A record with that identifier already exists.", 409))


@app.errorhandler(PyMongoError)
def database_error(exc):
    app.logger.error("Database request failed: %s", type(exc).__name__)
    return error(Problem("The registry is temporarily unavailable. Please try again.", 503))


def body():
    data = request.get_json(silent=True) if request.is_json else request.form
    if not isinstance(data, dict):
        raise Problem("Submit a form or JSON object.")
    return data


def public_vehicle(reg, category=None):
    query = {"registration_no": registration(reg), "archived_at": None}
    if category is not None:
        query["vehicle_type"] = choice({"category": category}, "category", TYPES)
    vehicle = db.vehicles.find_one(query)
    if not vehicle:
        raise Problem("No matching vehicle. Check the registration and category.", 404)
    return vehicle


def dossier(vehicle):
    tax = db.tax_records.find_one({"vehicle_id": vehicle["_id"], "tax_year": now().year})
    result = {
        k: vehicle[k]
        for k in (
            "registration_no",
            "manufacturer",
            "model",
            "color",
            "year",
            "vehicle_type",
            "engine_cc",
        )
    }
    return dict(
        result,
        registration_date=vehicle["registration_date"].date().isoformat(),
        tax_status=tax["status"] if tax else "No assessment recorded",
    )


def plate(reg):
    vehicle = public_vehicle(reg)
    record = db.number_plates.find_one(
        {"vehicle_id": vehicle["_id"]}, {"_id": 0, "vehicle_id": 0, "version": 0}
    )
    if not record:
        raise Problem("Vehicle found. No plate application has been recorded.", 404)
    return {k: v.date().isoformat() if isinstance(v, datetime) else v for k, v in record.items()}


def owned():
    return list(
        db.vehicles.find({"owner_id": g.user["owner_id"], "archived_at": None}).sort(
            "registration_no", 1
        )
    )


@app.get("/")
def home():
    return render_template("home.html")


@app.get("/api/session")
def session_info():
    return jsonify(csrf=csrf(), role=g.user["role"] if g.user else None)


@app.get("/api/vehicle/<reg>")
def vehicle_api(reg):
    return jsonify(dossier(public_vehicle(reg, request.args.get("category", ""))))


@app.get("/api/plate/<reg>")
def plate_api(reg):
    return jsonify(plate(reg))


@app.post("/api/tax/calculate")
def calculate():
    return jsonify(estimate(body()))


@app.post("/api/owner/verify")
@restricted("citizen")
def owner_api():
    if not db.owners.find_one({"_id": g.user["owner_id"], "cnic": text(body(), "cnic").upper()}):
        raise Problem("This identifier does not match your signed-in account.", 403)
    return jsonify(vehicles=[dossier(v) for v in owned()])


@app.get("/api/me/vehicles")
@restricted("citizen")
def my_vehicles():
    return jsonify(vehicles=[dossier(v) for v in owned()])


@app.get("/verify")
@app.get("/plate-status")
@app.get("/tax-calculator")
def service():
    return render_template("service.html", service=request.path[1:])


@app.get("/owner/verify")
@restricted("citizen")
def owner_page():
    return render_template("service.html", service="owner/verify")


@app.get("/login")
def login_page():
    return render_template("login.html")


@app.post("/api/login")
def login():
    data = body()
    username, password = text(data, "username").lower(), text(data, "password", 256)
    address = request.remote_addr
    with attempt_lock:
        cutoff = monotonic() - 300
        for host in list(login_attempts):
            if login_attempts[host][-1] < cutoff:
                del login_attempts[host]
        times = [t for t in login_attempts.get(address, []) if t >= cutoff]
        if len(times) >= 12:
            raise Problem("Too many attempts. Try again in five minutes.", 429)
        login_attempts[address] = times + [monotonic()]
    user = db.users.find_one({"username": username})
    if not user or not check_password_hash(user["password_hash"], password):
        raise Problem("Username or password is incorrect.", 401)
    with attempt_lock:
        login_attempts.pop(address, None)
    session.clear()
    session["username"] = username
    destination = "/admin" if user["role"] == "admin" else "/citizen"
    if data.get("next") == "/owner/verify" and user["role"] == "citizen":
        destination = "/owner/verify"
    return jsonify(destination=destination, csrf=csrf())


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(destination="/") if request.is_json else redirect("/")


@app.get("/citizen")
@restricted("citizen")
def citizen():
    fleet = owned()
    selected = next(
        (v for v in fleet if v["_id"] == request.args.get("vehicle")), fleet[0] if fleet else None
    )
    vid = selected["_id"] if selected else None
    return render_template(
        "citizen.html",
        owner=db.owners.find_one({"_id": g.user["owner_id"]}),
        fleet=fleet,
        selected=selected,
        taxes=list(db.tax_records.find({"vehicle_id": vid}).sort("tax_year", -1)),
        plate=db.number_plates.find_one({"vehicle_id": vid}),
    )


@app.get("/admin")
@restricted("admin")
def admin():
    return render_template("admin.html", metrics=analytics())


@app.get("/api/analytics")
@restricted("admin")
def analytics_api():
    return jsonify(analytics())


@app.get("/admin/<kind>")
@restricted("admin")
def manage(kind):
    if kind not in RESOURCES:
        abort(404)
    edit = None
    if request.args.get("edit"):
        edit = db[RESOURCES[kind][0]].find_one({"_id": request.args["edit"]})
        if not edit:
            raise Problem("Record not found.", 404)
    return render_template(
        "manage.html", kind=kind, edit=edit, spec=RESOURCES[kind], **listing(kind, request.args)
    )


@app.get("/api/search")
@restricted("admin")
def search():
    text(request.args, "q")
    return jsonify(listing("vehicles", request.args))


@app.route("/api/<kind>", methods=["GET", "POST"])
@app.route("/api/<kind>/<ident>", methods=["PUT", "DELETE"])
@restricted("admin")
def records(kind, ident=None):
    if kind not in RESOURCES or (request.method == "DELETE" and kind != "vehicles"):
        abort(404)
    if request.method == "GET":
        return jsonify(listing(kind, request.args))
    return jsonify(save(kind, body(), ident, request.method == "DELETE")), 200 if ident else 201


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", 5000)))
