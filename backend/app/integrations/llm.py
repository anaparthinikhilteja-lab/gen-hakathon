from typing import Any
from app.config import get_settings


def synthesize_orchestrator_brief(context: dict[str, Any]) -> tuple[str, str]:
    """
    Generate an explainable executive brief for the Multi-Agent Orchestrator.
    Uses OpenAI via httpx/LangChain if configured; otherwise deterministic rule-based synthesis.
    Returns (summary_text, synthesis_mode).
    """
    settings = get_settings()
    if settings.openai_api_key:
        try:
            import httpx

            prompt = (
                "You are the Multi-Agent Emergency Logistics Orchestrator. Summarize the current swarm state "
                "in 2 concise sentences highlighting critical shortages, route hazards, and human approvals:\n"
                f"{context}"
            )
            resp = httpx.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.openai_api_key}"},
                json={
                    "model": settings.openai_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 140,
                    "temperature": 0.2,
                },
                timeout=4.0,
            )
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"].strip()
                if content:
                    return content, "llm_augmented"
        except Exception:
            pass

    regions = context.get("critical_regions", [])
    approvals = context.get("pending_approvals", 0)
    dispatched = context.get("dispatched_orders", 0)
    reroutes = context.get("rerouted_vehicles", 0)
    brief = (
        f"Swarm synchronized across {len(regions)} high-severity zone(s); "
        f"matched {dispatched} dispatch plan(s), executed {reroutes} safety reroute(s), "
        f"and escalated {approvals} high-impact decision(s) for human approval."
    )
    return brief, "deterministic_rules"
