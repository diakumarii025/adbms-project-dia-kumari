# Sindh Vehicle Management & Verification System — development plan

**Delivery target:** An independent academic web app where a visitor can verify a vehicle, track a plate and estimate tax; a signed-in citizen can find vehicles linked to their own dummy CNIC; and an administrator can maintain those records and demonstrate how MongoDB produces the dashboard. Use synthetic data throughout. Label the site “Academic demo” on every screen.

**Source of truth:** In `1_Downloads.rar`, use `Vehicle_Management_System_Roadmap.pdf` for functionality, rates, database evidence and grading; `stitch_sindh_vehicle_verification_portal/sindh_civic_portal/DESIGN.md` for shared visual rules; and each screen’s `code.html` and `screen.png` for layout and interaction references. The schedule and additional demo rules below are planning proposals.

## 1. Delivery milestones

Estimate: **20 working days for one developer working full time**, assuming access to Atlas, GitHub and a Python host. Use the exit checks to track progress if working part time. The critical dependency is a consistent dataset: the same registration must tell the same story on the public lookup, citizen dashboard and admin dashboard.

| Days | Milestone | Work and exit check |
|---|---|---|
| 1 | Set up the project | Create `Sindh-Vehicle-Management-System`, Python environment, Flask app, Git ignore rules and environment example. Check local/Atlas connectivity and hosting availability. Run the app from a fresh checkout. |
| 2–4 | Model and seed MongoDB | Define five collections, validators, indexes and relationships. Generate 2,000 linked vehicles with a repeatable seed. Inspect one owner with multiple vehicles and one vehicle with multiple tax years. Save the schema diagram. |
| 5–7 | Build services and authentication | Implement role checks, session login/logout, the four service endpoints and tax rules. Demonstrate one registration end to end in Postman, including a denied cross-owner lookup. |
| 8–9 | Build administration | Implement paginated lists, create/edit forms, duplicate handling, archive confirmation, and owner, plate and tax management. A plate update must appear on the public tracker. |
| 10–13 | Implement the eight screens | Build the shared Bootstrap/Jinja shell, then home and vehicle lookup as a visual baseline. Connect the other screens to working endpoints. Review mobile and desktop states against the supplied screenshots. |
| 14–15 | Complete advanced database work | Connect six aggregation pipelines to Chart.js and summary tables; ship admin text search. Record actual before/after index evidence on a copy of the seeded dataset. |
| 16–17 | Test and correct | Run service, access-control, data integrity, keyboard and responsive checks below. Reconcile chart totals against a small hand-checked fixture. |
| 18 | Deploy | Deploy Flask to Render with Atlas, set production secrets, seed once and smoke-test from a signed-out browser. Confirm a restart preserves edits. |
| 19–20 | Submit and rehearse | Capture screenshots from the running app, finish the README, report and slides, verify public links, and rehearse the viva sequence. Use remaining time for defects. |

## 2. Screen and interaction specification

