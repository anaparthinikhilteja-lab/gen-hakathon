from datetime import datetime, timezone
import math
import random
from typing import Any
import uuid
from sqlalchemy.orm import Session
from app.agents.orchestrator import run_swarm_cycle
from app.db.models import (
    AgentState,
    DisasterRegion,
    EmergencyAlert,
    InventoryRecord,
    ReliefOrder,
    RoadSegment,
    Vehicle,
)
from app.db.seed_data import seed_database
from app.integrations.routing import haversine_km


def _interpolate_route(waypoints: list[list[float]], progress_pct: float) -> tuple[float, float]:
    """Return (lat, lng) along multi-segment polyline at progress_pct [0..100]."""
    if not waypoints:
        return 13.0350, 80.1400
    if len(waypoints) == 1:
        return float(waypoints[0][0]), float(waypoints[0][1])

    clamped = max(0.0, min(100.0, progress_pct))
    seg_lengths: list[float] = []
    total_len = 0.0
    for idx in range(len(waypoints) - 1):
        a, b = waypoints[idx], waypoints[idx + 1]
        d = max(0.001, haversine_km(a[0], a[1], b[0], b[1]))
        seg_lengths.append(d)
        total_len += d

    target = (clamped / 100.0) * total_len
    acc = 0.0
    for idx, d in enumerate(seg_lengths):
        if acc + d >= target or idx == len(seg_lengths) - 1:
            t = max(0.0, min(1.0, (target - acc) / d))
            a, b = waypoints[idx], waypoints[idx + 1]
            lat = a[0] + (b[0] - a[0]) * t
            lng = a[1] + (b[1] - a[1]) * t
            return round(lat, 5), round(lng, 5)
        acc += d
    return float(waypoints[-1][0]), float(waypoints[-1][1])


def advance_simulation_tick(db: Session) -> dict[str, Any]:
    """Advance live simulated telemetry: move active vehicles, complete deliveries, and adjust weather drift."""
    now = datetime.now(timezone.utc)
    completed_orders: list[str] = []
    moved_vehicles: list[dict[str, Any]] = []

    active_vehicles = db.query(Vehicle).filter(Vehicle.status.in_(["en_route", "rerouting"])).all()
    for veh in active_vehicles:
        waypoints = list(veh.route_waypoints_json or [])
        if not waypoints:
            continue

        # Advance by 6-11% per simulation tick depending on vehicle speed
        step_pct = 9.5 if veh.vehicle_type == "cargo_drone" else (7.0 if veh.vehicle_type == "high_clearance_4x4" else 5.5)
        veh.route_progress_pct = min(100.0, round(veh.route_progress_pct + step_pct, 1))
        lat, lng = _interpolate_route(waypoints, veh.route_progress_pct)
        veh.current_lat = lat
        veh.current_lng = lng
        veh.fuel_pct = max(12.0, round(veh.fuel_pct - 0.3, 1))
        if veh.status == "rerouting" and veh.route_progress_pct >= 25.0:
            veh.status = "en_route"

        # Update ETA proportionally
        order = db.query(ReliefOrder).filter(ReliefOrder.id == veh.active_order_id).first() if veh.active_order_id else None
        base_eta = order.estimated_duration_min if order and order.estimated_duration_min > 0 else 25
        veh.eta_minutes = max(0, int(round(base_eta * (1.0 - veh.route_progress_pct / 100.0))))

        if order and order.status == "rerouting" and veh.status == "en_route":
            order.status = "in_transit"

        if veh.route_progress_pct >= 100.0:
            # Delivery completed! Deduct inventory & free vehicle
            if order:
                order.status = "delivered"
                order.delivered_at = now
                if order.source_warehouse_id:
                    inv_recs = (
                        db.query(InventoryRecord)
                        .filter(InventoryRecord.warehouse_id == order.source_warehouse_id)
                        .all()
                    )
                    inv_map = {r.item_id: r for r in inv_recs}
                    for item_entry in order.items_json or []:
                        alloc = int(item_entry.get("quantity_allocated", 0))
                        rec = inv_map.get(item_entry["item_id"])
                        if rec and alloc > 0:
                            rec.quantity_available = max(0, rec.quantity_available - alloc)
                            rec.reserved_quantity = max(0, rec.reserved_quantity - alloc)

                completed_orders.append(order.order_code)
                db.add(
                    EmergencyAlert(
                        id=f"alt-{uuid.uuid4().hex[:8]}",
                        region_id=order.region_id,
                        title=f"DELIVERY COMPLETED — {order.order_code} at {order.destination_name}",
                        description=f"{veh.callsign} ({veh.driver_name}) completed relief drop-off. Warehouse inventory updated automatically.",
                        severity="low",
                        category="logistics",
                        source_agent="Logistics Coordination Agent",
                        execution_mode=order.execution_mode,
                        created_at=now,
                    )
                )

            veh.status = "available"
            veh.active_order_id = None
            veh.route_waypoints_json = []
            veh.route_progress_pct = 0.0
            veh.eta_minutes = 0

        moved_vehicles.append(
            {
                "id": veh.id,
                "callsign": veh.callsign,
                "lat": veh.current_lat,
                "lng": veh.current_lng,
                "progress_pct": veh.route_progress_pct,
                "status": veh.status,
                "eta_minutes": veh.eta_minutes,
            }
        )

    # Subtle live weather telemetry drift on active regions
    regions = db.query(DisasterRegion).filter(DisasterRegion.status == "active").all()
    for reg in regions:
        delta_rain = round(random.uniform(-1.5, 1.8), 1)
        reg.rainfall_mm_hr = round(max(0.0, min(140.0, reg.rainfall_mm_hr + delta_rain)), 1)
        if reg.hazard_type in ("flood", "cyclone"):
            reg.wind_speed_kmh = round(max(15.0, min(165.0, reg.wind_speed_kmh + random.uniform(-2.0, 2.5))), 1)

    db.commit()
    return {
        "timestamp": now.isoformat(),
        "moved_vehicles": moved_vehicles,
        "completed_orders": completed_orders,
    }


