import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.db.models import HumanApproval, ReliefOrder, RoadNode, RoadSegment, Vehicle, Warehouse
from app.integrations.routing import calculate_optimal_route

AGENT_ID = "route_optimisation"
AGENT_NAME = "Route Optimisation Agent"


def run_route_optimisation(db: Session, state: SwarmState) -> SwarmState:
    run_id = state["workflow_run_id"]
    record_agent_status(db, AGENT_ID, "analyzing", "Evaluating road closures & computing safe routes")

    nodes = db.query(RoadNode).all()
    segments = db.query(RoadSegment).all()
    seg_map = {s.id: s for s in segments}
    warehouses = {w.id: w for w in db.query(Warehouse).all()}

    route_updates: list[dict[str, Any]] = []
    reroutes_count = 0

    # 1. Check active en_route vehicles & orders for newly blocked/flooded corridors
    active_orders = db.query(ReliefOrder).filter(ReliefOrder.status.in_(["in_transit", "dispatched", "rerouting"])).all()
    for order in active_orders:
        if not order.assigned_vehicle_id:
            continue
        veh = db.query(Vehicle).filter(Vehicle.id == order.assigned_vehicle_id).first()
        if not veh:
            continue

        compromised = False
        compromised_reason = []
        for sid in order.route_segment_ids_json or []:
            seg = seg_map.get(sid)
            if not seg:
                continue
            if seg.status == "blocked":
                compromised = True
                compromised_reason.append(f"{seg.name} blocked")
            elif seg.flood_depth_m > veh.clearance_m:
                compromised = True
                compromised_reason.append(f"{seg.name} flood {seg.flood_depth_m:.1f}m > {veh.clearance_m:.2f}m clearance")

        if compromised:
            reroute = calculate_optimal_route(
                veh.current_lat,
                veh.current_lng,
                order.dest_lat,
                order.dest_lng,
                nodes,
                segments,
                vehicle_clearance_m=veh.clearance_m,
            )
            if reroute.feasible:
                order.route_segment_ids_json = reroute.segment_ids
                order.route_waypoints_json = reroute.waypoints
                order.estimated_distance_km = reroute.distance_km
                order.estimated_duration_min = reroute.duration_min
                order.status = "rerouting"
                veh.route_waypoints_json = reroute.waypoints
                veh.route_progress_pct = 15.0
                veh.eta_minutes = reroute.duration_min
                veh.status = "rerouting"
                reroutes_count += 1
                route_updates.append(
                    {
                        "type": "dynamic_reroute",
                        "order_code": order.order_code,
                        "vehicle": veh.callsign,
                        "reason": ", ".join(compromised_reason),
                        "new_corridor": reroute.segment_names,
                        "safety_score": reroute.safety_score,
                    }
                )
            else:
                # Escalate safety hazard when ground route is completely cut off
                existing_apr = (
                    db.query(HumanApproval)
                    .filter(
                        HumanApproval.action_type == "safety_reroute",
                        HumanApproval.related_order_id == order.id,
                        HumanApproval.status == "pending",
                    )
                    .first()
                )
                if not existing_apr:
                    db.add(
                        HumanApproval(
                            id=f"apr-{uuid.uuid4().hex[:8]}",
                            action_type="safety_reroute",
                            title=f"Safety Escalation: {veh.callsign} Corridor Cut Off ({order.order_code})",
                            description=(
                                f"Active route compromised ({', '.join(compromised_reason)}). "
                                "No safe ground corridor exists for current vehicle clearance. Authorize amphibious/aerial handoff or hold."
                            ),
                            impact_level="critical",
                            requested_by_agent=AGENT_NAME,
                            related_order_id=order.id,
                            payload_json={"vehicle_id": veh.id, "order_id": order.id, "hazards": compromised_reason},
                            status="pending",
                        )
                    )

    # 2. Compute safe baseline routes for pending_matching orders with a matched source warehouse
    matched_orders = db.query(ReliefOrder).filter(ReliefOrder.status == "pending_matching").all()
    for order in matched_orders:
        wh = warehouses.get(order.source_warehouse_id or "")
        if not wh:
            continue
        # Calculate reference route with standard truck clearance (0.55m) and high-clearance (1.25m)
        std_route = calculate_optimal_route(wh.latitude, wh.longitude, order.dest_lat, order.dest_lng, nodes, segments, 0.55)
        hc_route = calculate_optimal_route(wh.latitude, wh.longitude, order.dest_lat, order.dest_lng, nodes, segments, 1.25)

        chosen = std_route if std_route.feasible else hc_route
        if chosen.feasible:
            order.route_segment_ids_json = chosen.segment_ids
            order.route_waypoints_json = chosen.waypoints
            order.estimated_distance_km = chosen.distance_km
            order.estimated_duration_min = chosen.duration_min
            route_updates.append(
                {
                    "type": "planned_route",
                    "order_code": order.order_code,
                    "requires_high_clearance": not std_route.feasible,
                    "distance_km": chosen.distance_km,
                    "duration_min": chosen.duration_min,
                    "safety_score": chosen.safety_score,
                    "avoided_hazards": chosen.avoided_hazards,
                }
            )

    blocked_names = [s.name for s in segments if s.status in ("blocked", "flooded")]
    messages = list(state.get("agent_messages", []))
    decisions = list(state.get("decisions", []))

    messages.append(
        emit_agent_message(
            db,
            run_id,
            AGENT_NAME,
            "Logistics Coordination Agent",
            "route_plan",
            f"Computed {len(route_updates)} safe route plan(s) ({reroutes_count} live reroute(s)). Avoided hazard segments: {', '.join(blocked_names[:3]) or 'None'}.",
            {"route_updates": route_updates},
            confidence=0.95,
        )
    )
    decisions.append(
        record_agent_decision(
            db,
            run_id,
            AGENT_NAME,
            f"Safety-Weighted Pathfinding Complete ({reroutes_count} Dynamic Reroutes)",
            "Executed Dijkstra shortest-safe-path calculation across regional road topology, filtering blocked bridges and flood depths exceeding vehicle ground clearance.",
            {"updates": route_updates, "hazard_segments": blocked_names},
            confidence=0.95,
            execution_mode="simulated",
        )
    )

    record_agent_status(
        db,
        AGENT_ID,
        "monitoring",
        f"Guarding {len(segments)} road corridors ({len(blocked_names)} hazard alerts)",
        increment_tasks=1,
        increment_warnings=reroutes_count,
    )
    db.flush()

    return {
        **state,
        "route_updates": route_updates,
        "agent_messages": messages,
        "decisions": decisions,
    }
