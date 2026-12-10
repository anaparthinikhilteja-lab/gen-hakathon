from typing import Any
from sqlalchemy.orm import Session
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.db.models import InventoryRecord, ReliefOrder, RoadNode, RoadSegment, Vehicle, Warehouse
from app.db.redis_store import swarm_store
from app.integrations.routing import calculate_optimal_route, haversine_km

AGENT_ID = "logistics_coordination"
AGENT_NAME = "Logistics Coordination Agent"


def run_logistics_coordination(db: Session, state: SwarmState) -> SwarmState:
    run_id = state["workflow_run_id"]
    record_agent_status(db, AGENT_ID, "coordinating", "Matching vehicles, capacity & route safety")

    nodes = db.query(RoadNode).all()
    segments = db.query(RoadSegment).all()
    warehouses = {w.id: w for w in db.query(Warehouse).all()}
    available_vehicles = db.query(Vehicle).filter(Vehicle.status == "available").all()
    pending_orders = (
        db.query(ReliefOrder)
        .filter(ReliefOrder.status == "pending_matching")
        .order_by(ReliefOrder.priority)  # critical first alphabetically? wait, handle explicit rank below
        .all()
    )

    priority_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    pending_orders.sort(key=lambda o: priority_rank.get(o.priority, 4))

    proposals: list[dict[str, Any]] = []
    reserved_vehicle_ids: set[str] = set()

    for order in pending_orders:
        # Prevent duplicate delivery assignment via Redis/shared lock + DB check
        if order.assigned_vehicle_id is not None:
            continue
        if not swarm_store.acquire_lock(f"dispatch:{order.id}", run_id):
            continue

        try:
            wh = warehouses.get(order.source_warehouse_id or "")
            if not wh:
                continue

            # Select best vehicle matching capacity, safe route feasibility, and proximity
            candidates: list[tuple[float, Vehicle, Any]] = []
            for veh in available_vehicles:
                if veh.id in reserved_vehicle_ids or veh.active_order_id is not None:
                    continue
                if veh.capacity_kg < order.total_weight_kg:
                    continue

                route_res = calculate_optimal_route(
                    wh.latitude,
                    wh.longitude,
                    order.dest_lat,
                    order.dest_lng,
                    nodes,
                    segments,
                    vehicle_clearance_m=veh.clearance_m,
                )
                if not route_res.feasible:
                    continue

                prox_km = haversine_km(veh.current_lat, veh.current_lng, wh.latitude, wh.longitude)
                # Prefer exact-fit vehicles (don't waste scarce drone/amphibious on dry normal routes unless needed)
                specialty_penalty = 18.0 if veh.vehicle_type in ("cargo_drone", "amphibious_carrier") else 0.0
                score = route_res.safety_score - (route_res.duration_min * 0.5) - (prox_km * 0.7) - specialty_penalty
                candidates.append((score, veh, route_res))

            if not candidates:
                continue

            candidates.sort(key=lambda x: x[0], reverse=True)
            _, chosen_veh, chosen_route = candidates[0]
            reserved_vehicle_ids.add(chosen_veh.id)

            # Reserve allocated inventory on order & link vehicle proposal (awaiting human approval gate!)
            inv_recs = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id == wh.id).all()
            inv_by_item = {r.item_id: r for r in inv_recs}
            for item_entry in order.items_json or []:
                alloc = int(item_entry.get("quantity_allocated", 0))
                rec = inv_by_item.get(item_entry["item_id"])
                if rec and alloc > 0:
                    rec.reserved_quantity = min(rec.quantity_available, rec.reserved_quantity + alloc)

            order.assigned_vehicle_id = chosen_veh.id
            order.route_segment_ids_json = chosen_route.segment_ids
            order.route_waypoints_json = chosen_route.waypoints
            order.estimated_distance_km = chosen_route.distance_km
            order.estimated_duration_min = chosen_route.duration_min
            order.status = "awaiting_approval"
            order.execution_mode = "requires_human_approval"

            chosen_veh.status = "assigned"
            chosen_veh.active_order_id = order.id
            chosen_veh.route_waypoints_json = chosen_route.waypoints
            chosen_veh.eta_minutes = chosen_route.duration_min

            proposals.append(
                {
                    "order_id": order.id,
                    "order_code": order.order_code,
                    "priority": order.priority,
                    "warehouse_id": wh.id,
                    "warehouse_name": wh.name,
                    "vehicle_id": chosen_veh.id,
                    "vehicle_callsign": chosen_veh.callsign,
                    "vehicle_type": chosen_veh.vehicle_type,
                    "driver_name": chosen_veh.driver_name,
                    "distance_km": chosen_route.distance_km,
                    "duration_min": chosen_route.duration_min,
                    "safety_score": chosen_route.safety_score,
                    "route_reason": chosen_route.reason,
                }
            )
        finally:
            swarm_store.release_lock(f"dispatch:{order.id}")

    messages = list(state.get("agent_messages", []))
    decisions = list(state.get("decisions", []))

    messages.append(
        emit_agent_message(
            db,
            run_id,
            AGENT_NAME,
            "Multi-Agent Orchestrator",
            "dispatch_proposal",
            f"Prepared {len(proposals)} vehicle-to-order dispatch proposal(s) with duplicate-lock verification and inventory reservation.",
            {"proposals": proposals},
            confidence=0.95,
        )
    )
    decisions.append(
        record_agent_decision(
            db,
            run_id,
            AGENT_NAME,
            f"Assigned {len(proposals)} Vehicle-Warehouse Dispatch Plans",
            "Verified capacity, flood clearance, and distributed dispatch locks before reserving inventory and queuing dispatch proposals for human sign-off.",
            {"proposals": proposals},
            confidence=0.95,
            execution_mode="requires_human_approval" if proposals else "simulated",
            status="pending_human" if proposals else "executed",
        )
    )

    record_agent_status(
        db,
        AGENT_ID,
        "coordinating",
        f"Coordinating {len(proposals)} new proposals & active fleet",
        increment_tasks=1,
    )
    db.flush()

    return {
        **state,
        "dispatch_proposals": proposals,
        "agent_messages": messages,
        "decisions": decisions,
    }
