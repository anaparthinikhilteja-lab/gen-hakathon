from datetime import datetime, timezone
from typing import Any
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import EmergencyAlert, InventoryRecord, ReliefOrder, Vehicle, Warehouse
from app.schemas.domain import CreateVehicleRequest, UpdateVehicleStatusRequest, UserProfile

router = APIRouter(prefix="/api/vehicles", tags=["Vehicle & Delivery Management"])


@router.get("")
def list_vehicles(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    vehicles = db.query(Vehicle).all()
    warehouses = {w.id: w.name for w in db.query(Warehouse).all()}
    orders = {o.id: o for o in db.query(ReliefOrder).all()}

    return [
        {
            "id": v.id,
            "callsign": v.callsign,
            "vehicle_type": v.vehicle_type,
            "capacity_kg": v.capacity_kg,
            "clearance_m": v.clearance_m,
            "driver_name": v.driver_name,
            "driver_phone": v.driver_phone,
            "home_warehouse_id": v.home_warehouse_id,
            "home_warehouse_name": warehouses.get(v.home_warehouse_id or "", "Regional Depot"),
            "current_lat": v.current_lat,
            "current_lng": v.current_lng,
            "status": v.status,
            "active_order_id": v.active_order_id,
            "active_order_code": orders[v.active_order_id].order_code if v.active_order_id in orders else None,
            "active_destination": orders[v.active_order_id].destination_name if v.active_order_id in orders else None,
            "route_waypoints": v.route_waypoints_json,
            "route_progress_pct": v.route_progress_pct,
            "fuel_pct": v.fuel_pct,
            "eta_minutes": v.eta_minutes,
            "updated_at": v.updated_at,
        }
        for v in vehicles
    ]


@router.post("")
async def register_vehicle(
    payload: CreateVehicleRequest,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager"])),
) -> dict[str, Any]:
    wh = db.query(Warehouse).filter(Warehouse.id == payload.home_warehouse_id).first()
    if not wh:
        raise HTTPException(status_code=404, detail="Home warehouse not found")

    if db.query(Vehicle).filter(Vehicle.callsign == payload.callsign).first():
        raise HTTPException(status_code=409, detail="Vehicle callsign already registered")

    veh = Vehicle(
        id=f"veh-{uuid.uuid4().hex[:6]}",
        callsign=payload.callsign,
        vehicle_type=payload.vehicle_type,
        capacity_kg=payload.capacity_kg,
        clearance_m=payload.clearance_m,
        driver_name=payload.driver_name,
        driver_phone=payload.driver_phone,
        home_warehouse_id=wh.id,
        current_lat=wh.latitude,
        current_lng=wh.longitude,
        status="available",
        fuel_pct=100.0,
    )
    db.add(veh)
    db.commit()
    await ws_manager.broadcast("vehicle_registered", {"id": veh.id, "callsign": veh.callsign})
    return {"status": "created", "id": veh.id, "callsign": veh.callsign}


@router.patch("/{vehicle_id}/status")
async def update_vehicle_status(
    vehicle_id: str,
    payload: UpdateVehicleStatusRequest,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager", "driver"])),
) -> dict[str, Any]:
    veh = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not veh:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    now = datetime.now(timezone.utc)
    if payload.status == "delivered":
        if veh.active_order_id:
            order = db.query(ReliefOrder).filter(ReliefOrder.id == veh.active_order_id).first()
            if order:
                order.status = "delivered"
                order.delivered_at = now
                if order.source_warehouse_id:
                    recs = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id == order.source_warehouse_id).all()
                    rec_map = {r.item_id: r for r in recs}
                    for itm in order.items_json or []:
                        alloc = int(itm.get("quantity_allocated", 0))
                        rec = rec_map.get(itm["item_id"])
                        if rec and alloc > 0:
                            rec.quantity_available = max(0, rec.quantity_available - alloc)
                            rec.reserved_quantity = max(0, rec.reserved_quantity - alloc)
                db.add(
                    EmergencyAlert(
                        id=f"alt-{uuid.uuid4().hex[:8]}",
                        region_id=order.region_id,
                        title=f"DRIVER CONFIRMED DELIVERY — {order.order_code}",
                        description=f"{veh.callsign} ({user.full_name}) marked drop-off complete at {order.destination_name}.",
                        severity="low",
                        category="logistics",
                        source_agent="Driver Field Telemetry",
                        execution_mode=order.execution_mode,
                        created_at=now,
                    )
                )
        veh.status = "available"
        veh.active_order_id = None
        veh.route_waypoints_json = []
        veh.route_progress_pct = 0.0
        veh.eta_minutes = 0
    else:
        veh.status = payload.status
        if payload.status == "en_route" and veh.active_order_id:
            order = db.query(ReliefOrder).filter(ReliefOrder.id == veh.active_order_id).first()
            if order:
                order.status = "in_transit"

    db.commit()
    await ws_manager.broadcast("vehicle_updated", {"vehicle_id": veh.id, "status": veh.status})
    return {"status": "updated", "vehicle_id": veh.id, "vehicle_status": veh.status}
