from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.db.models import (
    AgentDecision,
    AgentMessage,
    AgentState,
    DemandForecast,
    DisasterRegion,
    EmergencyAlert,
    HumanApproval,
    InventoryRecord,
    ReliefOrder,
    RoadNode,
    RoadSegment,
    Supplier,
    SupplyItem,
    User,
    Vehicle,
    Warehouse,
)


def seed_database(db: Session, force_reset: bool = False) -> None:
    """Populate realistic emergency response & supply chain logistics scenario."""
    if force_reset:
        for model in [
            DemandForecast,
            AgentDecision,
            AgentMessage,
            AgentState,
            HumanApproval,
            ReliefOrder,
            Vehicle,
            RoadSegment,
            RoadNode,
            InventoryRecord,
            SupplyItem,
            Supplier,
            Warehouse,
            EmergencyAlert,
            DisasterRegion,
            User,
        ]:
            db.query(model).delete()
        db.commit()

    if db.query(DisasterRegion).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Role-Based Users
    users = [
        User(id="usr-admin", username="cmd.reyes", full_name="Elena Reyes (Incident Commander)", role="emergency_admin", email="reyes@aegis-swarm.org"),
        User(id="usr-log", username="mgr.patel", full_name="Arjun Patel (Logistics Director)", role="logistics_manager", email="patel@aegis-swarm.org"),
        User(id="usr-sup", username="sup.chen", full_name="Mei Chen (MedCore Depot Lead)", role="supplier", email="chen@medcore-relief.org", assigned_entity_id="sup-medcore"),
        User(id="usr-drv", username="drv.okafor", full_name="Samuel Okafor (AEGIS-TRK-01)", role="driver", email="okafor@aegis-fleet.org", assigned_entity_id="veh-01"),
        User(id="usr-off", username="off.garcia", full_name="Lucia Garcia (Field Response Officer)", role="emergency_officer", email="garcia@aegis-swarm.org"),
    ]
    db.add_all(users)

    # 2. Disaster-Affected Regions (>=3 regions with diverse hazards)
    regions = [
        DisasterRegion(
            id="reg-delta",
            code="Z-01",
            name="Riverhaven Delta Basin",
            hazard_type="flood",
            severity="critical",
            latitude=13.0827,
            longitude=80.2707,
            radius_km=8.5,
            population=185000,
            vulnerable_population=42000,
            critical_facilities_count=6,
            rainfall_mm_hr=86.4,
            flood_level_m=3.1,
            wind_speed_kmh=48.0,
            seismic_magnitude=0.0,
            status="active",
            telemetry_source="simulated",
            updated_at=now,
        ),
        DisasterRegion(
            id="reg-aurora",
            code="Z-02",
            name="Port Aurora Coastal Zone",
            hazard_type="cyclone",
            severity="high",
            latitude=12.8250,
            longitude=80.2250,
            radius_km=7.8,
            population=112000,
            vulnerable_population=26500,
            critical_facilities_count=4,
            rainfall_mm_hr=64.0,
            flood_level_m=1.8,
            wind_speed_kmh=118.0,
            seismic_magnitude=0.0,
            status="active",
            telemetry_source="simulated",
            updated_at=now,
        ),
        DisasterRegion(
            id="reg-highland",
            code="Z-03",
            name="Highland Ridge District",
            hazard_type="earthquake",
            severity="high",
            latitude=13.1850,
            longitude=79.9050,
            radius_km=7.2,
            population=68000,
            vulnerable_population=15200,
            critical_facilities_count=3,
            rainfall_mm_hr=16.5,
            flood_level_m=0.3,
            wind_speed_kmh=24.0,
            seismic_magnitude=6.3,
            status="active",
            telemetry_source="simulated",
            updated_at=now,
        ),
        DisasterRegion(
            id="reg-valley",
            code="Z-04",
            name="Metro Industrial Corridor",
            hazard_type="supply_disruption",
            severity="moderate",
            latitude=12.9720,
            longitude=80.0450,
            radius_km=6.5,
            population=95000,
            vulnerable_population=14800,
            critical_facilities_count=4,
            rainfall_mm_hr=32.0,
            flood_level_m=0.7,
            wind_speed_kmh=35.0,
            seismic_magnitude=0.0,
            status="monitoring",
            telemetry_source="simulated",
            updated_at=now,
        ),
    ]
    db.add_all(regions)

    # 3. Initial Emergency Alerts
    alerts = [
        EmergencyAlert(
            id="alt-01",
            region_id="reg-delta",
            title="CRITICAL FLASH FLOOD — Riverhaven Delta Basin (3.1m surge)",
            description="River gauge breached red mark. Delta General Hospital & 4 evacuation shelters require immediate drinking water, trauma kits, and backup generators.",
            severity="critical",
            category="flood",
            source_agent="Emergency Monitoring Agent",
            created_at=now - timedelta(minutes=18),
        ),
        EmergencyAlert(
            id="alt-02",
            region_id="reg-aurora",
            title="CYCLONE GALE & STORM SURGE — Port Aurora Coastal Zone",
            description="Sustained winds at 118 km/h. Coastal Causeway Bridge submerged (2.4m); high-clearance 4x4 or amphibious routing required.",
            severity="high",
            category="weather",
            source_agent="Emergency Monitoring Agent",
            created_at=now - timedelta(minutes=14),
        ),
        EmergencyAlert(
            id="alt-03",
            region_id="reg-highland",
            title="M6.3 SEISMIC AFTERSHOCK — Highland Ridge Rockslide Risk",
            description="West Mountain Pass experiencing debris blockage; Ridge Field Clinic reports trauma kit depletion within 9 hours.",
            severity="high",
            category="infrastructure",
            source_agent="Route Optimisation Agent",
            created_at=now - timedelta(minutes=11),
        ),
        EmergencyAlert(
            id="alt-04",
            region_id="reg-valley",
            title="SUPPLY SHORTAGE WARNING — Cold-Chain Insulin & Trauma Kits",
            description="South Bay Depot stock dipped below safety threshold after initial coastal dispatches. Replenishment PO queued for human approval.",
            severity="moderate",
            category="shortage",
            source_agent="Supply Inventory Agent",
            created_at=now - timedelta(minutes=7),
        ),
    ]
    db.add_all(alerts)

    # 4. Warehouses
    warehouses = [
        Warehouse(id="wh-central", code="WH-01", name="Central Strategic Hub", region_name="Metro Core", latitude=13.0350, longitude=80.1400, capacity_units=25000, status="operational"),
        Warehouse(id="wh-west", code="WH-02", name="West Ridge Logistics Park", region_name="West Sector", latitude=13.1050, longitude=79.9600, capacity_units=18000, status="operational"),
        Warehouse(id="wh-south", code="WH-03", name="South Bay Relief Depot", region_name="South Corridor", latitude=12.8950, longitude=80.1050, capacity_units=15000, status="congested"),
        Warehouse(id="wh-north", code="WH-04", name="North Perimeter Staging Base", region_name="North Ring", latitude=13.2100, longitude=80.1950, capacity_units=16000, status="operational"),
    ]
    db.add_all(warehouses)

    # 5. Suppliers
    suppliers = [
        Supplier(id="sup-medcore", name="MedCore Emergency Pharma", category_focus="Medicines & Trauma Kits", latitude=13.0550, longitude=80.0950, reliability_score=0.98, lead_time_hours=2.5, contact_email="dispatch@medcore-relief.org", status="active"),
        Supplier(id="sup-aquapure", name="AquaPure Hydration Systems", category_focus="Drinking Water & Purification", latitude=12.9300, longitude=80.0100, reliability_score=0.96, lead_time_hours=3.0, contact_email="ops@aquapure-relief.org", status="active"),
        Supplier(id="sup-nutri", name="NutriPack Disaster Rations", category_focus="Food Rations & Dry Goods", latitude=13.1450, longitude=80.0700, reliability_score=0.94, lead_time_hours=3.5, contact_email="supply@nutripack.org", status="active"),
        Supplier(id="sup-gridpower", name="VoltAid Shelter & Power", category_focus="Generators, Blankets & Tents", latitude=12.9900, longitude=79.9100, reliability_score=0.95, lead_time_hours=4.0, contact_email="relief@voltaid.org", status="active"),
    ]
    db.add_all(suppliers)

    # 6. Supply Master Catalog
    items = [
        SupplyItem(id="item-water", sku="SUP-WTR-10L", name="Potable Drinking Water (10L)", category="water", unit="jerrycans", unit_weight_kg=10.5, per_person_daily_rate=0.35, critical_threshold=800),
        SupplyItem(id="item-food", sku="SUP-MRE-12", name="Emergency Meal Rations (MRE Case)", category="food", unit="cases", unit_weight_kg=6.0, per_person_daily_rate=0.40, critical_threshold=600),
        SupplyItem(id="item-medkit", sku="MED-TRM-01", name="Trauma & First-Aid Medical Kits", category="medical_kits", unit="kits", unit_weight_kg=4.5, per_person_daily_rate=0.04, critical_threshold=200),
        SupplyItem(id="item-medicine", sku="MED-CLD-02", name="Essential Medicines & Cold-Chain", category="medicine", unit="packs", unit_weight_kg=3.0, per_person_daily_rate=0.03, critical_threshold=180),
        SupplyItem(id="item-blanket", sku="SHL-BLK-10", name="Thermal Emergency Blankets (10pk)", category="blankets", unit="bundles", unit_weight_kg=5.0, per_person_daily_rate=0.12, critical_threshold=300),
        SupplyItem(id="item-tent", sku="SHL-TNT-04", name="All-Weather Relief Shelter Tents", category="shelter", unit="tents", unit_weight_kg=28.0, per_person_daily_rate=0.018, critical_threshold=90),
        SupplyItem(id="item-purify", sku="SAN-TAB-50", name="Water Purification Tablet Kits", category="sanitation", unit="boxes", unit_weight_kg=1.2, per_person_daily_rate=0.05, critical_threshold=250),
        SupplyItem(id="item-gen", sku="PWR-GEN-5K", name="Portable 5kW Relief Generators", category="power", unit="units", unit_weight_kg=65.0, per_person_daily_rate=0.0015, critical_threshold=20),
    ]
    db.add_all(items)

    # 7. Warehouse & Supplier Inventory
    wh_stock = {
        "wh-central": {
            "item-water": (2800, 320, 900),
            "item-food": (2200, 250, 750),
            "item-medkit": (620, 80, 220),
            "item-medicine": (480, 60, 180),
            "item-blanket": (1100, 120, 350),
            "item-tent": (210, 30, 80),
            "item-purify": (940, 100, 300),
            "item-gen": (42, 6, 15),
        },
        "wh-west": {
            "item-water": (1950, 200, 700),
            "item-food": (1600, 180, 600),
            "item-medkit": (410, 50, 180),
            "item-medicine": (290, 40, 150),
            "item-blanket": (850, 90, 250),
            "item-tent": (180, 20, 70),
            "item-purify": (620, 50, 200),
            "item-gen": (28, 4, 12),
        },
        "wh-south": {
            "item-water": (680, 190, 750),      # Low stock triggers replenishment!
            "item-food": (890, 140, 600),
            "item-medkit": (145, 45, 200),      # Low stock!
            "item-medicine": (95, 30, 160),     # Low stock!
            "item-blanket": (420, 60, 250),
            "item-tent": (75, 15, 70),
            "item-purify": (390, 40, 200),
            "item-gen": (14, 4, 15),            # Low stock!
        },
        "wh-north": {
            "item-water": (2100, 150, 700),
            "item-food": (1750, 160, 600),
            "item-medkit": (540, 40, 180),
            "item-medicine": (380, 30, 150),
            "item-blanket": (920, 50, 260),
            "item-tent": (160, 15, 60),
            "item-purify": (710, 50, 200),
            "item-gen": (31, 3, 12),
        },
    }
    inv_records = []
    idx = 1
    for wh_id, mapping in wh_stock.items():
        for item_id, (qty, res, rop) in mapping.items():
            inv_records.append(
                InventoryRecord(
                    id=f"inv-wh-{idx:03d}",
                    warehouse_id=wh_id,
                    supplier_id=None,
                    item_id=item_id,
                    quantity_available=qty,
                    reserved_quantity=res,
                    reorder_point=rop,
                    last_updated=now,
                )
            )
            idx += 1

    sup_stock = {
        "sup-medcore": {"item-medkit": 1400, "item-medicine": 1200, "item-purify": 800},
        "sup-aquapure": {"item-water": 8500, "item-purify": 3200},
        "sup-nutri": {"item-food": 6400, "item-water": 2400},
        "sup-gridpower": {"item-gen": 110, "item-tent": 540, "item-blanket": 2800},
    }
    s_idx = 1
    for sup_id, mapping in sup_stock.items():
        for item_id, qty in mapping.items():
            inv_records.append(
                InventoryRecord(
                    id=f"inv-sup-{s_idx:03d}",
                    warehouse_id=None,
                    supplier_id=sup_id,
                    item_id=item_id,
                    quantity_available=qty,
                    reserved_quantity=0,
                    reorder_point=200,
                    last_updated=now,
                )
            )
            s_idx += 1
    db.add_all(inv_records)

    # 8. Road Network Nodes & Segments (rich connected topology with alternate bypasses)
    nodes = [
        RoadNode(id="nd-wh-central", name="Central Strategic Hub", node_type="warehouse", latitude=13.0350, longitude=80.1400),
        RoadNode(id="nd-wh-west", name="West Ridge Logistics Park", node_type="warehouse", latitude=13.1050, longitude=79.9600),
        RoadNode(id="nd-wh-south", name="South Bay Relief Depot", node_type="warehouse", latitude=12.8950, longitude=80.1050),
        RoadNode(id="nd-wh-north", name="North Perimeter Staging Base", node_type="warehouse", latitude=13.2100, longitude=80.1950),
        RoadNode(id="nd-junc-inner", name="Metro Inner Ring Junction", node_type="junction", latitude=13.0450, longitude=80.1950),
        RoadNode(id="nd-junc-elevated", name="Inland Elevated Viaduct", node_type="junction", latitude=12.9750, longitude=80.1650),
        RoadNode(id="nd-junc-northlink", name="North Ring Expressway Node", node_type="junction", latitude=13.1500, longitude=80.2200),
        RoadNode(id="nd-junc-valley", name="Metro Industrial Junction", node_type="region", latitude=12.9720, longitude=80.0450),
        RoadNode(id="nd-reg-delta", name="Riverhaven Delta Hospital Hub", node_type="region", latitude=13.0827, longitude=80.2707),
        RoadNode(id="nd-reg-aurora", name="Port Aurora Coastal Shelter", node_type="region", latitude=12.8250, longitude=80.2250),
        RoadNode(id="nd-reg-highland", name="Highland Ridge Field Clinic", node_type="region", latitude=13.1850, longitude=79.9050),
        RoadNode(id="nd-junc-ridgepass", name="West Foothill Bypass", node_type="junction", latitude=13.1750, longitude=80.0400),
    ]
    db.add_all(nodes)

    node_coords = {n.id: (n.latitude, n.longitude) for n in nodes}

    def seg(sid: str, name: str, a: str, b: str, dist: float, spd: float, st: str, pen: float, depth: float, mid: list[list[float]] | None = None) -> RoadSegment:
        pa = [node_coords[a][0], node_coords[a][1]]
        pb = [node_coords[b][0], node_coords[b][1]]
        pts = [pa] + (mid or []) + [pb]
        return RoadSegment(
            id=sid,
            name=name,
            from_node_id=a,
            to_node_id=b,
            distance_km=dist,
            base_speed_kmh=spd,
            status=st,
            hazard_penalty=pen,
            flood_depth_m=depth,
            waypoints_json=pts,
            updated_at=now,
        )

    segments = [
        seg("seg-01", "Central Arterial Hwy", "nd-wh-central", "nd-junc-inner", 7.2, 60.0, "clear", 1.0, 0.0, [[13.0400, 80.1680]]),
        seg("seg-02", "Delta Direct Causeway", "nd-junc-inner", "nd-reg-delta", 9.6, 50.0, "flooded", 2.1, 0.9, [[13.0630, 80.2330]]),
        seg("seg-03", "North Ring Expressway", "nd-wh-north", "nd-junc-northlink", 8.1, 70.0, "clear", 1.0, 0.0, [[13.1820, 80.2100]]),
        seg("seg-04", "Elevated Riverfront Flyover", "nd-junc-northlink", "nd-reg-delta", 9.4, 65.0, "clear", 1.05, 0.1, [[13.1180, 80.2480]]),
        seg("seg-05", "Central-North Connector", "nd-wh-central", "nd-junc-northlink", 15.8, 65.0, "clear", 1.0, 0.0, [[13.0950, 80.1750]]),
        seg("seg-06", "Coastal Causeway Bridge", "nd-reg-delta", "nd-reg-aurora", 29.5, 55.0, "blocked", 99.0, 2.4, [[12.9600, 80.2580]]),
        seg("seg-07", "Central-Elevated Viaduct", "nd-wh-central", "nd-junc-elevated", 8.4, 60.0, "clear", 1.0, 0.0, [[13.0050, 80.1520]]),
        seg("seg-08", "Aurora Inland Bypass", "nd-junc-elevated", "nd-reg-aurora", 18.2, 55.0, "congested", 1.35, 0.35, [[12.9050, 80.1950]]),
        seg("seg-09", "South Bay Coastal Spur", "nd-wh-south", "nd-reg-aurora", 15.6, 50.0, "flooded", 1.85, 0.85, [[12.8580, 80.1650]]),
        seg("seg-10", "South-Elevated Link", "nd-wh-south", "nd-junc-elevated", 11.4, 60.0, "clear", 1.0, 0.0, [[12.9350, 80.1350]]),
        seg("seg-11", "Industrial Corridor East", "nd-junc-valley", "nd-wh-central", 12.6, 55.0, "congested", 1.25, 0.2, [[13.0050, 80.0950]]),
        seg("seg-12", "South-Valley Trunk", "nd-wh-south", "nd-junc-valley", 11.2, 60.0, "clear", 1.0, 0.0, [[12.9300, 80.0720]]),
        seg("seg-13", "West Ridge Expressway", "nd-wh-west", "nd-junc-valley", 17.8, 65.0, "clear", 1.0, 0.0, [[13.0350, 80.0020]]),
        seg("seg-14", "West Mountain Pass", "nd-wh-west", "nd-reg-highland", 11.2, 45.0, "restricted", 3.5, 0.0, [[13.1450, 79.9320]]),
        seg("seg-15", "Foothill Bypass Link", "nd-wh-west", "nd-junc-ridgepass", 12.4, 60.0, "clear", 1.0, 0.0, [[13.1400, 79.9980]]),
        seg("seg-16", "Highland Safe Corridor", "nd-junc-ridgepass", "nd-reg-highland", 15.1, 55.0, "clear", 1.05, 0.0, [[13.1820, 79.9720]]),
        seg("seg-17", "North-Foothill Highway", "nd-wh-north", "nd-junc-ridgepass", 17.6, 65.0, "clear", 1.0, 0.0, [[13.1950, 80.1180]]),
        seg("seg-18", "Inner-Elevated Link", "nd-junc-inner", "nd-junc-elevated", 9.0, 55.0, "clear", 1.0, 0.0, [[13.0100, 80.1800]]),
    ]
    db.add_all(segments)

    # 9. Vehicles & Live Telemetry
    route_trk01 = [[13.0350, 80.1400], [13.0950, 80.1750], [13.1500, 80.2200], [13.1180, 80.2480], [13.0827, 80.2707]]
    route_4x4_02 = [[12.8950, 80.1050], [12.8580, 80.1650], [12.8250, 80.2250]]

    vehicles = [
        Vehicle(
            id="veh-01",
            callsign="AEGIS-TRK-01",
            vehicle_type="heavy_truck",
            capacity_kg=12000,
            clearance_m=0.55,
            driver_name="Samuel Okafor",
            driver_phone="+1-555-0141",
            home_warehouse_id="wh-central",
            current_lat=13.1050,
            current_lng=80.1840,
            status="en_route",
            active_order_id="ord-01",
            route_waypoints_json=route_trk01,
            route_progress_pct=38.0,
            fuel_pct=84.0,
            eta_minutes=19,
            updated_at=now,
        ),
        Vehicle(
            id="veh-02",
            callsign="AEGIS-4X4-02",
            vehicle_type="high_clearance_4x4",
            capacity_kg=4500,
            clearance_m=1.25,
            driver_name="Priya Nair",
            driver_phone="+1-555-0142",
            home_warehouse_id="wh-south",
            current_lat=12.8720,
            current_lng=80.1410,
            status="en_route",
            active_order_id="ord-02",
            route_waypoints_json=route_4x4_02,
            route_progress_pct=42.0,
            fuel_pct=78.0,
            eta_minutes=14,
            updated_at=now,
        ),
        Vehicle(
            id="veh-03",
            callsign="AEGIS-MED-03",
            vehicle_type="medical_van",
            capacity_kg=3200,
            clearance_m=0.45,
            driver_name="Mateo Alvarez",
            driver_phone="+1-555-0143",
            home_warehouse_id="wh-central",
            current_lat=13.0350,
            current_lng=80.1400,
            status="available",
            fuel_pct=96.0,
            eta_minutes=0,
            updated_at=now,
        ),
        Vehicle(
            id="veh-04",
            callsign="AEGIS-AMB-04",
            vehicle_type="amphibious_carrier",
            capacity_kg=6000,
            clearance_m=2.50,
            driver_name="Hannah Lindqvist",
            driver_phone="+1-555-0144",
            home_warehouse_id="wh-south",
            current_lat=12.8950,
            current_lng=80.1050,
            status="available",
            fuel_pct=92.0,
            eta_minutes=0,
            updated_at=now,
        ),
        Vehicle(
            id="veh-05",
            callsign="AEGIS-TRK-05",
            vehicle_type="heavy_truck",
            capacity_kg=14000,
            clearance_m=0.60,
            driver_name="Tariq Mansour",
            driver_phone="+1-555-0145",
            home_warehouse_id="wh-west",
            current_lat=13.1050,
            current_lng=79.9600,
            status="available",
            fuel_pct=91.0,
            eta_minutes=0,
            updated_at=now,
        ),
        Vehicle(
            id="veh-06",
            callsign="AEGIS-AIR-06",
            vehicle_type="cargo_drone",
            capacity_kg=1800,
            clearance_m=99.0,
            driver_name="Capt. Elena Vance",
            driver_phone="+1-555-0146",
            home_warehouse_id="wh-north",
            current_lat=13.2100,
            current_lng=80.1950,
            status="available",
            fuel_pct=98.0,
            eta_minutes=0,
            updated_at=now,
        ),
    ]
    db.add_all(vehicles)

    # 10. Relief Orders (active, awaiting approval, pending matching, delivered)
    orders = [
        ReliefOrder(
            id="ord-01",
            order_code="RLF-2026-0101",
            region_id="reg-delta",
            destination_name="Delta General Hospital",
            destination_type="hospital",
            dest_lat=13.0827,
            dest_lng=80.2707,
            priority="critical",
            status="in_transit",
            items_json=[
                {"item_id": "item-water", "item_name": "Potable Drinking Water (10L)", "quantity_requested": 320, "quantity_allocated": 320},
                {"item_id": "item-medkit", "item_name": "Trauma & First-Aid Medical Kits", "quantity_requested": 80, "quantity_allocated": 80},
                {"item_id": "item-gen", "item_name": "Portable 5kW Relief Generators", "quantity_requested": 6, "quantity_allocated": 6},
            ],
            total_weight_kg=4110.0,
            source_warehouse_id="wh-central",
            assigned_vehicle_id="veh-01",
            route_segment_ids_json=["seg-05", "seg-04"],
            route_waypoints_json=route_trk01,
            estimated_distance_km=25.2,
            estimated_duration_min=28,
            execution_mode="human_approved",
            created_by_role="emergency_officer",
            approved_by="Elena Reyes (Incident Commander)",
            created_at=now - timedelta(minutes=22),
        ),
        ReliefOrder(
            id="ord-02",
            order_code="RLF-2026-0102",
            region_id="reg-aurora",
            destination_name="Port Aurora Coastal Shelter #1",
            destination_type="shelter",
            dest_lat=12.8250,
            dest_lng=80.2250,
            priority="critical",
            status="in_transit",
            items_json=[
                {"item_id": "item-water", "item_name": "Potable Drinking Water (10L)", "quantity_requested": 190, "quantity_allocated": 190},
                {"item_id": "item-food", "item_name": "Emergency Meal Rations (MRE Case)", "quantity_requested": 140, "quantity_allocated": 140},
                {"item_id": "item-blanket", "item_name": "Thermal Emergency Blankets (10pk)", "quantity_requested": 60, "quantity_allocated": 60},
            ],
            total_weight_kg=3135.0,
            source_warehouse_id="wh-south",
            assigned_vehicle_id="veh-02",
            route_segment_ids_json=["seg-09"],
            route_waypoints_json=route_4x4_02,
            estimated_distance_km=15.6,
            estimated_duration_min=22,
            execution_mode="human_approved",
            created_by_role="emergency_admin",
            approved_by="Arjun Patel (Logistics Director)",
            created_at=now - timedelta(minutes=16),
        ),
        ReliefOrder(
            id="ord-03",
            order_code="RLF-2026-0103",
            region_id="reg-highland",
            destination_name="Highland Ridge Field Clinic",
            destination_type="hospital",
            dest_lat=13.1850,
            dest_lng=79.9050,
            priority="high",
            status="awaiting_approval",
            items_json=[
                {"item_id": "item-medkit", "item_name": "Trauma & First-Aid Medical Kits", "quantity_requested": 95, "quantity_allocated": 95},
                {"item_id": "item-medicine", "item_name": "Essential Medicines & Cold-Chain", "quantity_requested": 60, "quantity_allocated": 60},
                {"item_id": "item-tent", "item_name": "All-Weather Relief Shelter Tents", "quantity_requested": 24, "quantity_allocated": 24},
            ],
            total_weight_kg=1279.5,
            source_warehouse_id="wh-west",
            assigned_vehicle_id="veh-05",
            route_segment_ids_json=["seg-15", "seg-16"],
            route_waypoints_json=[[13.1050, 79.9600], [13.1400, 79.9980], [13.1750, 80.0400], [13.1820, 79.9720], [13.1850, 79.9050]],
            estimated_distance_km=27.5,
            estimated_duration_min=31,
            execution_mode="requires_human_approval",
            created_by_role="emergency_officer",
            created_at=now - timedelta(minutes=8),
        ),
        ReliefOrder(
            id="ord-04",
            order_code="RLF-2026-0104",
            region_id="reg-valley",
            destination_name="Metro Industrial Evacuation Hub",
            destination_type="distribution_camp",
            dest_lat=12.9720,
            dest_lng=80.0450,
            priority="medium",
            status="pending_matching",
            items_json=[
                {"item_id": "item-water", "item_name": "Potable Drinking Water (10L)", "quantity_requested": 150, "quantity_allocated": 0},
                {"item_id": "item-food", "item_name": "Emergency Meal Rations (MRE Case)", "quantity_requested": 120, "quantity_allocated": 0},
            ],
            total_weight_kg=2295.0,
            execution_mode="simulated",
            created_by_role="emergency_officer",
            created_at=now - timedelta(minutes=4),
        ),
        ReliefOrder(
            id="ord-05",
            order_code="RLF-2026-0098",
            region_id="reg-delta",
            destination_name="North Delta Community Shelter",
            destination_type="shelter",
            dest_lat=13.0950,
            dest_lng=80.2550,
            priority="high",
            status="delivered",
            items_json=[
                {"item_id": "item-food", "item_name": "Emergency Meal Rations (MRE Case)", "quantity_requested": 220, "quantity_allocated": 220},
                {"item_id": "item-purify", "item_name": "Water Purification Tablet Kits", "quantity_requested": 160, "quantity_allocated": 160},
            ],
            total_weight_kg=1512.0,
            source_warehouse_id="wh-north",
            assigned_vehicle_id="veh-06",
            estimated_distance_km=16.5,
            estimated_duration_min=19,
            execution_mode="human_approved",
            created_by_role="emergency_admin",
            approved_by="Elena Reyes (Incident Commander)",
            created_at=now - timedelta(minutes=75),
            delivered_at=now - timedelta(minutes=42),
        ),
        ReliefOrder(
            id="ord-06",
            order_code="RLF-2026-0099",
            region_id="reg-highland",
            destination_name="Highland Ridge Relief Camp B",
            destination_type="distribution_camp",
            dest_lat=13.1780,
            dest_lng=79.9200,
            priority="high",
            status="delivered",
            items_json=[
                {"item_id": "item-blanket", "item_name": "Thermal Emergency Blankets (10pk)", "quantity_requested": 180, "quantity_allocated": 180},
                {"item_id": "item-tent", "item_name": "All-Weather Relief Shelter Tents", "quantity_requested": 35, "quantity_allocated": 35},
            ],
            total_weight_kg=1880.0,
            source_warehouse_id="wh-west",
            assigned_vehicle_id="veh-05",
            estimated_distance_km=24.0,
            estimated_duration_min=27,
            execution_mode="human_approved",
            created_by_role="logistics_manager",
            approved_by="Arjun Patel (Logistics Director)",
            created_at=now - timedelta(minutes=95),
            delivered_at=now - timedelta(minutes=56),
        ),
    ]
    db.add_all(orders)

    # 11. Human-in-the-Loop Approval Requests
    approvals = [
        HumanApproval(
            id="apr-01",
            action_type="dispatch_commitment",
            title="Approve Highland Ridge Convoy Dispatch (RLF-2026-0103)",
            description="Logistics Agent proposes dispatching AEGIS-TRK-05 (14t Heavy Truck) from West Ridge Hub via Foothill Bypass (27.5 km, avoiding restricted West Mountain Pass after M6.3 tremor).",
            impact_level="high",
            requested_by_agent="Multi-Agent Orchestrator",
            related_order_id="ord-03",
            related_warehouse_id="wh-west",
            payload_json={"order_id": "ord-03", "vehicle_id": "veh-05", "warehouse_id": "wh-west", "route_segments": ["seg-15", "seg-16"]},
            status="pending",
            created_at=now - timedelta(minutes=8),
        ),
        HumanApproval(
            id="apr-02",
            action_type="supplier_purchase",
            title="Authorize MedCore Emergency Replenishment PO (#PO-4419)",
            description="South Bay Relief Depot fell below safety stock for Trauma Kits (145/200) and Cold-Chain Medicines (95/160). Supply Inventory Agent recommends purchasing 350 Trauma Kits & 300 Cold-Chain Packs from MedCore Emergency Pharma.",
            impact_level="critical",
            requested_by_agent="Supply Inventory Agent",
            related_warehouse_id="wh-south",
            payload_json={"supplier_id": "sup-medcore", "warehouse_id": "wh-south", "items": [{"item_id": "item-medkit", "qty": 350}, {"item_id": "item-medicine", "qty": 300}], "estimated_cost_usd": 48200},
            status="pending",
            created_at=now - timedelta(minutes=6),
        ),
    ]
    db.add_all(approvals)

    # 12. 6 Specialized AI Agents
    agents = [
        AgentState(
            agent_id="emergency_monitoring",
            name="Emergency Monitoring Agent",
            role_summary="Monitors weather telemetry, flood gauges, seismic sensors, and flags high-risk zones.",
            status="monitoring",
            current_task="Tracking Riverhaven Delta rainfall (86.4 mm/hr) & Cyclone gale surge",
            tasks_completed=14,
            warnings_count=2,
            last_run_at=now - timedelta(minutes=2),
        ),
        AgentState(
            agent_id="demand_prediction",
            name="Demand Prediction Agent",
            role_summary="Forecasts 24h/72h relief demand using population density, vulnerability, and burn rate.",
            status="idle",
            current_task="Updated 72h critical stockout horizons across 4 active regions",
            tasks_completed=11,
            warnings_count=1,
            last_run_at=now - timedelta(minutes=3),
        ),
        AgentState(
            agent_id="supply_inventory",
            name="Supply Inventory Agent",
            role_summary="Tracks warehouse & supplier stock, detects shortages, and matches supply to demand.",
            status="idle",
            current_task="Flagged South Bay Depot trauma & cold-chain deficit; queued PO-4419",
            tasks_completed=13,
            warnings_count=3,
            last_run_at=now - timedelta(minutes=3),
        ),
        AgentState(
            agent_id="route_optimisation",
            name="Route Optimisation Agent",
            role_summary="Evaluates road segments, flood depths, and computes safety-weighted optimal routes.",
            status="monitoring",
            current_task="Rerouted Delta convoys onto Elevated Riverfront Flyover (Coastal Bridge blocked)",
            tasks_completed=16,
            warnings_count=2,
            last_run_at=now - timedelta(minutes=2),
        ),
        AgentState(
            agent_id="logistics_coordination",
            name="Logistics Coordination Agent",
            role_summary="Matches vehicle capacity & flood clearance to orders while preventing duplicate dispatches.",
            status="coordinating",
            current_task="Tracking AEGIS-TRK-01 & AEGIS-4X4-02 active dispatches",
            tasks_completed=12,
            warnings_count=0,
            last_run_at=now - timedelta(minutes=2),
        ),
        AgentState(
            agent_id="multi_agent_orchestrator",
            name="Multi-Agent Orchestrator",
            role_summary="Coordinates LangGraph swarm workflow, resolves agent conflicts, and escalates HITL gates.",
            status="awaiting_human",
            current_task="2 high-impact decisions awaiting Emergency Administrator approval",
            tasks_completed=9,
            warnings_count=1,
            last_run_at=now - timedelta(minutes=2),
        ),
    ]
    db.add_all(agents)

    # 13. Initial Inter-Agent Messages & Explainable Decisions
    msgs = [
        AgentMessage(
            id="msg-01",
            workflow_run_id="run-init-001",
            sender_agent="Emergency Monitoring Agent",
            receiver_agent="Demand Prediction Agent",
            message_type="alert",
            summary="Riverhaven Delta Basin escalated to CRITICAL (rainfall 86.4 mm/hr, flood 3.1m, 42,000 vulnerable residents).",
            confidence=0.96,
            created_at=now - timedelta(minutes=12),
        ),
        AgentMessage(
            id="msg-02",
            workflow_run_id="run-init-001",
            sender_agent="Demand Prediction Agent",
            receiver_agent="Supply Inventory Agent",
            message_type="forecast",
            summary="Projected 24h emergency gap: 18,400L water, 1,240 trauma kits across Delta & Port Aurora.",
            confidence=0.93,
            created_at=now - timedelta(minutes=11),
        ),
        AgentMessage(
            id="msg-03",
            workflow_run_id="run-init-001",
            sender_agent="Route Optimisation Agent",
            receiver_agent="Logistics Coordination Agent",
            message_type="route_plan",
            summary="Coastal Causeway Bridge BLOCKED (2.4m flood). Assigned Inland Elevated Bypass & Elevated Riverfront Flyover.",
            confidence=0.95,
            created_at=now - timedelta(minutes=9),
        ),
        AgentMessage(
            id="msg-04",
            workflow_run_id="run-init-001",
            sender_agent="Logistics Coordination Agent",
            receiver_agent="Multi-Agent Orchestrator",
            message_type="conflict_resolution",
            summary="West Mountain Pass restricted after M6.3 earthquake; rerouted AEGIS-TRK-05 via Foothill Bypass (+11 min, 98% safety score).",
            confidence=0.94,
            created_at=now - timedelta(minutes=8),
        ),
    ]
    db.add_all(msgs)

    decisions = [
        AgentDecision(
            id="dec-01",
            workflow_run_id="run-init-001",
            agent_name="Route Optimisation Agent",
            decision_title="Excluded Coastal Causeway Bridge & Delta Direct Causeway for Standard Trucks",
            reasoning="Coastal Causeway Bridge flood depth (2.4m) exceeds all ground vehicle limits. Elevated Riverfront Flyover provides 98% passability with only +4.2 km detour.",
            factors_json={"blocked_segment": "seg-06", "flood_depth_m": 2.4, "selected_corridor": "Elevated Riverfront Flyover"},
            confidence_score=0.95,
            execution_mode="simulated",
            status="executed",
            created_at=now - timedelta(minutes=9),
        ),
        AgentDecision(
            id="dec-02",
            workflow_run_id="run-init-001",
            agent_name="Multi-Agent Orchestrator",
            decision_title="Escalated Highland Ridge Dispatch & MedCore Purchase Order for Human Approval",
            reasoning="Safety policy requires human sign-off on post-seismic dispatch commitments and emergency supplier purchase orders exceeding $25,000.",
            factors_json={"pending_approvals": ["apr-01", "apr-02"], "policy": "HITL_SAFETY_AND_PROCUREMENT"},
            confidence_score=0.97,
            execution_mode="requires_human_approval",
            status="pending_human",
            created_at=now - timedelta(minutes=6),
        ),
    ]
    db.add_all(decisions)

    # 14. Demand Forecasts
    forecasts = [
        DemandForecast(id="fc-01", region_id="reg-delta", item_id="item-water", predicted_24h_need=2950, predicted_72h_need=8400, current_regional_stock=1820, hours_until_stockout=14.8, priority_score=96.0, rationale="Critical flood contamination driving 1.6x potable water surge across 6 facilities."),
        DemandForecast(id="fc-02", region_id="reg-delta", item_id="item-medkit", predicted_24h_need=420, predicted_72h_need=1150, current_regional_stock=190, hours_until_stockout=10.8, priority_score=94.0, rationale="High-density flood injuries & hospital trauma inflow."),
        DemandForecast(id="fc-03", region_id="reg-aurora", item_id="item-food", predicted_24h_need=1950, predicted_72h_need=5400, current_regional_stock=1100, hours_until_stockout=13.5, priority_score=88.0, rationale="Cyclone shelter occupancy at 89% across coastal shelters."),
        DemandForecast(id="fc-04", region_id="reg-highland", item_id="item-tent", predicted_24h_need=140, predicted_72h_need=320, current_regional_stock=55, hours_until_stockout=9.4, priority_score=91.0, rationale="M6.3 structural displacement requires immediate all-weather shelter tents."),
        DemandForecast(id="fc-05", region_id="reg-valley", item_id="item-medicine", predicted_24h_need=240, predicted_72h_need=680, current_regional_stock=165, hours_until_stockout=16.5, priority_score=74.0, rationale="Moderate corridor disruption delaying scheduled pharmacy replenishment."),
    ]
    db.add_all(forecasts)

    db.commit()
