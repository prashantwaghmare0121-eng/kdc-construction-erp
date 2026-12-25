# KDC – Construction Operations & Management System

**Organization:** Konark Darshan Constructions Private Limited (KDC)  
**Type:** Full-Stack Enterprise Construction Operations & Supply Chain Web Application

## Key Engineering Highlights
- **Role-Based & Site-Level Access Control:** Enforces 7 distinct enterprise roles (`super_admin`, `management`, `procurement_manager`, `project_manager`, `site_supervisor`, `inventory_manager`, `accounts`) plus site-level isolation on every backend endpoint.
- **Immutable Inventory Ledger:** Tracks `requested`, `approved`, `ordered`, `dispatched`, `received`, `damaged`, and `available` quantities independently; every stock movement atomically updates site inventory alongside a traceable ledger entry.
- **End-to-End Field Operations:** Multi-item material requisitions with partial approval support, supplier & PO tracking, delivery discrepancy reporting, inter-site transfers, Daily Progress Reports (DPR), workforce attendance, site expenses, and CSV financial exports.

## Tech Stack
- **Frontend:** React.js (Vite), Tailwind CSS, Recharts, Lucide Icons, Axios
- **Backend:** Python, FastAPI, SQLAlchemy 2.0 ORM, Pydantic v2, Alembic Migrations
- **Database:** PostgreSQL 16
- **Security & Testing:** JWT Bearer Auth, Bcrypt Password Hashing, Pytest (9 automated API/security suites)
- **Containerization:** Docker & Docker Compose

## Quick Start (Local Development)
1. **Backend:**
   ```powershell
   cd backend
   .\venv\Scripts\Activate.ps1
   alembic upgrade head
   python -m app.database.seed
   uvicorn app.main:app --reload
   ```
2. **Frontend:**
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
3. **Demo Credentials (Dummy Data):**
   - Super Admin: `admin@kdc-dummy.in` / `Admin@1234`
   - Site Supervisor: `sup.test1@kdc-dummy.in` / `Supervisor@123`

## Roadmap Status
- [x] Phase 0–1: Workspace, Git, System Architecture & Relational Schema
- [x] Phase 2–3: FastAPI, PostgreSQL, Alembic, JWT & RBAC Guards
- [x] Phase 4: Multi-Project & Site-Level Permission Isolation
- [x] Phase 5–6: Material Requests, Partial Approvals, Procurement & Inventory Ledger
- [x] Phase 7: Responsive React + Tailwind Dashboard & Operational Pages
- [x] Phase 8–10: DPR, Workforce, Expenses, CSV Reports, Pytest Suite & Docker Compose
