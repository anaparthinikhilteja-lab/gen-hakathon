from datetime import datetime, timezone
from typing import Any
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import (
    AgentDecision,
    EmergencyAlert,
    HumanApproval,
    InventoryRecord,
    ReliefOrder,
    Vehicle,
    Warehouse,
)
from app.schemas.domain import ApprovalDecisionRequest, UserProfile

router = APIRouter(prefix="/api/approvals", tags=["Human-in-the-Loop Governance"])


@router.get("")
def list_approvals(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    approvals = db.query(HumanApproval).order_by(HumanApproval.created_at.desc()).all()
    return [
        {
            "id": a.id,
            "action_type": a.action_type,
            "title": a.title,
            "description": a.description,
            "impact_level": a.impact_level,
            "requested_by_agent": a.requested_by_agent,
            "related_order_id": a.related_order_id,
            "related_warehouse_id": a.related_warehouse_id,
            "payload": a.payload_json,
            "status": a.status,
            "decision_by": a.decision_by,
            "decision_note": a.decision_note,
            "created_at": a.created_at,
            "decided_at": a.decided_at,
        }
        for a in approvals
    ]


@router.post("/{approval_id}/decide")
async def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager", "supplier"])),
) -> dict[str, Any]:
    apr = db.query(HumanApproval).filter(HumanApproval.id == approval_id).first()
    if not apr:
        raise HTTPException(status_code=404, detail="Approval request not found")

    # Enforce role-specific action scope before exposing approval state
    if user.role == "supplier" and apr.action_type != "supplier_purchase":
        raise HTTPException(status_code=403, detail="Suppliers can only confirm supplier purchase orders")

    if apr.status != "pending":
        raise HTTPException(status_code=409, detail=f"Approval already resolved as {apr.status}")

    now = datetime.now(timezone.utc)
    apr.status = payload.decision
    apr.decision_by = user.full_name
    apr.decision_note = payload.note or f"{payload.decision.title()} via Command Centre"
    apr.decided_at = now

    execution_summary = f"Marked {payload.decision}"

    if payload.decision == "approved":
        if apr.action_type == "dispatch_commitment" and apr.related_order_id:
            order = db.query(ReliefOrder).filter(ReliefOrder.id == apr.related_order_id).first()
            if order:
                order.status = "in_transit"
                order.execution_mode = "human_approved"
                order.approved_by = user.full_name
                if order.assigned_vehicle_id:
                    veh = db.query(Vehicle).filter(Vehicle.id == order.assigned_vehicle_id).first()
                    wh = db.query(Warehouse).filter(Warehouse.id == order.source_warehouse_id).first() if order.source_warehouse_id else None
                    if veh:
                        veh.status = "en_route"
                        if wh:
                            veh.current_lat = wh.latitude
                            veh.current_lng = wh.longitude
                        veh.route_progress_pct = 6.0
                        veh.eta_minutes = order.estimated_duration_min or 25
                        execution_summary = f"Dispatched {veh.callsign} for {order.order_code}"

        elif apr.action_type == "supplier_purchase":
            data = apr.payload_json or {}
            wh_id = data.get("warehouse_id") or apr.related_warehouse_id
            sup_id = data.get("supplier_id")
            items = data.get("items", [])
            for entry in items:
                iid = entry.get("item_id")
                qty = int(entry.get("qty", 0))
                wh_rec = (
                    db.query(InventoryRecord)
                    .filter(InventoryRecord.warehouse_id == wh_id, InventoryRecord.item_id == iid)
                    .first()
                )
                if wh_rec and qty > 0:
                    wh_rec.quantity_available += qty
                if sup_id:
                    sup_rec = (
                        db.query(InventoryRecord)
                        .filter(InventoryRecord.supplier_id == sup_id, InventoryRecord.item_id == iid)
                        .first()
                    )
                    if sup_rec and qty > 0:
                        sup_rec.quantity_available = max(0, sup_rec.quantity_available - qty)
            execution_summary = f"Replenished warehouse {wh_id} with {len(items)} SKU(s)"

        elif apr.action_type == "safety_reroute" and apr.related_order_id:
            order = db.query(ReliefOrder).filter(ReliefOrder.id == apr.related_order_id).first()
            if order:
                # Reassign to amphibious/drone if available
                alt_veh = (
                    db.query(Vehicle)
                    .filter(Vehicle.status == "available", Vehicle.vehicle_type.in_(["amphibious_carrier", "cargo_drone"]))
                    .first()
                )
                if alt_veh:
                    if order.assigned_vehicle_id:
                        old_v = db.query(Vehicle).filter(Vehicle.id == order.assigned_vehicle_id).first()
                        if old_v:
                            old_v.status = "available"
                            old_v.active_order_id = None
                    order.assigned_vehicle_id = alt_veh.id
                    order.status = "in_transit"
                    order.execution_mode = "human_approved"
                    order.approved_by = user.full_name
                    alt_veh.status = "en_route"
                    alt_veh.active_order_id = order.id
                    alt_veh.route_waypoints_json = [[alt_veh.current_lat, alt_veh.current_lng], [order.dest_lat, order.dest_lng]]
                    alt_veh.route_progress_pct = 12.0
                    alt_veh.eta_minutes = 16
                    execution_summary = f"Transferred {order.order_code} to {alt_veh.callsign}"

        db.add(
            EmergencyAlert(
                id=f"alt-{uuid.uuid4().hex[:8]}",
                title=f"HUMAN APPROVED: {apr.title}",
                description=f"Authorized by {user.full_name}. Action executed: {execution_summary}.",
                severity="low",
                category="governance",
                source_agent="Human Command Gate",
                execution_mode="human_approved",
                created_at=now,
            )
        )
    else:
        # Rejected: release reserved stock / vehicle lock if dispatch
        if apr.action_type == "dispatch_commitment" and apr.related_order_id:
            order = db.query(ReliefOrder).filter(ReliefOrder.id == apr.related_order_id).first()
            if order:
                if order.assigned_vehicle_id:
                    veh = db.query(Vehicle).filter(Vehicle.id == order.assigned_vehicle_id).first()
                    if veh:
                        veh.status = "available"
                        veh.active_order_id = None
                order.assigned_vehicle_id = None
                order.status = "pending_matching"

    db.add(
        AgentDecision(
            id=f"dec-{uuid.uuid4().hex[:8]}",
            workflow_run_id="human-gate",
            agent_name="Multi-Agent Orchestrator",
            decision_title=f"Human Governance Decision: {payload.decision.upper()} — {apr.title}",
            reasoning=apr.decision_note or "",
            factors_json={"approval_id": apr.id, "decided_by": user.full_name, "execution_summary": execution_summary},
            confidence_score=1.0,
            execution_mode="human_approved" if payload.decision == "approved" else "simulated",
            status=payload.decision,
            created_at=now,
        )
    )
    db.commit()
    await ws_manager.broadcast("approval_decided", {"id": apr.id, "decision": payload.decision, "summary": execution_summary})
    return {"status": payload.decision, "id": apr.id, "execution_summary": execution_summary}
