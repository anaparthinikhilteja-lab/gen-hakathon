from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import (
    AgentState,
    DisasterRegion,
    EmergencyAlert,
    HumanApproval,
    InventoryRecord,
    ReliefOrder,
    Vehicle,
)
from app.db.redis_store import swarm_store
from app.schemas.domain import DashboardSummary

router = APIRouter(prefix="/api/dashboard", tags=["Command Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummary:
    regions = db.query(DisasterRegion).all()
    active_regions = [r for r in regions if r.status == "active"]
    wh_records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()
    avail_units = sum(max(0, r.quantity_available - r.reserved_quantity) for r in wh_records)
    low_stock = sum(1 for r in wh_records if (r.quantity_available - r.reserved_quantity) < r.reorder_point)

    vehicles = db.query(Vehicle).all()
    active_vehicles = sum(1 for v in vehicles if v.status in ("en_route", "assigned", "rerouting", "unloading"))

    orders = db.query(ReliefOrder).all()
    pending_orders = sum(1 for o in orders if o.status in ("pending_matching", "awaiting_approval", "approved", "dispatched", "in_transit", "rerouting"))
    completed_orders = sum(1 for o in orders if o.status == "delivered")

    critical_alerts = db.query(EmergencyAlert).filter(EmergencyAlert.is_active.is_(True), EmergencyAlert.severity.in_(["critical", "high"])).count()
    pending_approvals = db.query(HumanApproval).filter(HumanApproval.status == "pending").count()

    last_agent = db.query(AgentState).order_by(AgentState.last_run_at.desc()).first()

    return DashboardSummary(
        total_active_emergencies=len(active_regions),
        affected_regions_count=len(regions),
        available_supply_units=avail_units,
        low_stock_alerts=low_stock,
        active_delivery_vehicles=active_vehicles,
        total_vehicles=len(vehicles),
        pending_relief_orders=pending_orders,
        completed_deliveries=completed_orders,
        critical_alerts_count=critical_alerts,
        pending_human_approvals=pending_approvals,
        simulation_mode="SIMULATED_ENVIRONMENT",
        redis_mode=swarm_store.backend_mode,
        weather_mode="hybrid_open_meteo_simulated",
        last_swarm_run_at=last_agent.last_run_at if last_agent else None,
    )


@router.get("/swarm-state")
def get_shared_swarm_state() -> dict[str, Any]:
    return swarm_store.get_json("swarm:last_run", {"status": "baseline_ready"})
