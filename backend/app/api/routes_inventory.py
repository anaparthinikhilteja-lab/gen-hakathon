from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import InventoryRecord, Supplier, SupplyItem, Warehouse
from app.schemas.domain import UpdateInventoryRequest, UserProfile

router = APIRouter(prefix="/api/inventory", tags=["Supply Chain & Inventory"])


@router.get("/warehouses")
def list_warehouses(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    warehouses = db.query(Warehouse).all()
    records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()
    result = []
    for w in warehouses:
        w_recs = [r for r in records if r.warehouse_id == w.id]
        total_avail = sum(r.quantity_available for r in w_recs)
        total_res = sum(r.reserved_quantity for r in w_recs)
        low_count = sum(1 for r in w_recs if (r.quantity_available - r.reserved_quantity) < r.reorder_point)
        result.append(
            {
                "id": w.id,
                "code": w.code,
                "name": w.name,
                "region_name": w.region_name,
                "latitude": w.latitude,
                "longitude": w.longitude,
                "capacity_units": w.capacity_units,
                "status": w.status,
                "total_available": total_avail,
                "total_reserved": total_res,
                "low_stock_count": low_count,
            }
        )
    return result


@router.get("/suppliers")
def list_suppliers(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    suppliers = db.query(Supplier).all()
    records = db.query(InventoryRecord).filter(InventoryRecord.supplier_id.is_not(None)).all()
    result = []
    for s in suppliers:
        s_recs = [r for r in records if r.supplier_id == s.id]
        result.append(
            {
                "id": s.id,
                "name": s.name,
                "category_focus": s.category_focus,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "reliability_score": s.reliability_score,
                "lead_time_hours": s.lead_time_hours,
                "contact_email": s.contact_email,
                "status": s.status,
                "total_supply_units": sum(r.quantity_available for r in s_recs),
            }
        )
    return result


@router.get("/items")
def list_supply_items(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    items = db.query(SupplyItem).all()
    return [
        {
            "id": i.id,
            "sku": i.sku,
            "name": i.name,
            "category": i.category,
            "unit": i.unit,
            "unit_weight_kg": i.unit_weight_kg,
            "per_person_daily_rate": i.per_person_daily_rate,
            "critical_threshold": i.critical_threshold,
        }
        for i in items
    ]


@router.get("/records")
def list_inventory_records(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    warehouses = {w.id: w for w in db.query(Warehouse).all()}
    suppliers = {s.id: s for s in db.query(Supplier).all()}
    items = {i.id: i for i in db.query(SupplyItem).all()}
    records = db.query(InventoryRecord).all()

    out = []
    for r in records:
        itm = items.get(r.item_id)
        wh = warehouses.get(r.warehouse_id) if r.warehouse_id else None
        sup = suppliers.get(r.supplier_id) if r.supplier_id else None
        net = max(0, r.quantity_available - r.reserved_quantity)
        out.append(
            {
                "id": r.id,
                "owner_type": "warehouse" if wh else "supplier",
                "owner_id": wh.id if wh else (sup.id if sup else ""),
                "owner_name": wh.name if wh else (sup.name if sup else ""),
                "item_id": r.item_id,
                "item_name": itm.name if itm else r.item_id,
                "sku": itm.sku if itm else "",
                "category": itm.category if itm else "",
                "unit": itm.unit if itm else "units",
                "quantity_available": r.quantity_available,
                "reserved_quantity": r.reserved_quantity,
                "net_available": net,
                "reorder_point": r.reorder_point,
                "is_low_stock": bool(wh and net < r.reorder_point),
                "last_updated": r.last_updated,
            }
        )
    return out


@router.patch("/records/{record_id}")
async def update_inventory_record(
    record_id: str,
    payload: UpdateInventoryRequest,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "logistics_manager", "supplier"])),
) -> dict[str, Any]:
    rec = db.query(InventoryRecord).filter(InventoryRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Inventory record not found")

    rec.quantity_available = payload.quantity_available
    if payload.reorder_point is not None:
        rec.reorder_point = payload.reorder_point
    db.commit()
    await ws_manager.broadcast("inventory_updated", {"record_id": record_id, "quantity_available": rec.quantity_available})
    return {"status": "updated", "id": record_id, "quantity_available": rec.quantity_available}


@router.get("/shortages")
def list_shortage_recommendations(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    warehouses = {w.id: w for w in db.query(Warehouse).all()}
    items = {i.id: i for i in db.query(SupplyItem).all()}
    records = db.query(InventoryRecord).filter(InventoryRecord.warehouse_id.is_not(None)).all()

    shortages = []
    for r in records:
        net = max(0, r.quantity_available - r.reserved_quantity)
        if net < r.reorder_point:
            wh = warehouses.get(r.warehouse_id or "")
            itm = items.get(r.item_id)
            shortages.append(
                {
                    "record_id": r.id,
                    "warehouse_id": r.warehouse_id,
                    "warehouse_name": wh.name if wh else "",
                    "item_id": r.item_id,
                    "item_name": itm.name if itm else "",
                    "net_available": net,
                    "reorder_point": r.reorder_point,
                    "recommended_replenishment_qty": max(100, (r.reorder_point * 2) - net),
                }
            )
    return shortages