| Design reference → proposed route | Build for the assessed release | Acceptance check |
|---|---|---|
| Home → `/` | Keep the quick verification entry, four service cards, three-step explanation and FAQ. Route home shortcuts to the same service forms/calculator used elsewhere. | Each card opens the correct task. CNIC lookup takes a signed-out user to login and returns them to lookup after successful citizen login. |
| Citizen/admin login → `/login` | Preserve the two sign-in contexts and introductory panel. Use seeded demo usernames and passwords. Resolve role from the stored account; role tabs only adjust presentation. | Citizen enters their dashboard; admin enters theirs. Invalid credentials give a generic error. Logout removes protected access. |
| Vehicle verification → `/verify` | Registration + vehicle category; normalize case and whitespace. Keep the dossier-style result and no-match panel. Show registration, make, model, registration date and current-year tax status. | `DEMO-123` with its seeded category returns one record; a category mismatch returns no match. Public response contains no owner name, address, CNIC or internal account IDs. |
| CNIC verification → `/owner/verify` | Keep the identity form and vehicle cards. Accept a demo identifier such as `DEMO-CNIC-001`. Query by the signed-in citizen’s linked owner and the submitted identifier together. A declaration checkbox cannot authorize a search. | Own CNIC lists only that owner’s active vehicles. Another CNIC yields the same denial as an unknown CNIC. An owner with no vehicles sees an empty list and explanation. |
| Plate status → `/plate-status` | Registration lookup with the four-step manufacturing/dispatch timeline. Map application submitted → Pending, embossing → Processing, ready for collection → Ready, handover → Delivered. Only show dates actually recorded. | Ready highlights step three without claiming delivery. Distinguish an unknown registration from a known vehicle without a plate application. |
| Tax calculator → `/tax-calculator` | Keep parameter and breakdown panels. Use category, numeric engine CC, tax category and years. Show the selected slab, annual amount, years and PKR total. | 1,300 CC private car for two years returns PKR 6,000. Editing an input clears or marks the old estimate stale. No payment or tax record is created. |
| Citizen dashboard → `/citizen` | Use the supplied “My Verified Vehicles,” recent tax records, plate tracker and quick-service layout. Populate all panels using the session owner. | Two different citizens see different fleets. Selecting a vehicle shows its own plate and tax history. Missing records are labeled, never replaced by sample numbers. |
| Admin overview → `/admin` | Keep KPI cards, fleet and plate charts, geography and manufacturer panels. Use city grouping from the schema. Link to management views for vehicles, owners, plates and annual tax records. Use the same sidebar, forms and tables for these additional views. | An admin can add, find, edit and archive a vehicle. Updated records affect relevant metrics after refresh. Citizens cannot load management pages or call their APIs. |

**Scope decisions:** Replace official-registry, CPLC, NADRA, biometric and 1Bill claims with accurate demo copy. Omit enrollment/OTP, live payments, transfers, official certificates, targets, audit incidents and tracking-ID search from the assessed release: they have no backing service in the brief. Do not ship dead buttons or hard-coded charts. Scope filters to fields actually modeled. Use English initially; if the design’s Urdu toggle is included, budget translation and RTL review across forms, errors and charts before exposing it.

### Shared design implementation

- Port the layouts into shared Jinja templates and Bootstrap with CSS custom properties. Keep one base template and reusable navigation, search form, vehicle card, status badge, timeline, metric card, table and confirmation dialog. Avoid copying eight independent navigation bars or loading competing CSS frameworks.
- Follow the supplied navy `#0F2742` chrome, white cards, light canvas, emerald success, amber pending, crimson due/error and sky-blue focus accents. Use Plus Jakarta Sans headings and Inter for forms/data; use tabular numerals for registrations and PKR. Pair every status color with a word and icon.
- Cap content at 1,440px. Use the specified 12-column desktop, 8-column tablet and 4-column mobile layouts; move results below the form on small screens. Use 48px mobile primary controls, visible labels and focus indicators. Provide a text/table equivalent for charts.
- For every lookup design initial, loading, success, no-match, invalid-input and service-unavailable states. Retain the submitted input on error, announce results to screen readers and avoid showing an old result for a newer request. Compare screens at 375px, 768px and desktop width; check keyboard-only use, contrast and 200% zoom.

## 3. Architecture and data contracts

**Flow:** Browser → Flask page or JSON route → validation and authorization → PyMongo → MongoDB. Flask renders Jinja templates; JavaScript updates lookup panels and Chart.js consumes aggregated JSON. A single same-origin application keeps sessions, deployment and the viva explanation straightforward.

Keep `app.py` for app configuration/routes, `database.py` for connections and validators, `seed_data.py` for fixtures, `tax_calculator.py` for pure rate logic, `aggregation.py` for pipelines and `indexing.py` for the benchmark. Organize views under `templates/`, shared assets under `static/`, and diagrams, screenshots and measured evidence under `docs/`. Keep automated tests separate from demo seeding.

### Database: `vehicle_management_system`

