from typing import Any
import uuid
from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session
from app.agents.demand_prediction import run_demand_prediction
from app.agents.emergency_monitoring import run_emergency_monitoring
from app.agents.logistics_coordination import run_logistics_coordination
from app.agents.route_optimisation import run_route_optimisation
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.agents.supply_inventory import run_supply_inventory
from app.db.models import HumanApproval
from app.db.redis_store import swarm_store
from app.integrations.llm import synthesize_orchestrator_brief

AGENT_ID = "multi_agent_orchestrator"
AGENT_NAME = "Multi-Agent Orchestrator"


def run_swarm_cycle(db: Session, trigger_reason: str = "manual_swarm_trigger") -> dict[str, Any]:
    """Execute the complete 6-agent LangGraph collaborative workflow."""
    run_id = f"run-{uuid.uuid4().hex[:8]}"

    def monitoring_node(state: SwarmState) -> SwarmState:
        return run_emergency_monitoring(db, state)

    def demand_node(state: SwarmState) -> SwarmState:
        return run_demand_prediction(db, state)

    def supply_node(state: SwarmState) -> SwarmState:
        return run_supply_inventory(db, state)

    def route_node(state: SwarmState) -> SwarmState:
        return run_route_optimisation(db, state)

    def logistics_node(state: SwarmState) -> SwarmState:
        return run_logistics_coordination(db, state)

    def orchestrator_node(state: SwarmState) -> SwarmState:
        record_agent_status(db, AGENT_ID, "coordinating", "Resolving cross-agent conflicts & escalating HITL gates")
        messages = list(state.get("agent_messages", []))
        decisions = list(state.get("decisions", []))
        conflicts: list[dict[str, Any]] = []
        escalations: list[dict[str, Any]] = []

        # 1. Conflict Resolution check (e.g., partial coverage or high-clearance override)
        for m in state.get("inventory_matches", []):
            if m.get("split_needed"):
                conflicts.append(
                    {
                        "type": "partial_warehouse_stock",
                        "order_code": m["order_code"],
                        "resolution": f"Allocated available stock from {m['warehouse_name']} ({m['coverage_pct']}%) and queued supplier replenishment for deficit.",
                    }
                )

        for r in state.get("route_updates", []):
            if r.get("requires_high_clearance"):
                conflicts.append(
                    {
                        "type": "flood_clearance_conflict",
                        "order_code": r["order_code"],
                        "resolution": "Overrode standard truck preference due to flood depth; mandated high-clearance 4x4, amphibious, or aerial unit.",
                    }
                )

        # 2. Human-in-the-loop escalation for dispatch commitments
        existing_pending_orders = {
            a.related_order_id
            for a in db.query(HumanApproval)
            .filter(HumanApproval.action_type == "dispatch_commitment", HumanApproval.status == "pending")
            .all()
        }
        for prop in state.get("dispatch_proposals", []):
            if prop["order_id"] in existing_pending_orders:
                continue
            apr = HumanApproval(
                id=f"apr-{uuid.uuid4().hex[:8]}",
                action_type="dispatch_commitment",
                title=f"Approve {prop['priority'].upper()} Dispatch: {prop['order_code']} via {prop['vehicle_callsign']}",
                description=(
                    f"Logistics & Route Agents assigned {prop['vehicle_callsign']} ({prop['driver_name']}) from "
                    f"{prop['warehouse_name']} ({prop['distance_km']} km, ETA {prop['duration_min']} min, safety {prop['safety_score']}%). "
                    "Requires human commander authorization before departure."
                ),
                impact_level="critical" if prop["priority"] == "critical" else "high",
                requested_by_agent=AGENT_NAME,
                related_order_id=prop["order_id"],
                related_warehouse_id=prop["warehouse_id"],
                payload_json=prop,
                status="pending",
            )
            db.add(apr)
            escalations.append({"id": apr.id, "title": apr.title, "impact": apr.impact_level})

        pending_count = db.query(HumanApproval).filter(HumanApproval.status == "pending").count()
        # Note: newly added approvals not flushed yet are included after flush
        db.flush()
        pending_count = db.query(HumanApproval).filter(HumanApproval.status == "pending").count()

        brief, synth_mode = synthesize_orchestrator_brief(
            {
                "critical_regions": [r["name"] for r in state.get("monitored_regions", []) if r["severity"] == "critical"],
                "pending_approvals": pending_count,
                "dispatched_orders": len(state.get("dispatch_proposals", [])),
                "rerouted_vehicles": len([r for r in state.get("route_updates", []) if r.get("type") == "dynamic_reroute"]),
            }
        )

        if conflicts:
            messages.append(
                emit_agent_message(
                    db,
                    run_id,
                    AGENT_NAME,
                    "All Agents",
                    "conflict_resolution",
                    f"Resolved {len(conflicts)} inter-agent constraint conflict(s): {conflicts[0]['resolution']}",
                    {"conflicts": conflicts},
                    confidence=0.94,
                )
            )

        messages.append(
            emit_agent_message(
                db,
                run_id,
                AGENT_NAME,
                "Human Command Centre",
                "escalation",
                f"{brief} ({pending_count} approval(s) queued for human decision).",
                {"pending_approvals": pending_count, "escalations": escalations},
                confidence=0.97,
            )
        )
        decisions.append(
            record_agent_decision(
                db,
                run_id,
                AGENT_NAME,
                "Orchestration Cycle Complete — Human Governance Synced",
                brief,
                {
                    "trigger": trigger_reason,
                    "conflicts_resolved": len(conflicts),
                    "new_escalations": len(escalations),
                    "total_pending_approvals": pending_count,
                    "synthesis_mode": synth_mode,
                },
                confidence=0.96,
                execution_mode="requires_human_approval" if pending_count > 0 else "simulated",
                status="pending_human" if pending_count > 0 else "executed",
            )
        )

        record_agent_status(
            db,
            AGENT_ID,
            "awaiting_human" if pending_count > 0 else "idle",
            f"{pending_count} decision(s) awaiting human approval" if pending_count > 0 else "Swarm idle; all pipelines nominal",
            increment_tasks=1,
        )
        db.commit()

        swarm_store.set_json(
            "swarm:last_run",
            {
                "workflow_run_id": run_id,
                "trigger_reason": trigger_reason,
                "summary": brief,
                "synthesis_mode": synth_mode,
                "pending_approvals": pending_count,
            },
        )

        return {
            **state,
            "conflicts_resolved": conflicts,
            "human_escalations": escalations,
            "agent_messages": messages,
            "decisions": decisions,
            "orchestrator_summary": brief,
            "synthesis_mode": synth_mode,
        }

    # Compile and execute LangGraph StateGraph
    graph = StateGraph(SwarmState)
    graph.add_node("emergency_monitoring", monitoring_node)
    graph.add_node("demand_prediction", demand_node)
    graph.add_node("supply_inventory", supply_node)
    graph.add_node("route_optimisation", route_node)
    graph.add_node("logistics_coordination", logistics_node)
    graph.add_node("multi_agent_orchestrator", orchestrator_node)

    graph.add_edge(START, "emergency_monitoring")
    graph.add_edge("emergency_monitoring", "demand_prediction")
    graph.add_edge("demand_prediction", "supply_inventory")
    graph.add_edge("supply_inventory", "route_optimisation")
    graph.add_edge("route_optimisation", "logistics_coordination")
    graph.add_edge("logistics_coordination", "multi_agent_orchestrator")
    graph.add_edge("multi_agent_orchestrator", END)

    app_graph = graph.compile()
    initial_state: SwarmState = {
        "workflow_run_id": run_id,
        "trigger_reason": trigger_reason,
        "agent_messages": [],
        "decisions": [],
    }
    final_state = app_graph.invoke(initial_state)
    return dict(final_state)
