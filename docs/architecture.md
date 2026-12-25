# KDC – System Architecture & Design Decisions

## 1. High-Level Architecture
KDC follows a modular **3-Tier Client-Server Architecture**:
1. **Presentation Tier (Frontend):** React.js SPA styled with Tailwind CSS, consuming RESTful JSON APIs. Designed mobile-first for Site Supervisors and desktop-first for Management/Procurement dashboards.
2. **Application Tier (Backend):** Python FastAPI REST API enforcing JWT authentication, Role-Based Access Control (RBAC), Site-Level Permissions, and transactional business logic.
3. **Data Tier (Database):** PostgreSQL relational database managed via SQLAlchemy ORM and versioned using Alembic migrations.

## 2. Backend Layered Design (`backend/app/`)
To maintain clean separation of concerns and testability:
- `core/`: Security utilities (JWT, password hashing), RBAC dependency guards, app config.
- `database/`: SQLAlchemy engine, session lifecycle, base models.
- `models/`: Relational database tables (PostgreSQL schema).
- `schemas/`: Pydantic request/response validation contracts.
- `routers/`: HTTP API endpoints grouped by module (Auth, Projects, Material Requests, Inventory, etc.).
- `services/`: Business logic & atomic database transactions (e.g., preventing stock updates without a traceable inventory transaction).

## 3. Core Architectural Rules
- **Single-Company, Multi-Site Model:** Built specifically for Konark Darshan Constructions Pvt. Ltd., supporting multiple projects and physical construction sites across India.
- **Backend-Enforced Security:** Every protected endpoint verifies both the user's **Role** and their **Assigned Site(s)** before returning or mutating data.
- **Immutable Audit & Ledger Tracking:** Quantities (`requested`, `approved`, `ordered`, `dispatched`, `received`, `consumed`, `available`) are tracked independently. Inventory levels only change via explicit ledger entries (`inventory_transactions`).
- **Configurable Workflows:** Approval thresholds and rules are stored in configuration/database tables rather than hardcoded, allowing adaptation after company stakeholder review.
