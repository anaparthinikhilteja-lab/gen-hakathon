from typing import Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.agents.orchestrator import run_swarm_cycle
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import AgentDecision, AgentMessage, AgentState, DemandForecast, DisasterRegion, SupplyItem
from app.schemas.domain import UserProfile

router = APIRouter(prefix="/api/agents", tags=["AI Agent Control Centre"])


@router.get("")
def list_agents(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    agents = db.query(AgentState).all()
    return [
        {
            "agent_id": a.agent_id,
            "name": a.name,
            "role_summary": a.role_summary,
            "status": a.status,
            "current_task": a.current_task,
            "tasks_completed": a.tasks_completed,
            "warnings_count": a.warnings_count,
            "last_run_at": a.last_run_at,
        }
        for a in agents
    ]


@router.get("/messages")
def list_agent_messages(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    msgs = db.query(AgentMessage).order_by(AgentMessage.created_at.desc()).limit(60).all()
    return [
        {
            "id": m.id,
            "workflow_run_id": m.workflow_run_id,
            "sender_agent": m.sender_agent,
            "receiver_agent": m.receiver_agent,
            "message_type": m.message_type,
            "summary": m.summary,
            "payload": m.payload_json,
            "confidence": m.confidence,
            "created_at": m.created_at,
        }
        for m in msgs
    ]


@router.get("/decisions")
def list_agent_decisions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    decs = db.query(AgentDecision).order_by(AgentDecision.created_at.desc()).limit(50).all()
    return [
        {
            "id": d.id,
            "workflow_run_id": d.workflow_run_id,
            "agent_name": d.agent_name,
            "decision_title": d.decision_title,
            "reasoning": d.reasoning,
            "factors": d.factors_json,
            "confidence_score": d.confidence_score,
            "execution_mode": d.execution_mode,
            "status": d.status,
            "created_at": d.created_at,
        }
        for d in decs
    ]


@router.get("/forecasts")
def list_demand_forecasts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    forecasts = db.query(DemandForecast).order_by(DemandForecast.priority_score.desc()).all()
    regions = {r.id: r.name for r in db.query(DisasterRegion).all()}
    items = {i.id: i.name for i in db.query(SupplyItem).all()}
    return [
        {
            "id": f.id,
            "region_id": f.region_id,
            "region_name": regions.get(f.region_id, f.region_id),
            "item_id": f.item_id,
            "item_name": items.get(f.item_id, f.item_id),
            "predicted_24h_need": f.predicted_24h_need,
            "predicted_72h_need": f.predicted_72h_need,
            "current_regional_stock": f.current_regional_stock,
            "hours_until_stockout": f.hours_until_stockout,
            "priority_score": f.priority_score,
            "rationale": f.rationale,
        }
        for f in forecasts
    ]


@router.post("/run")
async def trigger_swarm_workflow(
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager", "emergency_officer"])),
) -> dict[str, Any]:
    result = run_swarm_cycle(db, trigger_reason="commander_manual_trigger")
    await ws_manager.broadcast(
        "swarm_completed",
        {
            "workflow_run_id": result.get("workflow_run_id"),
            "summary": result.get("orchestrator_summary"),
        },
    )
    return {
        "status": "completed",
        "workflow_run_id": result.get("workflow_run_id"),
        "orchestrator_summary": result.get("orchestrator_summary"),
        "synthesis_mode": result.get("synthesis_mode"),
        "dispatch_proposals_count": len(result.get("dispatch_proposals", [])),
        "route_updates_count": len(result.get("route_updates", [])),
        "conflicts_resolved": result.get("conflicts_resolved", []),
    }
