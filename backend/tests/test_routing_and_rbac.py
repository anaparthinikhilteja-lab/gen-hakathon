from app.db.database import SessionLocal
from app.db.models import RoadNode, RoadSegment
from app.integrations.routing import calculate_optimal_route


def test_route_avoids_blocked_and_deep_flood_segments():
    db = SessionLocal()
    try:
        nodes = db.query(RoadNode).all()
        segments = db.query(RoadSegment).all()

        # Standard truck (0.55m clearance) going from Central Hub to Delta must avoid Delta Direct Causeway (0.9m flood)
        res = calculate_optimal_route(13.0350, 80.1400, 13.0827, 80.2707, nodes, segments, vehicle_clearance_m=0.55)
        assert res.feasible is True
        assert "seg-02" not in res.segment_ids  # flooded 0.9m > 0.55m
        assert len(res.waypoints) >= 3

        # Aerial drone bypasses ground blockages completely
        air_res = calculate_optimal_route(13.0350, 80.1400, 13.0827, 80.2707, nodes, segments, vehicle_clearance_m=99.0)
        assert air_res.feasible is True
        assert air_res.safety_score == 99.0
    finally:
        db.close()


def test_rbac_enforcement_across_roles(client):
    # Driver cannot approve human approvals or inject scenarios
    drv_login = client.post("/api/auth/login", json={"role": "driver"})
    assert drv_login.status_code == 200
    drv_token = drv_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {drv_token}"}

    res = client.post("/api/emergencies/scenarios", json={"scenario_type": "medical_surge"}, headers=headers)
    assert res.status_code == 403

    res_apr = client.post("/api/approvals/apr-01/decide", json={"decision": "approved"}, headers=headers)
    assert res_apr.status_code == 403

    # Supplier cannot approve dispatch commitments, only supplier_purchase
    sup_login = client.post("/api/auth/login", json={"role": "supplier"})
    assert sup_login.status_code == 200
    sup_token = sup_login.json()["access_token"]
    res_sup_dispatch = client.post(
        "/api/approvals/apr-01/decide",
        json={"decision": "approved"},
        headers={"Authorization": f"Bearer {sup_token}"},
    )
    assert res_sup_dispatch.status_code == 403
