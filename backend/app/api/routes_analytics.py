from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.services.analytics import compute_analytics_overview

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Reports"])


@router.get("/overview")
def get_analytics_overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    return compute_analytics_overview(db)


@router.get("/report", response_class=PlainTextResponse)
def export_logistics_report(db: Session = Depends(get_db)) -> str:
    data = compute_analytics_overview(db)
    k = data["kpis"]
    lines = [
        "# AegisSwarm Emergency Response & Logistics Performance Report",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Executive KPIs",
        f"- Average Emergency Response Time: {k['avg_response_time_min']} min",
        f"- Delivery Success Rate: {k['delivery_success_rate_pct']}%",
        f"- Active Fleet Utilisation: {k['vehicle_utilisation_pct']}%",
        f"- Completed Deliveries: {k['delivered_orders']} / {k['total_orders']} orders",
        f"- Predicted 24h Regional Demand: {k['total_predicted_24h_units']} units",
        f"- Critical Stockout Alerts (<16h): {k['critical_shortages_count']}",
        "",
        "## Regional Shortage & Demand Outlook",
    ]
    for r in data["regional_demand"]:
        lines.append(
            f"- {r['region']} ({r['severity'].upper()}): 24h Need={r['predicted_24h']} | "
            f"72h Need={r['predicted_72h']} | Regional Stock={r['regional_stock']} | "
            f"Stockout Horizon={r['min_hours_until_stockout']}h"
        )
    lines.append("")
    lines.append("## Warehouse Health")
    for w in data["warehouse_health"]:
        lines.append(
            f"- {w['name']} ({w['warehouse']}): Available={w['available']} | Reserved={w['reserved']} | Low-Stock Items={w['low_stock_items']}"
        )
    return "\n".join(lines)
