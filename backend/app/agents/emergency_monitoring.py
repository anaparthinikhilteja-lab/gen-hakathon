import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any
import uuid
from sqlalchemy.orm import Session
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.db.models import DisasterRegion, EmergencyAlert
from app.integrations.weather import fetch_live_weather

AGENT_ID = "emergency_monitoring"
AGENT_NAME = "Emergency Monitoring Agent"


def run_emergency_monitoring(db: Session, state: SwarmState) -> SwarmState:
    run_id = state["workflow_run_id"]
    record_agent_status(db, AGENT_ID, "analyzing", "Scanning disaster regions & weather feeds")

    regions = db.query(DisasterRegion).all()
    monitored: list[dict[str, Any]] = []
    new_alerts: list[dict[str, Any]] = []
    messages = list(state.get("agent_messages", []))
    decisions = list(state.get("decisions", []))

    # Optionally check live weather for primary theater centroid without blocking event loop
    live_weather: dict[str, Any] = {"source": "simulated", "available": False}
    if regions:
        try:
            loop = asyncio.get_running_loop()
            if not loop.is_running():
                live_weather = asyncio.run(fetch_live_weather(regions[0].latitude, regions[0].longitude))
        except RuntimeError:
            try:
                live_weather = asyncio.run(fetch_live_weather(regions[0].latitude, regions[0].longitude))
            except Exception:
                pass

    recent_cutoff = datetime.now(timezone.utc) - timedelta(minutes=25)
    warnings_added = 0

    for reg in regions:
        # Compute hazard risk score
        risk_score = (
            reg.rainfall_mm_hr * 0.45
            + reg.flood_level_m * 18.0
            + reg.wind_speed_kmh * 0.35
            + reg.seismic_magnitude * 12.0
        )

        # Keep simulated disaster intensity while noting live weather feed when reachable
        if live_weather.get("available"):
            reg.telemetry_source = "open_meteo_live+sim"
        else:
            reg.telemetry_source = "simulated"

        if risk_score >= 85.0 or reg.flood_level_m >= 2.8 or reg.seismic_magnitude >= 6.5:
            reg.severity = "critical"
            reg.status = "active"
        elif risk_score >= 55.0 or reg.wind_speed_kmh >= 100.0 or reg.seismic_magnitude >= 5.5:
            reg.severity = "high"
            reg.status = "active"
        elif risk_score >= 25.0:
            reg.severity = "moderate"
        else:
            reg.severity = "low"

        needs_immediate_aid = reg.severity in ("critical", "high")
        monitored.append(
            {
                "region_id": reg.id,
                "name": reg.name,
                "hazard_type": reg.hazard_type,
                "severity": reg.severity,
                "risk_score": round(risk_score, 1),
                "needs_immediate_aid": needs_immediate_aid,
                "flood_level_m": reg.flood_level_m,
                "rainfall_mm_hr": reg.rainfall_mm_hr,
                "wind_speed_kmh": reg.wind_speed_kmh,
                "telemetry_source": reg.telemetry_source,
            }
        )

        if reg.severity == "critical":
            alert_title = f"CRITICAL {reg.hazard_type.upper()} ALERT — {reg.name}"
            existing = (
                db.query(EmergencyAlert)
                .filter(
                    EmergencyAlert.region_id == reg.id,
                    EmergencyAlert.title == alert_title,
                    EmergencyAlert.created_at >= recent_cutoff,
                )
                .first()
            )
            if not existing:
                alt = EmergencyAlert(
                    id=f"alt-{uuid.uuid4().hex[:8]}",
                    region_id=reg.id,
                    title=alert_title,
                    description=(
                        f"Risk index {risk_score:.1f}. Rainfall {reg.rainfall_mm_hr:.1f} mm/hr, "
                        f"flood {reg.flood_level_m:.1f}m, wind {reg.wind_speed_kmh:.0f} km/h. "
                        f"Immediate supply prioritization triggered for {reg.vulnerable_population:,} vulnerable residents."
                    ),
                    severity="critical",
                    category="flood" if reg.flood_level_m > 1.5 else "weather",
                    source_agent=AGENT_NAME,
                    execution_mode="simulated",
                )
                db.add(alt)
                warnings_added += 1
                new_alerts.append({"id": alt.id, "region_id": reg.id, "title": alert_title, "severity": "critical"})

    critical_names = [m["name"] for m in monitored if m["severity"] == "critical"]
    high_names = [m["name"] for m in monitored if m["severity"] == "high"]

    messages.append(
        emit_agent_message(
            db,
            run_id,
            AGENT_NAME,
            "Demand Prediction Agent",
            "alert",
            f"Classified {len(critical_names)} critical zone(s) ({', '.join(critical_names) or 'None'}) and {len(high_names)} high-risk zone(s). Telemetry source: {live_weather['source']}.",
            {"regions": monitored},
            confidence=0.96,
        )
    )
    decisions.append(
        record_agent_decision(
            db,
            run_id,
            AGENT_NAME,
            f"Completed Hazard Assessment Across {len(regions)} Active Zones",
            f"Evaluated rainfall, flood stage, wind velocity, and seismic telemetry. Flagged {', '.join(critical_names + high_names) or 'monitored corridors'} for immediate relief dispatch.",
            {"monitored_count": len(regions), "critical": critical_names, "high": high_names, "weather_feed": live_weather["source"]},
            confidence=0.95,
            execution_mode="simulated",
        )
    )

    record_agent_status(
        db,
        AGENT_ID,
        "monitoring",
        f"Monitoring {len(regions)} zones ({len(critical_names)} critical, {len(high_names)} high)",
        increment_tasks=1,
        increment_warnings=warnings_added,
    )
    db.flush()

    return {
        **state,
        "monitored_regions": monitored,
        "new_alerts": new_alerts,
        "agent_messages": messages,
        "decisions": decisions,
    }
