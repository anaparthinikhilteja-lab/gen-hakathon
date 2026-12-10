from datetime import datetime, timezone
from typing import Any, TypedDict
import uuid
from sqlalchemy.orm import Session
from app.db.models import AgentDecision, AgentMessage, AgentState


class SwarmState(TypedDict, total=False):
    workflow_run_id: str
    trigger_reason: str
    monitored_regions: list[dict[str, Any]]
    new_alerts: list[dict[str, Any]]
    demand_forecasts: list[dict[str, Any]]
    inventory_matches: list[dict[str, Any]]
    replenishment_proposals: list[dict[str, Any]]
    route_updates: list[dict[str, Any]]
    dispatch_proposals: list[dict[str, Any]]
    conflicts_resolved: list[dict[str, Any]]
    human_escalations: list[dict[str, Any]]
    agent_messages: list[dict[str, Any]]
    decisions: list[dict[str, Any]]
    orchestrator_summary: str
    synthesis_mode: str


def record_agent_status(
    db: Session,
    agent_id: str,
    status: str,
    current_task: str,
    increment_tasks: int = 0,
    increment_warnings: int = 0,
) -> None:
    agent = db.query(AgentState).filter(AgentState.agent_id == agent_id).first()
    if agent:
        agent.status = status
        agent.current_task = current_task
        agent.tasks_completed += increment_tasks
        agent.warnings_count += increment_warnings
        agent.last_run_at = datetime.now(timezone.utc)


def emit_agent_message(
    db: Session,
    run_id: str,
    sender: str,
    receiver: str,
    message_type: str,
    summary: str,
    payload: dict[str, Any] | None = None,
    confidence: float = 0.92,
) -> dict[str, Any]:
    msg = AgentMessage(
        id=f"msg-{uuid.uuid4().hex[:10]}",
        workflow_run_id=run_id,
        sender_agent=sender,
        receiver_agent=receiver,
        message_type=message_type,
        summary=summary,
        payload_json=payload or {},
        confidence=confidence,
    )
    db.add(msg)
    return {
        "id": msg.id,
        "sender_agent": sender,
        "receiver_agent": receiver,
        "message_type": message_type,
        "summary": summary,
        "confidence": confidence,
    }


def record_agent_decision(
    db: Session,
    run_id: str,
    agent_name: str,
    title: str,
    reasoning: str,
    factors: dict[str, Any],
    confidence: float = 0.93,
    execution_mode: str = "simulated",
    status: str = "executed",
) -> dict[str, Any]:
    dec = AgentDecision(
        id=f"dec-{uuid.uuid4().hex[:10]}",
        workflow_run_id=run_id,
        agent_name=agent_name,
        decision_title=title,
        reasoning=reasoning,
        factors_json=factors,
        confidence_score=confidence,
        execution_mode=execution_mode,
        status=status,
    )
    db.add(dec)
    return {
        "id": dec.id,
        "agent_name": agent_name,
        "decision_title": title,
        "reasoning": reasoning,
        "execution_mode": execution_mode,
        "status": status,
    }
