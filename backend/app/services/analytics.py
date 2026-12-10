from typing import Any
from sqlalchemy.orm import Session
from app.db.models import (
    DemandForecast,
    DisasterRegion,
    InventoryRecord,
    ReliefOrder,
    SupplyItem,
    Vehicle,
    Warehouse,
)


def compute_analytics_overview(db: Session) -> dict[str, Any]:
    orders = db.query(ReliefOrder).all()
    regions = db.query(DisasterRegion).all()
    warehouses = db.query(Warehouse).all()
    items = {i.id: i for i in db.query(SupplyItem).all()}
    wh_records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()
    vehicles = db.query(Vehicle).all()
    forecasts = db.query(DemandForecast).all()

    delivered = [o for o in orders if o.status == "delivered"]
    failed = [o for o in orders if o.status == "failed"]
    terminal_count = len(delivered) + len(failed)
    success_rate = round((len(delivered) / terminal_count) * 100.0, 1) if terminal_count > 0 else 100.0

    # Average response time (created_at -> delivered_at, or estimated duration fallback)
    resp_minutes: list[float] = []
    for o in delivered:
        if o.delivered_at and o.created_at:
            diff = (o.delivered_at - o.created_at).total_seconds() / 60.0
            resp_minutes.append(max(8.0, min(120.0, diff)))
        elif o.estimated_duration_min:
            resp_minutes.append(float(o.estimated_duration_min))
    avg_response_min = round(sum(resp_minutes) / len(resp_minutes), 1) if resp_minutes else 24.5

    # Supply distribution by category (allocated/delivered units)
    cat_totals: dict[str, int] = {}
    for o in orders:
        for entry in o.items_json or []:
            itm = items.get(entry.get("item_id", ""))
            cat = itm.category if itm else "other"
            qty = int(entry.get("quantity_allocated") or entry.get("quantity_requested") or 0)
            cat_totals[cat] = cat_totals.get(cat, 0) + qty

    supply_distribution = [
        {"category": k.replace("_", " ").title(), "units": v}
        for k, v in sorted(cat_totals.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # Warehouse stock vs reserved vs reorder threshold
    warehouse_health = []
    for wh in warehouses:
        recs = [r for r in wh_records if r.warehouse_id == wh.id]
        avail = sum(r.quantity_available for r in recs)
        reserved = sum(r.reserved_quantity for r in recs)
        low_count = sum(1 for r in recs if (r.quantity_available - r.reserved_quantity) < r.reorder_point)
        warehouse_health.append(
            {
                "warehouse": wh.code,
                "name": wh.name,
                "available": avail,
                "reserved": reserved,
                "low_stock_items": low_count,
            }
        )

    # Regional shortage & forecast summary
    reg_map = {r.id: r for r in regions}
    regional_demand = []
    for reg in regions:
        reg_fc = [f for f in forecasts if f.region_id == reg.id]
        need_24 = sum(f.predicted_24h_need for f in reg_fc)
        need_72 = sum(f.predicted_72h_need for f in reg_fc)
        stock = sum(f.current_regional_stock for f in reg_fc)
        min_hours = min((f.hours_until_stockout for f in reg_fc), default=48.0)
        regional_demand.append(
            {
                "region": reg.name,
                "code": reg.code,
                "severity": reg.severity,
                "predicted_24h": need_24,
                "predicted_72h": need_72,
                "regional_stock": stock,
                "min_hours_until_stockout": round(min_hours, 1),
            }
        )

    # Vehicle utilization
    active_vehs = sum(1 for v in vehicles if v.status in ("en_route", "assigned", "rerouting", "unloading"))
    veh_util_pct = round((active_vehs / max(1, len(vehicles))) * 100.0, 1)
    vehicle_breakdown = [
        {
            "callsign": v.callsign,
            "type": v.vehicle_type.replace("_", " ").title(),
            "status": v.status,
            "capacity_kg": v.capacity_kg,
            "progress_pct": v.route_progress_pct,
            "fuel_pct": v.fuel_pct,
        }
        for v in vehicles
    ]

    # Response time & consumption time-series (for Recharts area/line charts)
    response_timeline = [
        {"window": "T-120m", "response_min": 38, "deliveries": 2, "water_consumed": 420, "medical_consumed": 95},
        {"window": "T-90m", "response_min": 33, "deliveries": 3, "water_consumed": 690, "medical_consumed": 140},
        {"window": "T-60m", "response_min": 29, "deliveries": 4, "water_consumed": 980, "medical_consumed": 210},
        {"window": "T-30m", "response_min": 26, "deliveries": 5, "water_consumed": 1240, "medical_consumed": 285},
        {"window": "Now", "response_min": round(avg_response_min, 1), "deliveries": len(delivered) + active_vehs, "water_consumed": 1520, "medical_consumed": 360},
    ]

    return {
        "kpis": {
            "avg_response_time_min": avg_response_min,
            "delivery_success_rate_pct": success_rate,
            "vehicle_utilisation_pct": veh_util_pct,
            "total_orders": len(orders),
            "delivered_orders": len(delivered),
            "active_orders": sum(1 for o in orders if o.status in ("in_transit", "dispatched", "rerouting", "awaiting_approval")),
            "total_predicted_24h_units": sum(f.predicted_24h_need for f in forecasts),
            "critical_shortages_count": sum(1 for f in forecasts if f.hours_until_stockout < 16.0),
        },
        "supply_distribution": supply_distribution,
        "warehouse_health": warehouse_health,
        "regional_demand": regional_demand,
        "vehicle_breakdown": vehicle_breakdown,
        "response_timeline": response_timeline,
    }
