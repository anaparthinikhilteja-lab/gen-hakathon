# System Architecture — AegisSwarm Emergency Response & Supply Chain Logistics

## 1. High-Level Architecture

AegisSwarm is a closed-loop, human-governed multi-agent emergency logistics platform built on a modular FastAPI backend, LangGraph agent orchestration pipeline, spatial/relational persistence layer, real-time WebSocket event stream, and a React/TypeScript command-centre UI.

```
+-------------------------------------------------------------------------+
|                  React + TypeScript Command Centre UI                   |
|  Command Dashboard | Live Map | Supply Chain | Fleet | Agents | Orders  |
+-----------------------------+---------------------------+---------------+
                              | REST (JWT + RBAC)         | WebSocket (/ws)
                              v                           v
+-------------------------------------------------------------------------+
|                     FastAPI Application Layer                           |
|  Auth/RBAC | Emergencies | Inventory | Fleet | Orders | Approvals | KPI |
+-----------------------------+---------------------------+---------------+
                              |                           |
          +-------------------+-------------------+       |
          v                                       v       v
+-----------------------------------+   +---------------------------------+
|   LangGraph Multi-Agent Swarm     |   |   Real-Time Simulation Engine   |
|  1. Emergency Monitoring Agent    |   |  - Vehicle GPS movement         |
|  2. Demand Prediction Agent       |   |  - Dynamic weather evolution    |
|  3. Supply Inventory Agent        |   |  - Auto delivery completion     |
|  4. Route Optimisation Agent      |   |  - Inventory updates            |
|  5. Logistics Coordination Agent  |   +----------------+----------------+
|  6. Multi-Agent Orchestrator      |                    |
+-----------------+-----------------+                    |
                  |                                      |
                  +------------------+-------------------+
                                     v
+-------------------------------------------------------------------------+
|              State, Geospatial & External Integration Layer             |
|  SQLAlchemy (SQLite Dev / PostGIS Prod) | Redis / In-Memory State Bus   |
|  Open-Meteo Weather API | Safety-Weighted A*/Dijkstra Router            |
+-------------------------------------------------------------------------+
```

## 2. Multi-Agent Collaboration Workflow (LangGraph StateGraph)

The Multi-Agent Orchestrator executes a stateful 6-node directed graph (`SwarmState`) over a shared message bus:

1. **Emergency Monitoring Agent**: Polls weather telemetry (live Open-Meteo API + simulated hazard telemetry), scores region severity (`rainfall_mm_hr`, `flood_level_m`, `wind_speed_kmh`, `seismic_magnitude`), flags immediate-assistance zones, and emits alerts.
2. **Demand Prediction Agent**: Combines affected population, vulnerable groups, critical facilities (hospitals/shelters), hazard severity, and current regional stock to forecast 24h/72h demand and hours-until-stockout.
3. **Supply Inventory Agent**: Scans regional warehouses and external suppliers, computes net allocatable inventory (`available - reserved`), flags shortages, and proposes supplier replenishment orders when stock drops below reorder points.
4. **Route Optimisation Agent**: Runs safety-weighted Dijkstra pathfinding across the regional road network (`RoadNode`/`RoadSegment`), penalizing flooded/congested edges and excluding blocked segments, and triggers dynamic reroutes for active vehicles impacted by new road closures.
5. **Logistics Coordination Agent**: Enforces vehicle capacity, ground clearance vs flood depth, availability locks (preventing duplicate assignments), and assigns vehicles + safe routes to matched relief orders.
6. **Multi-Agent Orchestrator**: Resolves cross-agent conflicts (e.g., splitting orders across two warehouses when a single warehouse lacks stock, or requiring high-clearance 4x4/amphibious units when flood depth exceeds standard truck clearance) and routes high-impact actions to the **Human-in-the-Loop Approval Gate**.

## 3. Human Oversight & Simulation Transparency

- **Clear Mode Badges**: Every entity, telemetry point, and automated decision carries an explicit `execution_mode`:
  - `simulated`: Automated simulation telemetry or non-destructive analysis.
  - `requires_human_approval`: Proposed supplier purchases, dispatch commitments, or responder-safety reroutes queued in `human_approvals`.
  - `human_approved`: Commitments explicitly authorized by an authenticated `emergency_admin` or `logistics_manager`.
- **RBAC Enforcement**:
  - `emergency_admin`: Full platform control + final approval authority.
  - `logistics_manager`: Inventory, fleet, suppliers, replenishment & dispatch approvals.
  - `supplier`: Confirms supplier purchase orders and updates supplier stock.
  - `driver`: Views assigned routes and updates delivery status (`en_route`, `unloading`, `delivered`, `blocked`).
  - `emergency_officer`: Monitors affected zones, creates relief requests, escalates incidents.
