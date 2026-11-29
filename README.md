# Sindh Vehicle Management & Verification System

A Flask, PyMongo and MongoDB academic portal with four citizen services, owner-scoped accounts and an administrative registry. The eight primary screens use the supplied Stitch layouts as Jinja templates in `templates/stitch/`, with locally compiled Tailwind utilities, local fonts, Material Symbols and the supplied imagery. The record-management forms use Bootstrap. All vehicle and identity records are synthetic; a reference smart card or catalog photograph is illustrative.

![Portal overview](docs/screenshots/home.png)

## Try the provisioned Windows demo

Open **http://127.0.0.1:8077/** on this computer. To restart the local demo, run `.\start-local.ps1` in PowerShell from this folder. The provisioned MongoDB uses loopback port 27018 and retains records in the ignored `instance/mongodb/` directory. Its portable runtimes are under `%LOCALAPPDATA%\Temp\opencode`; if that cache is cleared, use the standard installation instructions below.

| Task | Demo values |
|---|---|
| Public registration or plate lookup | `DEMO-123`, Four Wheeler |
| Tax estimate | Four Wheeler, 1,300 cc, two years → PKR 6,000 |
| Citizen login | `citizen` / `SindhDemo123!`, CNIC `DEMO-CNIC-001` |
| Second citizen | `citizen2` / `SindhDemo123!`, CNIC `DEMO-CNIC-002` |
| Administrator | `admin`; private password is `ADMIN_PASSWORD` in this installation’s ignored `.env` |

## Install on another computer

Use Python 3.11+ and MongoDB Community 7+ or Atlas. From the repository root, on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `MONGO_URI`, `DATABASE_NAME`, `SECRET_KEY` and a private `ADMIN_PASSWORD` in `.env`. Generate a session secret with `python -c "import secrets; print(secrets.token_hex(32))"`. Start your MongoDB service, then:

```powershell
.\.venv\Scripts\python seed_data.py
.\.venv\Scripts\python -m waitress --listen=127.0.0.1:8077 app:app
```

On Linux/macOS, use `python3 -m venv .venv`, `.venv/bin/python` and `cp` instead. `seed_data.py` creates validators/indexes and inserts missing fixtures: 2,000 vehicles, 501 owners, related plates, two assessment years and three accounts. Rerunning it preserves admin edits and existing password hashes. If the initial admin password is omitted, the seed command prints a generated password once. Application startup never seeds or resets data.

## How it works

- **Public:** registration + category lookup returns a fixed list of public fields; plate tracker shows application and delivery dates where recorded; the calculator estimates demo annual tax without writing a payment.
- **Citizen:** the database-linked session owner determines access. An input CNIC alone cannot reveal any vehicle. The dashboard lets a citizen select a vehicle and inspect its tax history and plate status.
- **Admin:** use the register tabs to add/edit owners, vehicles, plates and tax assessments. Copy owner and vehicle IDs from the corresponding list. Vehicle search accepts a registration or MongoDB text search over make, model and color. Archiving removes a vehicle from public results and operational totals but retains its history. Edits check a record version.
- **Analytics:** dashboard totals cover active vehicles across all assessment years; partial payments count toward collected tax. A debtor with two unpaid years counts once. All six pipelines are in `aggregation.py`.
- **JSON clients:** start a cookie-preserving session with `GET /api/session`; send the returned `csrf` as `X-CSRF-Token` for POST, PUT and DELETE, including login. Login rotates the token. See [the endpoint table](DEVELOPMENT_PLAN.md#service-contracts).

## Test and reproduce the evidence

```console
python -m unittest discover -s tests -v
python indexing.py
```

Use a local MongoDB account allowed to create/drop scratch databases for these commands. Tests and benchmarking create uniquely named disposable databases; neither removes application data. The benchmark copies the active fleet and saves the winning plans and execution statistics to `docs/index-evidence.json`.

| Submission artifact | Location |
|---|---|
| Development plan and marking criteria | [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) |
| Schema, design rationale, functional results and viva notes | [Project report](docs/REPORT.md) |
| MongoDB before/after measurements | [Index evidence](docs/index-evidence.json) |
| Initial dashboard pipeline results | [Aggregation evidence](docs/aggregation-evidence.json) |
| Schema diagram | [Five collections and relationships](docs/schema.png) |
| Eight implemented screens and mobile view | [Screenshots](docs/screenshots/) |
| Presentation | [PowerPoint deck](docs/presentation.pptx) |

## Public deployment

The current deployment is local. For public submission, publish this repo to your GitHub account and create a Render Python web service with build `pip install -r requirements.txt` and start `gunicorn app:app`. Set `MONGO_URI` to Atlas, `DATABASE_NAME=vehicle_management_system`, a persistent `SECRET_KEY`, and `COOKIE_SECURE=true`. Allow the host’s outbound IPs in Atlas and configure a least-privilege application account. Run the seed command once against Atlas with a setup account allowed to create and modify validators/indexes, supplying `ADMIN_PASSWORD` privately. Keep the benchmark/test commands on a local instance. Test the hosted URL and add it and the submitting team’s names to the README before handing it in.