| Collection | Fields and relationships | Integrity and indexes |
|---|---|---|
| `owners` | `_id`, name, dummy `cnic`, city, embedded address `{area, province}`. Address is small and read with the owner. | Unique CNIC; prevent removal while linked to vehicles or users. |
| `vehicles` | `_id`, `owner_id`, `registration_no`, manufacturer, model, year, category (`vehicle_type`), `engine_cc`, color, registration date, archive timestamp. One owner → many vehicles. | Unique normalized registration; index `owner_id`; positive integer CC; require existing owner. Treat registration as immutable after creation. |
| `number_plates` | `_id`, `vehicle_id`, plate number, status, application date, optional delivery date. One vehicle → at most one application. | Unique `vehicle_id`; allow only the four tracker states. Set delivery date only on delivery and never before application. |
| `tax_records` | `_id`, `vehicle_id`, tax year, assessed amount, paid amount, derived status. One vehicle → many annual records. | Unique `(vehicle_id, tax_year)`; positive assessment and `0 ≤ paid ≤ assessed`. Derive Unpaid, Partial or Paid from the amounts on every write. |
| `users` | `_id`, normalized username, `password_hash`, `role`, citizen `owner_id`. | Unique username; enforce citizen/admin enum. Require an existing owner for citizen accounts. Never return password hashes. |

Use BSON dates and integer PKR amounts. Validate at the Flask boundary and enforce document types/constraints in MongoDB. Keep references for independently maintained records. Archive vehicles by timestamp so deletion cannot orphan tax or plate history; exclude archived vehicles from all operational screens and metrics, and label dashboard totals as covering active vehicles. Reject new child records for archived vehicles. Use conditional writes for status transitions and version checks for competing admin edits; return a conflict rather than overwriting newer data.

**Seed contract:** Use stable IDs, a fixed random seed and upserts in dependency order. Include two citizen accounts, one private admin account, owners with zero/one/many vehicles, all four plate states, each tax state, a missing assessment and several cities/brands. Reserve `DEMO-123` for a documented scenario. Verify counts, uniqueness and references after seeding; never run a reseed on application startup.

### Service contracts

| Access | Endpoint | Contract |
|---|---|---|
| Public | `GET /api/vehicle/<reg_no>?category=…` | Match normalized registration and category; project only the public fields listed above. Missing current-year assessment displays “No assessment recorded,” not “Paid.” |
| Public | `GET /api/plate/<reg_no>` | Return plate state, application and available milestone dates for an active vehicle. |
| Public | `POST /api/tax/calculate` | Validate category, tax category, engine CC and years. Return rule label, annual rate, years, currency and estimated total. |
| Session | `POST /api/login`, `POST /api/logout` | Validate password hash, establish or clear session and return the appropriate dashboard destination. |
| Citizen | `POST /api/owner/verify`; proposed `GET /api/me/vehicles` | CNIC stays in the request body. Derive ownership from the session for both lookup and dashboard data. |
| Admin | `GET, POST /api/vehicles`; `PUT, DELETE /api/vehicles/<id>` | Paginate active records; validate all writes; confirm archive in UI. Return the saved record or archive acknowledgement. |
| Admin | Management routes under `/api/owners`, `/api/plates`, `/api/tax-records` | List, create and edit linked records using bounded fields; validate parent existence and prevent duplicate annual assessments or plate applications. |
| Admin | `GET /api/analytics`; `GET /api/search?q=…` | Return named metric series and paginated MongoDB text matches respectively. Enforce admin access before querying. |

Use consistent JSON field errors; distinguish invalid request (400), signed out (401), forbidden (403), no match (404), conflicts (409) and temporary database failure (503). Use hashed passwords, secure HTTP-only session cookies over HTTPS, CSRF protection for session-backed writes, login throttling and server-side role enforcement. Accept typed scalar inputs and an explicit set of writable fields; keep CNICs and credentials out of request logs.

## 4. Tax rules and advanced database work

**Tax rules:** The PDF defines illustrative annual four-wheeler rates: up to 1,000 CC → PKR 1,500; 1,001–1,300 → 3,000; 1,301–1,600 → 5,000; 1,601–2,000 → 8,000; above 2,000 → 15,000. Calculate `annual rate × whole years`. Use these boundaries even where the HTML dropdown differs. Proposed additional annual demo rules: motorcycle up to 125 CC → PKR 500, otherwise 1,000; commercial goods → PKR 10,000 flat; public transport → PKR 8,000 flat. Document these as invented rules. Offer annual token tax only until another tax category has a defined formula. Keep this rate table in one backend module so the page, home shortcut and tests agree.

**Six required pipelines and their outputs** (PDF pp. 5–6):

