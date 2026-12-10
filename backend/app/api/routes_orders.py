from datetime import datetime, timezone
from typing import Any
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.agents.orchestrator import run_swarm_cycle
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import DisasterRegion, InventoryRecord, ReliefOrder, RoadNode, RoadSegment, SupplyItem, Vehicle, Warehouse
from app.db.redis_store import swarm_store
from app.integrations.routing import calculate_optimal_route
from app.schemas.domain import AssignOrderRequest, CreateReliefOrderRequest, UserProfile

router = APIRouter(prefix="/api/orders", tags=["Relief Orders"])


@router.get("")
def list_orders(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    orders = db.query(ReliefOrder).order_by(ReliefOrder.created_at.desc()).all()
    regions = {r.id: r.name for r in db.query(DisasterRegion).all()}
    warehouses = {w.id: w.name for w in db.query(Warehouse).all()}
    vehicles = {v.id: v.callsign for v in db.query(Vehicle).all()}

    return [
        {
            "id": o.id,
            "order_code": o.order_code,
            "region_id": o.region_id,
            "region_name": regions.get(o.region_id, o.region_id),
            "destination_name": o.destination_name,
            "destination_type": o.destination_type,
            "dest_lat": o.dest_lat,
            "dest_lng": o.dest_lng,
            "priority": o.priority,
            "status": o.status,
            "items": o.items_json,
            "total_weight_kg": o.total_weight_kg,
            "source_warehouse_id": o.source_warehouse_id,
            "source_warehouse_name": warehouses.get(o.source_warehouse_id or "", None),
            "assigned_vehicle_id": o.assigned_vehicle_id,
            "assigned_vehicle_callsign": vehicles.get(o.assigned_vehicle_id or "", None),
            "route_segment_ids": o.route_segment_ids_json,
            "route_waypoints": o.route_waypoints_json,
            "estimated_distance_km": o.estimated_distance_km,
            "estimated_duration_min": o.estimated_duration_min,
            "execution_mode": o.execution_mode,
            "created_by_role": o.created_by_role,
            "approved_by": o.approved_by,
            "created_at": o.created_at,
            "delivered_at": o.delivered_at,
        }
        for o in orders
    ]


@router.post("")
async def create_relief_order(
    payload: CreateReliefOrderRequest,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(require_roles(["emergency_admin", "emergency_officer", "logistics_manager"])),
) -> dict[str, Any]:
    region = db.query(DisasterRegion).filter(DisasterRegion.id == payload.region_id).first()
    if not region:
        raise HTTPException(status_code=404, detail="Disaster region not found")

    items_map = {i.id: i for i in db.query(SupplyItem).all()}
    order_items = []
    total_wt = 0.0
    for req in payload.items:
        itm = items_map.get(req.item_id)
        if not itm:
            raise HTTPException(status_code=400, detail=f"Unknown supply item: {req.item_id}")
        total_wt += req.quantity_requested * itm.unit_weight_kg
        order_items.append(
            {
                "item_id": itm.id,
                "item_name": itm.name,
                "quantity_requested": req.quantity_requested,
                "quantity_allocated": 0,
            }
        )

    order = ReliefOrder(
        id=f"ord-{uuid.uuid4().hex[:8]}",
        order_code=f"RLF-{datetime.now(timezone.utc).strftime('%H%M')}-{uuid.uuid4().hex[:3].upper()}",
        region_id=region.id,
        destination_name=payload.destination_name,
        destination_type=payload.destination_type,
        dest_lat=payload.dest_lat if payload.dest_lat is not None else region.latitude,
        dest_lng=payload.dest_lng if payload.dest_lng is not None else region.longitude,
        priority=payload.priority,
        status="pending_matching",
        items_json=order_items,
        total_weight_kg=round(total_wt, 1),
        execution_mode="simulated",
        created_by_role=user.role,
    )
    db.add(order)
    db.commit()

    swarm_summary = None
    if payload.auto_orchestrate:
        swarm_summary = run_swarm_cycle(db, trigger_reason=f"new_order:{order.order_code}")

    await ws_manager.broadcast("order_created", {"id": order.id, "order_code": order.order_code})
    return {
        "status": "created",
        "id": order.id,
        "order_code": order.order_code,
        "orchestration_triggered": payload.auto_orchestrate,
        "swarm_summary": swarm_summary.get("orchestrator_summary") if swarm_summary else None,
    }


@router.post("/{order_id}/assign")
async def manual_assign_order(
    order_id: str,
    payload: AssignOrderRequest,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager"])),
) -> dict[str, Any]:
    order = db.query(ReliefOrder).filter(ReliefOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.assigned_vehicle_id and order.status in ("in_transit", "dispatched"):
        raise HTTPException(status_code=409, detail="Order already has an active vehicle assignment")

    if not swarm_store.acquire_lock(f"dispatch:{order.id}", user.id):
        raise HTTPException(status_code=409, detail="Concurrent dispatch assignment in progress")

    try:
        veh = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
        if not veh:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        if veh.status != "available" and veh.active_order_id != order.id:
            raise HTTPException(status_code=409, detail=f"Vehicle {veh.callsign} is not available ({veh.status})")

        wh_id = payload.warehouse_id or order.source_warehouse_id or veh.home_warehouse_id or "wh-central"
        wh = db.query(Warehouse).filter(Warehouse.id == wh_id).first()
        if not wh:
            raise HTTPException(status_code=404, detail="Source warehouse not found")

        nodes = db.query(RoadNode).all()
        segments = db.query(RoadSegment).all()
        route_res = calculate_optimal_route(wh.latitude, wh.longitude, order.dest_lat, order.dest_lng, nodes, segments, veh.clearance_m)
        if not route_res.feasible:
            raise HTTPException(status_code=422, detail=route_res.reason)

        # Allocate & reserve stock
        recs = {r.item_id: r for r in db.query(InventoryRecord).filter(InventoryRecord.warehouse_id == wh.id).all()}
        new_items = []
        for itm in order.items_json or []:
            req_qty = int(itm["quantity_requested"])
            rec = recs.get(itm["item_id"])
            avail = max(0, rec.quantity_available - rec.reserved_quantity) if rec else 0
            alloc = min(req_qty, avail) if int(itm.get("quantity_allocated", 0)) == 0 else int(itm["quantity_allocated"])
            if rec and int(itm.get("quantity_allocated", 0)) == 0 and alloc > 0:
                rec.reserved_quantity = min(rec.quantity_available, rec.reserved_quantity + alloc)
            new_items.append({**itm, "quantity_allocated": alloc})

        order.items_json = new_items
        order.source_warehouse_id = wh.id
        order.assigned_vehicle_id = veh.id
        order.route_segment_ids_json = route_res.segment_ids
        order.route_waypoints_json = route_res.waypoints
        order.estimated_distance_km = route_res.distance_km
        order.estimated_duration_min = route_res.duration_min
        order.status = "in_transit"
        order.execution_mode = "human_approved"
        order.approved_by = user.full_name

        veh.status = "en_route"
        veh.active_order_id = order.id
        veh.current_lat = wh.latitude
        veh.current_lng = wh.longitude
        veh.route_waypoints_json = route_res.waypoints
        veh.route_progress_pct = 5.0
        veh.eta_minutes = route_res.duration_min

        db.commit()
        await ws_manager.broadcast("order_dispatched", {"order_id": order.id, "vehicle_id": veh.id})
        return {"status": "dispatched", "order_code": order.order_code, "vehicle": veh.callsign}
    finally:
        swarm_store.release_lock(f"dispatch:{order.id}")


@router.patch("/{order_id}/fail")
async def mark_order_failed(
    order_id: str,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager", "driver"])),
) -> dict[str, Any]:
    order = db.query(ReliefOrder).filter(ReliefOrder.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = "failed"
    if order.assigned_vehicle_id:
        veh = db.query(Vehicle).filter(Vehicle.id == order.assigned_vehicle_id).first()
        if veh:
            veh.status = "available"
            veh.active_order_id = None
            veh.route_waypoints_json = []
            veh.route_progress_pct = 0.0
    db.commit()
    await ws_manager.broadcast("order_failed", {"order_id": order.id})
    return {"status": "failed", "order_id": order.id}
