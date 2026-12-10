import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.db.models import DemandForecast, DisasterRegion, InventoryRecord, ReliefOrder, SupplyItem, Warehouse
from app.integrations.routing import haversine_km

AGENT_ID = "demand_prediction"
AGENT_NAME = "Demand Prediction Agent"

SEVERITY_MULTIPLIER = {
    "critical": 1.55,
    "high": 1.30,
    "moderate": 1.05,
    "low": 0.80,
}

HAZARD_ITEM_AFFINITY = {
    "flood": {"water": 1.45, "sanitation": 1.5, "medical_kits": 1.3, "power": 1.4},
    "cyclone": {"food": 1.35, "water": 1.35, "power": 1.5, "shelter": 1.4},
    "earthquake": {"medical_kits": 1.5, "medicine": 1.4, "shelter": 1.6, "blankets": 1.45},
    "supply_disruption": {"food": 1.25, "water": 1.2, "medicine": 1.3},
}


def run_demand_prediction(db: Session, state: SwarmState) -> SwarmState:
    run_id = state["workflow_run_id"]
    record_agent_status(db, AGENT_ID, "analyzing", "Forecasting 24h/72h regional supply needs")

    regions = db.query(DisasterRegion).all()
    items = db.query(SupplyItem).all()
    warehouses = db.query(Warehouse).all()
    inv_records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()

    # Clear old forecasts and replace with fresh predictive snapshot
    db.query(DemandForecast).delete()

    wh_by_id = {w.id: w for w in warehouses}
    forecasts: list[dict[str, Any]] = []
    urgent_gaps: list[dict[str, Any]] = []

    for reg in regions:
        sev_mult = SEVERITY_MULTIPLIER.get(reg.severity, 1.0)
        # Vulnerable communities + critical facilities boost urgency
        vulnerability_ratio = reg.vulnerable_population / max(1, reg.population)
        vulnerability_boost = 1.0 + vulnerability_ratio * 0.85 + (reg.critical_facilities_count * 0.04)
        # Active affected share (~8-14% of population requiring emergency direct relief)
        affected_share = 0.09 if reg.severity == "critical" else (0.065 if reg.severity == "high" else 0.035)
        impacted_headcount = reg.population * affected_share

        # Closest warehouse stock proxy for regional coverage
        nearby_wh_ids = {
            w.id
            for w in warehouses
            if haversine_km(reg.latitude, reg.longitude, w.latitude, w.longitude) <= 22.0
        }
        if not nearby_wh_ids and warehouses:
            closest = min(warehouses, key=lambda w: haversine_km(reg.latitude, reg.longitude, w.latitude, w.longitude))
            nearby_wh_ids = {closest.id}

        for item in items:
            affinity = HAZARD_ITEM_AFFINITY.get(reg.hazard_type, {}).get(item.category, 1.0)
            need_24h = max(
                10,
                int(round(impacted_headcount * item.per_person_daily_rate * sev_mult * vulnerability_boost * affinity)),
            )
            need_72h = int(round(need_24h * 2.75))

            regional_stock = sum(
                max(0, r.quantity_available - r.reserved_quantity)
                for r in inv_records
                if r.item_id == item.id and r.warehouse_id in nearby_wh_ids
            )
            # Effective stock allocated to this region (scaled across nearby demand)
            effective_stock = int(regional_stock * 0.45)
            hourly_burn = max(0.5, need_24h / 24.0)
            hours_left = round(min(120.0, effective_stock / hourly_burn), 1)
            priority_score = round(
                min(99.5, max(20.0, (100.0 - hours_left * 1.6) * (sev_mult / 1.25))),
                1,
            )

            rationale = (
                f"{reg.name} ({reg.hazard_type}, {reg.severity}): {int(impacted_headcount):,} direct aid recipients, "
                f"{reg.vulnerable_population:,} vulnerable residents, {reg.critical_facilities_count} critical facilities."
            )
            fc = DemandForecast(
                id=f"fc-{uuid.uuid4().hex[:8]}",
                region_id=reg.id,
                item_id=item.id,
                predicted_24h_need=need_24h,
                predicted_72h_need=need_72h,
                current_regional_stock=effective_stock,
                hours_until_stockout=hours_left,
                priority_score=priority_score,
                rationale=rationale,
            )
            db.add(fc)

            entry = {
                "region_id": reg.id,
                "region_name": reg.name,
                "item_id": item.id,
                "item_name": item.name,
                "predicted_24h_need": need_24h,
                "predicted_72h_need": need_72h,
                "hours_until_stockout": hours_left,
                "priority_score": priority_score,
            }
            forecasts.append(entry)
            if hours_left < 16.0 and reg.severity in ("critical", "high"):
                urgent_gaps.append(entry)

    # Auto-generate simulated relief order if a critical region has urgent stockout risk and no pending order
    generated_orders: list[str] = []
    active_orders = (
        db.query(ReliefOrder)
        .filter(ReliefOrder.status.in_(["pending_matching", "awaiting_approval", "approved", "dispatched", "in_transit"]))
        .all()
    )
    regions_with_pending = {o.region_id for o in active_orders if o.status in ("pending_matching", "awaiting_approval")}

    item_map = {i.id: i for i in items}
    for reg in regions:
        if reg.severity == "critical" and reg.id not in regions_with_pending:
            reg_urgent = sorted(
                [u for u in urgent_gaps if u["region_id"] == reg.id],
                key=lambda x: x["priority_score"],
                reverse=True,
            )[:3]
            if reg_urgent:
                order_items = []
                total_wt = 0.0
                for u in reg_urgent:
                    itm = item_map[u["item_id"]]
                    qty = max(15, min(280, int(u["predicted_24h_need"] * 0.14)))
                    total_wt += qty * itm.unit_weight_kg
                    order_items.append(
                        {
                            "item_id": itm.id,
                            "item_name": itm.name,
                            "quantity_requested": qty,
                            "quantity_allocated": 0,
                        }
                    )
                code = f"RLF-AUTO-{uuid.uuid4().hex[:4].upper()}"
                new_order = ReliefOrder(
                    id=f"ord-{uuid.uuid4().hex[:8]}",
                    order_code=code,
                    region_id=reg.id,
                    destination_name=f"{reg.name} Emergency Medical & Shelter Hub",
                    destination_type="hospital",
                    dest_lat=reg.latitude,
                    dest_lng=reg.longitude,
                    priority="critical",
                    status="pending_matching",
                    items_json=order_items,
                    total_weight_kg=round(total_wt, 1),
                    execution_mode="simulated",
                    created_by_role="demand_prediction_agent",
                )
                db.add(new_order)
                generated_orders.append(code)
                regions_with_pending.add(reg.id)

    messages = list(state.get("agent_messages", []))
    decisions = list(state.get("decisions", []))

    top_gaps = sorted(urgent_gaps, key=lambda x: x["hours_until_stockout"])[:4]
    gap_text = ", ".join(f"{g['region_name']} {g['item_name']} ({g['hours_until_stockout']}h)" for g in top_gaps) or "No immediate <16h deficits"

    messages.append(
        emit_agent_message(
            db,
            run_id,
            AGENT_NAME,
            "Supply Inventory Agent",
            "forecast",
            f"Generated {len(forecasts)} regional demand forecasts. Highest stockout urgency: {gap_text}. Auto-queued orders: {generated_orders or 'None needed'}.",
            {"top_gaps": top_gaps, "generated_orders": generated_orders},
            confidence=0.93,
        )
    )
    decisions.append(
        record_agent_decision(
            db,
            run_id,
            AGENT_NAME,
            "Prioritized Vulnerable Zones & Updated 72h Depletion Forecast",
            f"Weighted vulnerable population density and critical facility count across {len(regions)} regions. Flagged {len(urgent_gaps)} shortage risks under 16 hours.",
            {"forecasts_computed": len(forecasts), "urgent_shortages": len(urgent_gaps), "auto_orders": generated_orders},
            confidence=0.92,
            execution_mode="simulated",
        )
    )

    record_agent_status(
        db,
        AGENT_ID,
        "idle",
        f"Forecasted {len(forecasts)} SKU-region curves ({len(urgent_gaps)} <16h alerts)",
        increment_tasks=1,
        increment_warnings=1 if urgent_gaps else 0,
    )
    db.flush()

    return {
        **state,
        "demand_forecasts": forecasts[:12],
        "agent_messages": messages,
        "decisions": decisions,
    }
