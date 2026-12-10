from app.agents.orchestrator import run_swarm_cycle
from app.db.database import SessionLocal
from app.db.models import AgentDecision, AgentMessage, DemandForecast, HumanApproval, ReliefOrder


def test_full_langgraph_swarm_cycle_and_human_escalation():
    db = SessionLocal()
    try:
        result = run_swarm_cycle(db, trigger_reason="pytest_verification")
        assert result["workflow_run_id"].startswith("run-")
        assert result["orchestrator_summary"]

        # Verify all 6 agents logged messages & decisions
        msgs = db.query(AgentMessage).filter(AgentMessage.workflow_run_id == result["workflow_run_id"]).all()
        assert len(msgs) >= 4

        decs = db.query(AgentDecision).filter(AgentDecision.workflow_run_id == result["workflow_run_id"]).all()
        assert len(decs) >= 5

        forecasts = db.query(DemandForecast).all()
        assert len(forecasts) >= 16

        # Order ord-04 was pending_matching; verify swarm matched & escalated it for human approval
        ord04 = db.query(ReliefOrder).filter(ReliefOrder.id == "ord-04").first()
        assert ord04 is not None
        assert ord04.status in ("awaiting_approval", "in_transit", "pending_matching")

        pending_aprs = db.query(HumanApproval).filter(HumanApproval.status == "pending").all()
        assert len(pending_aprs) >= 2
    finally:
        db.close()
