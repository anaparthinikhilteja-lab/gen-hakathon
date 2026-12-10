import uuid
from typing import Any
from sqlalchemy.orm import Session
from app.agents.state import SwarmState, emit_agent_message, record_agent_decision, record_agent_status
from app.db.models import HumanApproval, InventoryRecord, ReliefOrder, Supplier, SupplyItem, Warehouse
from app.integrations.routing import haversine_km

AGENT_ID = "supply_inventory"
AGENT_NAME = "Supply Inventory Agent"


def run_supply_inventory(db: Session, state: SwarmState) -> SwarmState:
    run_id = state["workflow_run_id"]
    record_agent_status(db, AGENT_ID, "analyzing", "Checking warehouse stock & matching open orders")

    warehouses = {w.id: w for w in db.query(Warehouse).all()}
    suppliers = {s.id: s for s in db.query(Supplier).all()}
    items = {i.id: i for i in db.query(SupplyItem).all()}
    wh_records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()
    sup_records = db.query(InventoryRecord).filter(InventoryRecord.supplier_id.is_not(None)).all()

    # 1. Detect warehouse shortages & generate replenishment proposals (deduped against pending approvals)
    pending_po_whs = {
        a.related_warehouse_id
        for a in db.query(HumanApproval)
        .filter(HumanApproval.action_type == "supplier_purchase", HumanApproval.status == "pending")
        .all()
    }

    shortages_by_wh: dict[str, list[dict[str, Any]]] = {}
    for rec in wh_records:
        net_avail = max(0, rec.quantity_available - rec.reserved_quantity)
        if net_avail < rec.reorder_point and rec.warehouse_id:
            shortages_by_wh.setdefault(rec.warehouse_id, []).append(
                {
                    "item_id": rec.item_id,
                    "item_name": items[rec.item_id].name if rec.item_id in items else rec.item_id,
                    "net_available": net_avail,
                    "reorder_point": rec.reorder_point,
                    "recommended_qty": max(100, (rec.reorder_point * 2) - net_avail),
                }
            )

    replenishments: list[dict[str, Any]] = []
    for wh_id, short_list in shortages_by_wh.items():
        wh = warehouses.get(wh_id)
        if not wh:
            continue
        # Find best supplier with matching stock
        best_sup = None
        for sup_rec in sup_records:
            if sup_rec.item_id == short_list[0]["item_id"] and sup_rec.quantity_available >= short_list[0]["recommended_qty"]:
                best_sup = suppliers.get(sup_rec.supplier_id or "")
                break
        if not best_sup and suppliers:
            best_sup = next(iter(suppliers.values()))

        prop = {
            "warehouse_id": wh_id,
            "warehouse_name": wh.name,
            "supplier_id": best_sup.id if best_sup else None,
            "supplier_name": best_sup.name if best_sup else "Regional Reserve",
            "shortages": short_list,
            "already_queued": wh_id in pending_po_whs,
        }
        replenishments.append(prop)

        if wh_id not in pending_po_whs and best_sup:
            item_summary = ", ".join(f"{s['recommended_qty']}x {s['item_name']}" for s in short_list[:3])
            est_cost = sum(s["recommended_qty"] * 45 for s in short_list)
            apr = HumanApproval(
                id=f"apr-{uuid.uuid4().hex[:8]}",
                action_type="supplier_purchase",
                title=f"Authorize Replenishment PO for {wh.name}",
                description=(
                    f"{wh.name} dropped below reorder threshold on {len(short_list)} item(s). "
                    f"Supply Inventory Agent recommends procuring {item_summary} from {best_sup.name}."
                ),
                impact_level="critical" if len(short_list) >= 2 else "high",
                requested_by_agent=AGENT_NAME,
                related_warehouse_id=wh_id,
                payload_json={
                    "supplier_id": best_sup.id,
                    "warehouse_id": wh_id,
                    "items": [{"item_id": s["item_id"], "qty": s["recommended_qty"]} for s in short_list],
                    "estimated_cost_usd": est_cost,
                },
                status="pending",
            )
            db.add(apr)
            pending_po_whs.add(wh_id)

    # 2. Match pending_matching relief orders with best warehouse stock
    pending_orders = db.query(ReliefOrder).filter(ReliefOrder.status == "pending_matching").all()
    matches: list[dict[str, Any]] = []

    for order in pending_orders:
        # Score warehouses by stock coverage + proximity
        best_wh = None
        best_score = -1.0
        best_coverage = 0.0

        for wh_id, wh in warehouses.items():
            wh_inv = {r.item_id: max(0, r.quantity_available - r.reserved_quantity) for r in wh_records if r.warehouse_id == wh_id}
            req_items = order.items_json or []
            if not req_items:
                continue
            covered_ratio_sum = 0.0
            for req in req_items:
                req_qty = int(req.get("quantity_requested", 0))
                avail = wh_inv.get(req.get("item_id", ""), 0)
                covered_ratio_sum += min(1.0, avail / max(1, req_qty))
            coverage = covered_ratio_sum / len(req_items)
            dist = haversine_km(wh.latitude, wh.longitude, order.dest_lat, order.dest_lng)
            score = coverage * 100.0 - dist * 0.6 + (8.0 if wh.status == "operational" else 0.0)
            if score > best_score:
                best_score = score
                best_wh = wh
                best_coverage = coverage

        if best_wh:
            wh_inv_recs = {r.item_id: r for r in wh_records if r.warehouse_id == best_wh.id}
            updated_items = []
            total_wt = 0.0
            for req in order.items_json or []:
                iid = req["item_id"]
                req_qty = int(req["quantity_requested"])
                rec = wh_inv_recs.get(iid)
                avail = max(0, rec.quantity_available - rec.reserved_quantity) if rec else 0
                alloc = min(req_qty, avail)
                updated_items.append(
                    {
                        "item_id": iid,
                        "item_name": req.get("item_name", items[iid].name if iid in items else iid),
                        "quantity_requested": req_qty,
                        "quantity_allocated": alloc,
                    }
                )
                unit_wt = items[iid].unit_weight_kg if iid in items else 5.0
                total_wt += alloc * unit_wt

            order.items_json = updated_items
            order.source_warehouse_id = best_wh.id
            order.total_weight_kg = round(total_wt, 1)
            matches.append(
                {
                    "order_id": order.id,
                    "order_code": order.order_code,
                    "warehouse_id": best_wh.id,
                    "warehouse_name": best_wh.name,
                    "coverage_pct": round(best_coverage * 100.0, 1),
                    "split_needed": best_coverage < 1.0,
                }
            )

    messages = list(state.get("agent_messages", []))
    decisions = list(state.get("decisions", []))

    messages.append(
        emit_agent_message(
            db,
            run_id,
            AGENT_NAME,
            "Route Optimisation Agent",
            "inventory_match",
            f"Matched {len(matches)} relief order(s) to regional hubs; flagged {len(shortages_by_wh)} warehouse(s) with low stock for human-approved replenishment.",
            {"matches": matches, "shortage_warehouses": list(shortages_by_wh.keys())},
            confidence=0.94,
        )
    )
    decisions.append(
        record_agent_decision(
            db,
            run_id,
            AGENT_NAME,
            f"Inventory Audit & Order Allocation ({len(matches)} matched, {len(shortages_by_wh)} low-stock alerts)",
            "Compared net warehouse availability (on-hand minus reserved) against regional reorder thresholds and matched open orders to nearest high-coverage hubs.",
            {"matched_orders": [m["order_code"] for m in matches], "shortage_warehouses": list(shortages_by_wh.keys())},
            confidence=0.94,
            execution_mode="requires_human_approval" if replenishments else "simulated",
        )
    )

    record_agent_status(
        db,
        AGENT_ID,
        "idle",
        f"Matched {len(matches)} order(s); monitoring {len(shortages_by_wh)} low-stock hub(s)",
        increment_tasks=1,
        increment_warnings=len(shortages_by_wh),
    )
    db.flush()

    return {
        **state,
        "inventory_matches": matches,
        "replenishment_proposals": replenishments,
        "agent_messages": messages,
        "decisions": decisions,
    }
