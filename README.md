# AegisSwarm — Autonomous Emergency Response & Supply Chain Logistics Swarm

An AI-powered, human-governed multi-agent emergency response and supply chain coordination platform built with **FastAPI**, **LangGraph**, **SQLAlchemy (SQLite Dev / PostgreSQL + PostGIS Prod)**, **Redis**, **WebSockets**, **React + TypeScript**, **Tailwind CSS**, **Leaflet**, and **Recharts**.

---

## Key Capabilities

1. **6 Specialized Autonomous AI Agents (LangGraph `StateGraph`)**
   - **Emergency Monitoring Agent**: Tracks rainfall, flood depth, wind speed, and seismic alerts across affected regions (with optional live Open-Meteo API integration and simulated crisis fallback).
   - **Demand Prediction Agent**: Estimates 24h & 72h supply needs weighted by population density, vulnerable groups, critical facilities, and hazard affinity, plus hours-until-stockout forecasts.
   - **Supply Inventory Agent**: Monitors warehouse & supplier stock across 8 emergency SKU categories, detects low-stock shortages, matches relief orders to warehouses, and proposes replenishment POs.
   - **Route Optimisation Agent**: Runs safety-weighted Dijkstra pathfinding across the regional road network, avoiding blocked roads and flood depths exceeding vehicle ground clearance, and dynamically rerouting active vehicles when roads close.
   - **Logistics Coordination Agent**: Assigns vehicles by payload capacity, flood clearance, and proximity while enforcing distributed locks (`swarm_store.acquire_lock`) to prevent duplicate dispatch assignments.
   - **Multi-Agent Orchestrator**: Coordinates the end-to-end 6-agent workflow, resolves cross-agent constraint conflicts, and escalates high-impact decisions to the **Human-in-the-Loop Approval Gate**.

2. **7 Command Centre Modules**
   - **Emergency Command Dashboard** (8 live KPIs, 12-step autonomous pipeline tracker, human approvals, crisis scenario simulator, live map preview)
   - **Live Emergency Map** (Interactive Leaflet map with disaster impact zones, road segment hazard toggles, warehouses, suppliers, moving GPS vehicles, and route safety tester)
   - **Supply Chain Management** (Warehouse health, verified suppliers, searchable inventory matrix, inline stock edits, replenishment PO approvals)
   - **Vehicle & Delivery Management** (Fleet cards, vehicle registration, driver delivery status controls, live ETA & progress tracking)
   - **AI Agent Control Centre** (Live status of all 6 agents, agent-to-agent communication stream, explainable decision & conflict resolution logs)
   - **Relief Order Management** (Create relief requests with auto-orchestration, manual assignment, human governance gates)
   - **Analytics & Reports** (Recharts timelines, category distributions, regional demand vs stock charts, downloadable `.md` operational report)

3. **Role-Based Access Control (RBAC)**
   Switch seamlessly in the top header or via `/api/auth/login` (JWT Bearer token):
   - `emergency_admin` — Full platform control & human approval authority
   - `logistics_manager` — Inventory, fleet, suppliers, replenishment & dispatch approvals
   - `supplier` — Stock updates & supplier purchase order confirmation
   - `driver` — Assigned delivery tracking & field status updates (`en_route`, `delivered`)
   - `emergency_officer` — Region monitoring, alert acknowledgment & relief order creation

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── agents/          # 6 specialized AI agents + LangGraph orchestrator
│   │   ├── api/             # FastAPI REST routers + WebSocket hub
│   │   ├── auth/            # JWT + RBAC dependency guards
│   │   ├── db/              # SQLAlchemy models, Redis/in-memory store, seed data
│   │   ├── integrations/    # Open-Meteo weather, Dijkstra road router, LLM brief
│   │   └── services/        # Real-time GPS/weather simulation loop & analytics
│   ├── tests/               # Pytest unit & end-to-end integration tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── components/      # Command layout, Leaflet map, status badges
│       ├── context/         # WebSocket + REST state synchronization
│       ├── pages/           # 7 Command Centre modules
│       └── services/        # Typed API client
├── database/
│   ├── schema.sql           # Production PostgreSQL 16 + PostGIS 3.4 schema
│   └── seed.sql             # Geospatial seed data
├── docs/
│   └── ARCHITECTURE.md
└── docker-compose.yml       # Full-stack Docker with PostGIS + Redis
```

---

## Quick Start (Local Development)

### 1. Run with included launcher
```bash
chmod +x run_dev.sh
./run_dev.sh
```
Open `http://127.0.0.1:5173` in your browser.

### 2. Manual Backend & Frontend Setup
**Backend:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

### 3. Production Stack (PostgreSQL + PostGIS + Redis)
```bash
docker compose up --build
```

---

## Running Automated Tests

**Backend Tests (Routing, RBAC, LangGraph Swarm, End-to-End API):**
```bash
cd backend
.venv/bin/python -m pytest -v
```

**Frontend Type-Check & Production Build:**
```bash
cd frontend
npm run build
```

---

## Demo Walkthrough Scenario

1. Open **Command Dashboard** to inspect the 4 affected disaster regions (*Riverhaven Delta Basin*, *Port Aurora Coastal Zone*, *Highland Ridge District*, *Metro Industrial Corridor*), 2 pending Human Approval gates, and live moving vehicles.
2. In **Human-in-the-Loop Escalation Gate**, click **Approve & Execute** on `Authorize MedCore Emergency Replenishment PO` to watch South Bay Depot stock immediately replenish, and approve `RLF-2026-0103` to launch `AEGIS-TRK-05` live on the map.
3. Click **Flash Flood + Bridge Out** in the **Live Crisis Scenario Simulator** (or click a road segment on **Live Emergency Map** to block it) to trigger dynamic route recalculation and inter-agent conflict resolution.
4. Open **AI Agent Control Centre** to inspect the LangGraph communication stream and decision reasoning traces.
5. Open **Analytics & Reports** and click **Export Performance Report** to download a live logistics report.