def inject_scenario(db: Session, scenario_type: str, region_id: str | None = None) -> dict[str, Any]:
    """Inject realistic crisis evolutions and execute the full multi-agent swarm response."""
    now = datetime.now(timezone.utc)

    if scenario_type == "reset_baseline":
        seed_database(db, force_reset=True)
        return {"scenario": "reset_baseline", "message": "Demo scenario reset to baseline state."}

    if scenario_type == "flash_flood_bridge_collapse":
        reg = db.query(DisasterRegion).filter(DisasterRegion.id == (region_id or "reg-delta")).first()
        if reg:
            reg.rainfall_mm_hr = 112.4
            reg.flood_level_m = 4.1
            reg.severity = "critical"
        # Block Delta Direct Causeway & escalate South Bay Coastal Spur
        seg_delta = db.query(RoadSegment).filter(RoadSegment.id == "seg-02").first()
        if seg_delta:
            seg_delta.status = "blocked"
            seg_delta.flood_depth_m = 2.6
            seg_delta.hazard_penalty = 99.0
        seg_flyover = db.query(RoadSegment).filter(RoadSegment.id == "seg-04").first()
        if seg_flyover:
            seg_flyover.status = "congested"
            seg_flyover.hazard_penalty = 1.35
        db.add(
            EmergencyAlert(
                id=f"alt-{uuid.uuid4().hex[:8]}",
                region_id="reg-delta",
                title="SCENARIO EVENT: Flash Flood Surge & Delta Causeway Collapse",
                description="Delta Direct Causeway submerged (2.6m). Route Optimisation Agent triggered immediate bypass recalculation.",
                severity="critical",
                category="flood",
                source_agent="Scenario Simulator",
                execution_mode="simulated",
                created_at=now,
            )
        )

    elif scenario_type == "cyclone_intensification":
        reg = db.query(DisasterRegion).filter(DisasterRegion.id == (region_id or "reg-aurora")).first()
        if reg:
            reg.wind_speed_kmh = 148.0
            reg.rainfall_mm_hr = 94.0
            reg.flood_level_m = 2.9
            reg.severity = "critical"
        seg_coastal = db.query(RoadSegment).filter(RoadSegment.id == "seg-09").first()
        if seg_coastal:
            seg_coastal.status = "flooded"
            seg_coastal.flood_depth_m = 1.65  # Exceeds standard 4x4 clearance (1.25m)! Forces reroute or amphibious!
            seg_coastal.hazard_penalty = 3.2
        db.add(
            EmergencyAlert(
                id=f"alt-{uuid.uuid4().hex[:8]}",
                region_id="reg-aurora",
                title="SCENARIO EVENT: Category-3 Cyclone Landfall at Port Aurora",
                description="Storm surge pushed South Bay Coastal Spur to 1.65m flood depth. Active convoy rerouting initiated.",
                severity="critical",
                category="weather",
                source_agent="Scenario Simulator",
                execution_mode="simulated",
                created_at=now,
            )
        )

    elif scenario_type == "earthquake_aftershock":
        reg = db.query(DisasterRegion).filter(DisasterRegion.id == (region_id or "reg-highland")).first()
        if reg:
            reg.seismic_magnitude = 6.7
            reg.severity = "critical"
        seg_pass = db.query(RoadSegment).filter(RoadSegment.id == "seg-14").first()
        if seg_pass:
            seg_pass.status = "blocked"
            seg_pass.hazard_penalty = 99.0
        db.add(
            EmergencyAlert(
                id=f"alt-{uuid.uuid4().hex[:8]}",
                region_id="reg-highland",
                title="SCENARIO EVENT: M6.7 Highland Aftershock — Mountain Pass Blocked",
                description="Landslide closed West Mountain Pass. Trauma kit & shelter tent demand surged across Highland Ridge.",
                severity="critical",
                category="infrastructure",
                source_agent="Scenario Simulator",
                execution_mode="simulated",
                created_at=now,
            )
        )

    elif scenario_type == "medical_surge":
        # Create urgent medical relief order for Riverhaven Delta & reduce Central medical kit stock
        rec = (
            db.query(InventoryRecord)
            .filter(InventoryRecord.warehouse_id == "wh-south", InventoryRecord.item_id == "item-medkit")
            .first()
        )
        if rec:
            rec.quantity_available = max(40, rec.quantity_available - 65)
        db.add(
            ReliefOrder(
                id=f"ord-{uuid.uuid4().hex[:8]}",
                order_code=f"RLF-MED-{uuid.uuid4().hex[:4].upper()}",
                region_id=region_id or "reg-delta",
                destination_name="Delta Field Triage Unit B",
                destination_type="hospital",
                dest_lat=13.0760,
                dest_lng=80.2610,
                priority="critical",
                status="pending_matching",
                items_json=[
                    {"item_id": "item-medkit", "item_name": "Trauma & First-Aid Medical Kits", "quantity_requested": 110, "quantity_allocated": 0},
                    {"item_id": "item-medicine", "item_name": "Essential Medicines & Cold-Chain", "quantity_requested": 85, "quantity_allocated": 0},
                ],
                total_weight_kg=750.0,
                execution_mode="simulated",
                created_by_role="emergency_officer",
                created_at=now,
            )
        )

    db.commit()
    swarm_result = run_swarm_cycle(db, trigger_reason=f"scenario:{scenario_type}")
    return {"scenario": scenario_type, "swarm_result": swarm_result}
