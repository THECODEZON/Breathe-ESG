# Design Decisions Document

This document explains the core technical design decisions, algorithms, and logical structures implemented in the Breathe ESG prototype.

---

## 1. Utility billing proration (Scope 2)
### The Problem
Utility companies issue invoices based on their billing cycles (e.g. Nov 12 to Dec 15), which rarely align with standard calendar months (e.g. Nov 1 to Nov 30). For corporate ESG disclosures, emissions must be reported by clean calendar-month periods.

### The Decision
We implemented a **daily-average proration engine** in `core/calculators.py`:
1. Calculate the total number of days in the billing period.
2. Determine the daily average usage (`total_kwh / total_days`) and daily average cost (`total_cost / total_days`).
3. Group the billing period days into calendar months.
4. Create separate, sub-divided `EmissionsRecord` instances for each calendar month.
5. Apply the region-specific grid emissions factor (e.g. `US-EAST`, `DE`, `IN`) to each sub-divided kWh portion.

*Example*: A bill of 3000 kWh ($600) spanning Jan 15 to Feb 13 (30 days):
- Daily average = 100 kWh / day, $20 / day.
- Jan portion: 17 days (Jan 15 - Jan 31) -> 1700 kWh, $340.
- Feb portion: 13 days (Feb 1 - Feb 13) -> 1300 kWh, $260.
- Each portion is saved as a discrete record, with its respective month, enabling clean aggregation for monthly dashboard trends.

---

## 2. Geodesic Flight Distance Calculations (Scope 3)
### The Problem
Corporate travel bookings include flight records defined by airport codes (e.g. JFK to LHR). Calculating carbon emissions requires the passenger-kilometer (pkm) metric, which depends on the actual flight distance.

### The Decision
We leverage geodesic calculations using `geopy` instead of simple static tables:
1. Maintain a dictionary of major global airport latitude/longitude coordinates (JFK, LAX, SFO, LHR, CDG, FRA, etc.).
2. Use the **WGS-84 ellipsoid geodesic model** via `geopy.distance.geodesic` to calculate the exact great-circle distance between coordinates.
3. If an unknown airport code is ingested (e.g., `XYZ`), the system:
   - Uses a conservative default distance fallback of **1,500 km**.
   - Flag the record as suspicious with a specific reason: `Airport codes not in local database; used fallback`.
   - Leaves it for the analyst to inspect and manually adjust in the sandbox.

---

## 3. Immediate Audit Logging & Diffs
### The Problem
Auditors require high-assurance proof of how data moves from ingestion to approval, and who changed what numbers.

### The Decision
Instead of using complex database triggers or background tasks, we implemented **synchronous view-level audit logging** in `core/views.py`:
1. When an analyst modifies a record in the sandbox, we load the database record before applying modifications.
2. We compare the incoming form fields with the database fields to build a clean JSON diff: `{"raw_quantity": {"old": 800, "new": 1000}}`.
3. If differences are detected, we write a row to `AuditLog` containing the organization, record link, action (`UPDATE`), and the JSON changes.
4. When a record is approved or rejected, a corresponding `APPROVE` or `REJECT` log is created.
5. Hard deletes are disabled at the API level to ensure that once a record is created, its history is preserved.

---

## 4. Multi-Tenant Scoping
### The Decision
To ensure strict isolation between organizations:
- All database queries filter by `organization`.
- In the prototype, we default to the first organization (`Breathe ESG Enterprise`).
- In a production Django app, this is determined dynamically at the middleware or decorator level by inspecting the authenticated user's profile (`request.user.organization`).
