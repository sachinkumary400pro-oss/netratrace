# NETRATRACE

**Agentic AI-Powered Cybercrime Intelligence, Fraud Website Detection & Automated Cyber Patrolling Platform**

Developed for the **Tamil Nadu Police Hackathon 2026**.

---

## Overview

NETRATRACE is a complete, local-first full-stack cybercrime investigation command centre designed for authorised police investigators. It combines multi-agent AI orchestration, NLP-based digital indicator extraction, SSRF-safe phishing website inspection, automated cyber patrolling, Cytoscape.js intelligence network graphing, explainable rule-based fraud risk scoring, SHA-256 verified digital evidence management, and PDF/CSV/Excel report generation.

> **Important Safeguards & Disclaimers**
> - **Preliminary Assessments Only:** All risk scores and shared-indicator graph links are preliminary investigative prioritization leads — **not** proof of criminal activity or individual guilt.
> - **Simulated Demo Data:** Seeded complaints, domains, UPI IDs, phone numbers, and reports are 100% fictional hackathon demo data and are explicitly tagged `SIMULATED`.
> - **Local-First AI:** Uses local **Ollama** LLM when available and cleanly falls back to deterministic local synthesis. Confidential complaint data is never transmitted to external cloud AI services.
> - **Draft Legal Notices:** Generated notices are marked strictly *"FOR AUTHORISED OFFICER REVIEW ONLY"* and require supervisory approval.

---

## Modules Implemented (11/11)

1. **Authentication & RBAC** — JWT authentication, bcrypt password hashing, Admin & Investigator roles, secure logout, audit logging.
2. **Command Dashboard** — Real-time DB metrics, 14-day trend area chart, risk severity pie chart, extracted indicator bar chart, top fraud categories, recent investigations, and critical alerts feed.
3. **Complaint Intelligence** — Manual entry and bulk upload (CSV, XLSX, PDF, TXT), automatic NLP + regex + scikit-learn extraction (phones, UPI IDs, URLs, domains, emails, social handles, UTR/transaction refs, IFSC), search/filter, detail modal, cross-case overlap display.
4. **Agentic AI Investigation Lab** — Orchestrator coordinating 6 specialised agents:
   - Complaint Analysis Agent
   - Digital Indicator Extraction Agent
   - Website Intelligence Agent
   - Fraud Risk Assessment Agent
   - Intelligence Correlation Agent
   - Investigation Report Generation Agent
   With local Ollama integration + fallback synthesizer and full activity trace logs.
5. **Fraud Website Detection** — Isolated, SSRF-protected URL inspector (blocks localhost, loopback, private RFC1918, link-local, metadata IPs, and unsafe redirect hops), HTTPS/TLS certificate inspection, login/payment form detection, suspicious pattern matching, explainable risk score, and visual forensic preview PNG.
6. **Automated Cyber Patrolling** — Authorised public intelligence source manager (pause/enable/schedule), batch URL inspection, duplicate indicator detection, automated alerts, and monitoring run history.
7. **Intelligence Network Graph** — Interactive **Cytoscape.js** relationship graph connecting complaints, phones, UPI IDs, URLs, domains, emails, and social handles with search, node-type filtering, shared-indicator highlighting, node inspector, and ethical safeguard banner.
8. **Explainable Fraud Risk Engine** — Configurable rule weights and severity thresholds (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), interactive live evaluator, and bulk complaint re-scoring (Admin editable).
9. **Digital Evidence Vault** — Secure uploads (executables blocked), SHA-256 digest generation, live integrity re-verification, immutable chain-of-custody logs, and authenticated downloads.
10. **Investigation Reports & Legal Notices** — Generates ReportLab PDF, CSV, and multi-sheet Excel (`.xlsx`) packages containing complaint info, extracted indicators, website findings, risk explanations, related cases, evidence hashes, and analyst observations. Supports Draft Legal Notice templates.
11. **Administration** — User & role CRUD, security audit log viewer, AI/Ollama status, system settings, database table monitoring, and application health monitor.

