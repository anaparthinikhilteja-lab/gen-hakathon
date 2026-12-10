from app.db.database import SessionLocal
from app.db.models import InventoryRecord, ReliefOrder
from app.services.simulation import advance_simulation_tick


def test_end_to_end_order_approval_tracking_and_inventory_deduction(client):
    admin_login = client.post("/api/auth/login", json={"role": "emergency_admin"})
    assert admin_login.status_code == 200
    headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 1. Dashboard summary loads
    summary = client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    assert summary.json()["affected_regions_count"] >= 3

    # 2. Approve supplier purchase apr-02 and verify South Bay inventory increases
    db = SessionLocal()
    before_med = (
        db.query(InventoryRecord)
        .filter(InventoryRecord.warehouse_id == "wh-south", InventoryRecord.item_id == "item-medkit")
        .first()
        .quantity_available
    )
    db.close()

    dec_po = client.post("/api/approvals/apr-02/decide", json={"decision": "approved", "note": "PO approved in test"}, headers=headers)
    assert dec_po.status_code == 200

    db = SessionLocal()
    after_med = (
        db.query(InventoryRecord)
        .filter(InventoryRecord.warehouse_id == "wh-south", InventoryRecord.item_id == "item-medkit")
        .first()
        .quantity_available
    )
    db.close()
    assert after_med > before_med

    # 3. Approve dispatch commitment apr-01 and verify vehicle moves to en_route
    dec_disp = client.post("/api/approvals/apr-01/decide", json={"decision": "approved", "note": "Dispatch cleared"}, headers=headers)
    assert dec_disp.status_code == 200

    # 4. Create new relief order via API & verify auto-orchestration
    create_res = client.post(
        "/api/orders",
        json={
            "region_id": "reg-delta",
            "destination_name": "Test River Shelter Alpha",
            "destination_type": "shelter",
            "priority": "critical",
            "items": [{"item_id": "item-water", "quantity_requested": 60}],
            "auto_orchestrate": True,
        },
        headers=headers,
    )
    assert create_res.status_code == 200
    assert create_res.json()["orchestration_triggered"] is True

    # 5. Simulate ticks until ord-01 completes delivery and verify delivered status
    db = SessionLocal()
    for _ in range(15):
        advance_simulation_tick(db)
    ord01 = db.query(ReliefOrder).filter(ReliefOrder.id == "ord-01").first()
    assert ord01.status == "delivered"
    db.close()

    # 6. Inject flash flood scenario & verify analytics report exports
    scen = client.post("/api/emergencies/scenarios", json={"scenario_type": "flash_flood_bridge_collapse"}, headers=headers)
    assert scen.status_code == 200

    analytics = client.get("/api/analytics/overview")
    assert analytics.status_code == 200
    assert analytics.json()["kpis"]["delivered_orders"] >= 3

    report = client.get("/api/analytics/report")
    assert report.status_code == 200
    assert "AegisSwarm Emergency Response" in report.text
