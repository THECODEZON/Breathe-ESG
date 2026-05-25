# Breathe ESG - Carbon Ingestion & Audit Ledger

An enterprise-grade prototype built in Django and React to ingest, normalize, and audit carbon emissions data from SAP exports (fuels), electricity utility invoices, and corporate travel platforms.

---

## 📖 System Documentation
For detailed explanations of calculations, database design, and compromises:
- **[Data Schema & ERD](MODEL.md)**: Details on the Django database models and relationships.
- **[Design Decisions](DECISIONS.md)**: Outlines utility billing calendar-proration algorithms, flight distance math, and audit diffing.
- **[Technical Tradeoffs](TRADEOFFS.md)**: Architectural compromises (SQLite vs. PostgreSQL, synchronous views vs. async Celery tasks).
- **[Emissions Factors Source](SOURCES.md)**: List of coefficients and factors derived from EPA, DEFRA, and eGRID databases.

---

## 🚀 Quick Start Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js 18+

### 2. Backend Setup (Django REST API)
```bash
# Navigate to the backend directory
cd backend

# Activate virtual environment
source .venv/bin/activate

# Apply migrations
python manage.py migrate

# Seed mock records (approved, pending, and anomalous records)
python manage.py generate_mock_data

# Run tests to verify calculation correctness
python manage.py test

# Start the API server
python manage.py runserver
```
The backend API will run at `http://localhost:8000`.

### 3. Frontend Setup (Vite + React)
```bash
# Navigate to the frontend directory
cd ../frontend

# Install node dependencies
npm install

# Start the React workspace
npm run dev
```
Open `http://localhost:5173` in your browser.

- **Auditor Credentials**: `analyst` / `breatheesg`

---

## 🛠️ Main Features
1. **Glassmorphic Analytics Dashboard**: Rich charts (using `recharts`) showing Scope 1, 2, & 3 emissions, anomaly summaries, and monthly trends.
2. **Flexible File Ingestion**: Custom parsers for SAP fuel files and multi-month utility invoices with daily proration.
3. **API Integration Simulator**: Simulated Concur travel ingestion payload sync, validating flight airport pairs (great-circle geodesic formulas), hotel room nights, and ground transportation.
4. **Interactive Sandbox Inspector**: Recalculate emissions on-the-fly and save changes with immediate audit log diff tracking.
5. **Compliance Audit Trail**: View historical audit events detailing what fields changed, from what old value to what new value, and who modified it.
