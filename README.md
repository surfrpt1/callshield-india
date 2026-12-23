# CallShield India

**CallShield India** is an open-source, privacy-first, community-powered defensive anti-spam calling intelligence Progressive Web Application (PWA) built for India.

It helps citizens normalize and look up Indian phone numbers, detect recurring spam and automated silent-call patterns using explainable scoring rules, maintain strictly private personal call records, and generate structured Unsolicited Commercial Communication (UCC) complaint packages for Reliance Jio, TRAI, Airtel, Vi, BSNL, and other Indian telecom operators.

> **Strictly Defensive & Lawful:** CallShield India never performs call flooding, automated dialing, harassment, telecom exploitation, surveillance, or retaliation of any kind. It prepares evidence and complaint drafts for manual review and submission through official channels (TRAI DND App, 1909, or operator portals).

---

## Key Features

- **Threat Intelligence Dashboard:** Real-time metrics, 7-day trend charts, category breakdowns, top reported numbers, and personal statistics — with synthetic demonstration data (`is_demo=true`) clearly separated and toggleable from live community reports.
- **Number Intelligence & Indian Normalization:** Normalizes 10-digit Indian mobile numbers (`+91`), STD landlines, TRAI `140` promotional series, `1600`/`1601` service/transactional series, and `1800` toll-free numbers. Distinguishes unverified allegations from corroborated or verified spam patterns, and includes explicit Caller-ID anti-spoofing safeguards.
- **Community Spam Reporting & Abuse Protection:** Duplicate detection (24h window per salted reporter fingerprint), per-hour rate limiting, anti-doxxing PII screening (blocks Aadhaar/PAN/email publication), optional validated evidence uploads (PNG/JPEG/WEBP/PDF/TXT ≤ 5 MB), and an active Dispute & Correction workflow.
- **Explainable Pattern Analysis Engine:** Transparent 100-point rule-based scoring across Report Volume, Cross-User Corroboration, Reporting Velocity, Automated/Silent Call Signals, and 5-digit Prefix Block Clusters — plus TRAI `1600`/`1601` service-series guardrails and dispute penalties.
- **TRAI & Operator UCC Complaint Generator:** Generates formal email drafts, complaint summaries, evidence checklists, CSV exports, and printable ReportLab PDF reports for Jio, TRAI, Airtel, Vi, BSNL, and other operators. Automatically assesses TRAI's updated **7-day actionable complaint window** (TCCCPR 2025/2026 Amendments) and 15-day Appellate Authority appeal guidance. Never submits complaints automatically.
- **Strictly Private Personal Call History:** Authenticated per-user vault completely isolated from public community data. Supports manual entry, CSV import/export, search, category and date-range filters, one-click JSON personal data export, and permanent account deletion.
- **Installable PWA:** Responsive mobile-first dark cybersecurity UI with iPad/iOS safe-area support, web app manifest, PNG/SVG icons, service worker, offline fallback page, and client-side number normalization.

## Architecture

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite 5, Tailwind CSS 3, Lucide Icons, PWA Service Worker |
| Backend | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.x, ReportLab PDF |
| Database | SQLite (WAL mode) for local dev; PostgreSQL-ready via `DATABASE_URL` |
| Auth & Security | bcrypt password hashing, JWT tokens, sliding-window rate limiting, strict CORS, magic-byte upload checks |
| Deployment | Docker, Docker Compose, Render Blueprint (`render.yaml`), GitHub Actions CI |

## Local Development

### Prerequisites
- Python 3.11+
- Node.js 18+ (20+ recommended) and npm

### 1. Configure Environment
```bash
cp .env.example .env
# Edit .env and set a strong SECRET_KEY
```

### 2. Run Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs` | Health check: `http://localhost:8000/health`

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite automatically proxies `/api` and `/health` to `http://localhost:8000`.

### 4. Run with Docker Compose
```bash
export SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
docker compose up --build
```
Open `http://localhost:8080`.

## Running Tests

### Backend (`pytest`)
```bash
cd backend
PYTHONPATH=. pytest -v
```

### Frontend (`vitest` + TypeScript build)
```bash
cd frontend
npm test
npm run build
```

## Deploying on Render

The repository includes a ready-to-use `render.yaml` Blueprint configuring:
1. **`callshield-india-api`** (Python Web Service): runs FastAPI via `uvicorn`, mounts a 1 GB persistent disk at `/var/data` for SQLite + uploads (or set `DATABASE_URL` to a Render Managed PostgreSQL instance and uncomment `psycopg2-binary` in `backend/requirements.txt`), auto-generates `SECRET_KEY`, and monitors `/health`.
2. **`callshield-india-web`** (Static Site): builds the React Vite PWA and points `VITE_API_BASE_URL` to the backend URL.

After pushing to GitHub, connect the repository in the Render Dashboard via **New -> Blueprint** and update `CORS_ORIGINS` (backend) and `VITE_API_BASE_URL` (frontend) to match your live Render URLs.

## Known Platform Boundaries

- **No Browser-Level Call Interception:** PWAs cannot directly intercept, read, or block incoming cellular calls on Android or iOS due to OS security boundaries. CallShield India's REST API is structured to support future open-source native companion extensions (`CallScreeningService` on Android and `CXCallDirectoryExtensionContext` on iOS).
- **No Automatic Device Call Log Access:** Browsers cannot access native phone call logs; personal call history is added manually or via CSV import.

## License

Licensed under the [MIT License](LICENSE).