---

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Shadcn-inspired UI primitives, Lucide Icons, Recharts, Cytoscape.js
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, Pydantic v2, Uvicorn, ReportLab, openpyxl, pypdf, BeautifulSoup4, Pillow, scikit-learn, httpx
- **Database:** PostgreSQL-ready via `DATABASE_URL`, automatic SQLite fallback (`backend/data/netratrace.db`) for zero-setup local demo
- **Security:** JWT (`HS256`), bcrypt hashing, RBAC, sliding-window rate limiter, security headers, strict SSRF protection, upload size/extension validation, audit logging

---

## Demo Credentials

| Role | Username | Password |
|------|----------|----------|
| **Investigator** | `investigator` | `NetraOfficer@2026` |
| **Administrator** | `admin` | `NetraAdmin@2026` |

---

## Windows Installation & Execution

### Option 1: One-Command Launch (Recommended)
From the project root in PowerShell:
```powershell
.\start_netratrace.ps1
```

### Option 2: Manual Launch

#### 1. Backend Setup
```powershell
cd backend
# Install dependencies into backend\.venv (or your active Python venv)
uv pip install -r requirements.txt
# OR using standard pip:
# python -m venv .venv
# .\.venv\Scripts\Activate.ps1
# pip install -r requirements.txt

# Copy environment config if customizing PostgreSQL / Ollama
copy .env.example .env

# Run FastAPI server (auto-creates schema and seeds demo data on startup)
python run.py
```
> **Note for Windows Smart App Control / WDAC:** If a venv trampoline executable (`backend\.venv\Scripts\python.exe`) is blocked by policy, run `run.py` using your allowed CPython binary; `run.py` automatically adds `backend\.venv\Lib\site-packages` to `sys.path`.

Backend runs at:
- API Base: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

#### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at: `http://localhost:5173` (proxies `/api` requests automatically to `http://127.0.0.1:8000`).

#### 3. Optional: Local Ollama LLM Integration
1. Install Ollama from https://ollama.com
2. Pull a local model: `ollama pull llama3.2`
3. Start Ollama locally (default `http://127.0.0.1:11434`).
4. NETRATRACE automatically detects Ollama and switches Investigation Agent #6 from `fallback_local` to `ollama`.

#### 4. Optional: PostgreSQL Configuration
In `backend/.env`:
```env
DATABASE_URL=postgresql+psycopg2://netratrace:YOUR_PASSWORD@localhost:5432/netratrace
```
Uncomment `psycopg2-binary` in `backend/requirements.txt` and install it.

---

## Automated Verification

Run the end-to-end backend API test suite (16 checks including auth, RBAC, upload, 6-agent orchestration, SSRF blocks, graph, patrol, risk scoring, SHA-256 evidence vault, PDF/CSV/XLSX reports, and admin health):
```powershell
python backend\tests\test_api.py
```

Build the production frontend bundle:
```powershell
npm --prefix frontend run build
```

---

## Project Structure

```
cyber crime project/
├── backend/
│   ├── app/
│   │   ├── api/            # 11 REST API routers
│   │   ├── core/           # Config, JWT/bcrypt security, rate limiter, audit logger
│   │   ├── db/             # SQLAlchemy session, ORM models, Pydantic schemas, demo seed
│   │   ├── services/       # NLP extractor, risk engine, SSRF website inspector, Ollama,
│   │   │                   # 6-agent orchestrator, patrol, graph, evidence, PDF/CSV/XLSX reports
│   │   └── main.py         # FastAPI entry point + lifespan initialization
│   ├── tests/test_api.py   # 16 end-to-end API verification tests
│   ├── requirements.txt
│   ├── .env.example
│   └── run.py
├── frontend/
│   ├── src/
│   │   ├── components/     # Layout, UI primitives, RiskBadge, SimulationBanner, LoadingScreen
│   │   ├── context/        # AuthContext
│   │   ├── lib/            # API client, TypeScript interfaces, formatters
│   │   ├── pages/          # All 11 full-stack module views
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── .env.example
├── start_netratrace.ps1
└── README.md
```