| Question | MongoDB work | Dashboard result |
|---|---|---|
| How many vehicles of each type? | Group active vehicles by `vehicle_type`, sum 1 | Fleet pie chart; sum the groups for total vehicles |
| How much tax was collected? | Join annual records to active vehicles and sum `paid_amount` | Collected PKR KPI, including partial payments |
| Which vehicles owe tax? | Match records with balance > 0, look up active vehicles, group by vehicle and sum outstanding balances | Distinct vehicles owing tax; outstanding PKR and detail list |
| Where are plates in the process? | Select applications for active vehicles, group by status and count | Four-stage bar chart, including zero-count stages |
| Which brands are most registered? | Group active vehicles by manufacturer, sort by count then name, limit | Ranked manufacturer list |
| How are registrations distributed? | Join active vehicles to owners, unwind and group by city | City-wise count chart/table |

Create one native MongoDB text index over `manufacturer`, `model` and `color`; connect the admin search bar to `$text` and demonstrate a seeded query. For the indexing comparison, use a separate benchmark database with the same 2,000 vehicles. Run the same known registration query using `explain("executionStats")` before and after adding the unique registration index. Save the query, dataset count, MongoDB version, winning stages, `nReturned`, `totalDocsExamined`, `totalKeysExamined` and `executionTimeMillis`. Explain the observed difference even if both timings round to zero. Keep the application’s uniqueness index intact.

## 5. Acceptance, deployment and grading evidence

**Release checks**

1. Exercise all four services with valid, malformed and missing data. Test each private-car slab boundary on both sides, zero/negative CC, fractional years, unsupported categories and the PKR 6,000 example. Check that estimates never change collections.
2. Test anonymous, citizen A, citizen B and admin sessions against every protected page and API. Inspect the actual public JSON for private fields. Confirm sign-out takes effect and a role selected in the login UI cannot grant admin access.
3. Create a vehicle, reject a duplicate registration, edit a tax record, advance a plate, then archive the vehicle. Verify the public lookup, owner list, text search and aggregates reflect each change and related documents still reference an existing parent.
4. Use a tiny known dataset: a PKR 5,000 assessment with PKR 3,000 paid contributes PKR 3,000 collected, PKR 2,000 outstanding and one debtor. A second unpaid year on the same vehicle must not count a second debtor. Test empty charts and API failures separately.
5. Review all eight screens against the paired screenshots. Complete the main journeys on phone and desktop, tab through every form, retry a failed lookup and verify no placeholder actions, fabricated statistics or official-service claims remain.

**Deployment:** Pin dependencies in `requirements.txt`; include `.env.example` with `MONGO_URI`, `DATABASE_NAME` and `SECRET_KEY`, and ignore `.env`, virtual environments and caches. Use a least-privilege Atlas account, configure host network access and keep admin credentials private. On Render build with `pip install -r requirements.txt` and start with `gunicorn app:app`. If free hosting is unavailable, choose another Python host supporting environment secrets and Atlas connectivity. Test HTTPS, cold start, login, CRUD persistence and charts on the live URL before capturing evidence.

| Rubric | Evidence to hand in |
|---|---|
| Schema — 2/10 | Five-collection diagram, cardinalities, example BSON documents and embedding/reference justification. |
| MongoDB — 3/10 | Actual CRUD examples, six pipeline definitions and results, index definitions, paired explain output and a working text-search example. |
| Functionality — 2/10 | Four working services, eight implemented screen designs, management workflows and data-driven charts. |
| GitHub — 1/10 | Public repository, genuine milestone commits, `.env.example`, README covering setup, seed instructions, team members, schema, screenshots, MongoDB concepts and live URL. |
| Deployment — 1/10 | Working hosted app backed by Atlas; documented demo registration and citizen access instructions. |
| Demo/viva — 1/10 | Report, slides and rehearsed walkthrough with reproducible examples. |

**Viva walkthrough:** Look up `DEMO-123` as a visitor; track its plate and calculate a two-year estimate. Sign in as its owner, list the linked vehicles, then demonstrate denial for another demo CNIC. Switch to admin, update the plate and show the change in both the tracker and plate chart. Finish with the captured before/after query plans and explain why an owner address is embedded while yearly taxes are referenced. This sequence connects the designs, access rules and database choices to one vehicle the examiner can follow.
