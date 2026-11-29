# Project report — Sindh Vehicle Management & Verification System

## Objective and implementation

This academic prototype demonstrates how the same MongoDB vehicle record can support a public verification result, an owner-restricted lookup and administrative analytics. The public page deliberately omits the owner and address. The signed-in citizen dashboard shows only the fleet referenced by that account. The administrator maintains the source records and sees aggregates recomputed from MongoDB.

Flask handles HTTP, session and role checks. PyMongo reads/writes the five collections. Jinja renders the page shell and management views; JavaScript updates result panels. Chart.js displays the database results with equivalent accessible tables. The demo runs independently of government services.

## Schema

```mermaid
erDiagram
    OWNERS ||--o{ VEHICLES : owns
    OWNERS o|--o{ USERS : "linked identity"
    VEHICLES ||--o| NUMBER_PLATES : tracks
    VEHICLES ||--o{ TAX_RECORDS : assessed
    OWNERS { string _id PK
             string cnic UK
             object address }
    USERS { string username UK
            string password_hash
            string role
            string owner_id FK }
    VEHICLES { string _id PK
               string registration_no UK
               string owner_id FK
               date registration_date }
    NUMBER_PLATES { string vehicle_id UK
                    string status
                    date application_date }
    TAX_RECORDS { string vehicle_id FK
                  int tax_year
                  int tax_amount
                  int paid_amount }
```

An address is embedded because it belongs to one owner and is read with them. A vehicle and its annual assessments have separate identities and update cycles, so those records reference their parents. A unique compound index on `(vehicle_id, tax_year)` prevents two assessments for the same year. A unique plate `vehicle_id` enforces at most one application. BSON dates preserve date semantics. Archiving retains historical references.

## Evidence from the initial seed

The 2,000-vehicle fleet produces **PKR 5,132,000 collected**, **PKR 6,409,000 outstanding**, and **1,333 distinct vehicles with dues** across both years. These are a snapshot of the initial registry; edits change them. `aggregation.py` implements fleet counts by category, collected tax, distinct vehicles with unpaid balances, plate counts by stage, ranked manufacturers and registrations by owner city.

The admin CRUD path uses `insert_one`, paginated `find`, and version-checked `update_one`. A DELETE request archives a vehicle by setting its timestamp. The administrator can find Toyota Corolla records with the native text index over manufacturer, model and color.

For the same successful `DEMO-123` query on MongoDB 8.0.12:

| Measured on 2,000 vehicles | Before | After |
|---|---:|---:|
| Winning stage | COLLSCAN | EXPRESS_IXSCAN |
| Records returned | 1 | 1 |
| Documents examined | 2,000 | 1 |
| Index keys examined | 0 | 1 |
| Wall-clock execution metric | 2 ms | 10 ms |

The unique index reduced documents examined by 99.95%. The single indexed timing was higher; this small run establishes a reduction in work, not a latency guarantee. See [captured execution stats](index-evidence.json).

## Validation

- Database-backed tests verify citizen isolation, public projections, role gates, CSRF, duplicate registrations, stale edits, plate updates, text search and archival integrity.
- With two assessments of PKR 5,000 and a single PKR 3,000 payment, the fixture yields PKR 3,000 collected, PKR 7,000 outstanding and one debtor. Archiving the vehicle removes those amounts from the operational metrics and preserves both records.
- Tax tests cover all five private-car slab boundaries, non-car demo rules and invalid values. The browser calculator returns PKR 6,000 for a 1,300 cc private car for two years.
- Browser checks exercised home quick search, plate timeline, calculator, login return to CNIC verification, citizen dashboard, live admin charts and admin text search. The home page was also checked at 375px width. Screenshots are from the running implementation.

## Viva walkthrough

1. Verify `DEMO-123` and point out which data is public. Track the same plate.
2. Calculate two years of token tax; explain why the estimate makes no tax-record write.
3. Sign in as `citizen`. Search `DEMO-CNIC-001` successfully; try `DEMO-CNIC-002` to demonstrate the access check.
4. As admin, find `V0001` in the plate register, move Ready to Delivered with a valid delivery date, then refresh the public tracker and analytics. For repeatable demonstrations, create a fresh test vehicle and plate instead of moving a delivered plate backwards.
5. Show `index-evidence.json`. Explain why a registration uses an exact unique index but make/model/color use a text index.

**Limitations:** Records, accounts and rates are synthetic. The report covers the locally running site. A public GitHub URL, hosted service and Atlas environment require the submitting team’s accounts. The portal does not perform payments, government identity verification or vehicle transfers.
