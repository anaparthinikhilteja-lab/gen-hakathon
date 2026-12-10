-- Autonomous Emergency Response & Supply Chain Logistics Swarm
-- PostgreSQL 16 + PostGIS 3.4 Spatial Schema
-- Run automatically by docker-compose or psql -f database/schema.sql

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Role-based Users
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(64) PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    full_name VARCHAR(128) NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (role IN (
        'emergency_admin', 'logistics_manager', 'supplier', 'driver', 'emergency_officer'
    )),
    email VARCHAR(128) NOT NULL,
    assigned_entity_id VARCHAR(64),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Disaster-Affected Geographical Regions
CREATE TABLE IF NOT EXISTS disaster_regions (
    id VARCHAR(64) PRIMARY KEY,
    code VARCHAR(24) UNIQUE NOT NULL,
    name VARCHAR(128) NOT NULL,
    hazard_type VARCHAR(32) NOT NULL,
    severity VARCHAR(16) NOT NULL CHECK (severity IN ('critical', 'high', 'moderate', 'low')),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    radius_km DOUBLE PRECISION NOT NULL DEFAULT 15.0,
    center_geom GEOGRAPHY(POINT, 4326),
    impact_zone GEOGRAPHY(POLYGON, 4326),
    population INTEGER NOT NULL,
    vulnerable_population INTEGER NOT NULL DEFAULT 0,
    critical_facilities_count INTEGER NOT NULL DEFAULT 1,
    rainfall_mm_hr DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    flood_level_m DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    wind_speed_kmh DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    seismic_magnitude DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    status VARCHAR(24) NOT NULL DEFAULT 'active',
    telemetry_source VARCHAR(32) NOT NULL DEFAULT 'simulated',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_regions_geom ON disaster_regions USING GIST (center_geom);

-- 3. Emergency Alerts
CREATE TABLE IF NOT EXISTS emergency_alerts (
    id VARCHAR(64) PRIMARY KEY,
    region_id VARCHAR(64) REFERENCES disaster_regions(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    severity VARCHAR(16) NOT NULL CHECK (severity IN ('critical', 'high', 'moderate', 'low')),
    category VARCHAR(32) NOT NULL,
    source_agent VARCHAR(64) NOT NULL DEFAULT 'Emergency Monitoring Agent',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
    execution_mode VARCHAR(32) NOT NULL DEFAULT 'simulated',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Regional Warehouses
CREATE TABLE IF NOT EXISTS warehouses (
    id VARCHAR(64) PRIMARY KEY,
    code VARCHAR(24) UNIQUE NOT NULL,
    name VARCHAR(128) NOT NULL,
    region_name VARCHAR(128) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    geom GEOGRAPHY(POINT, 4326),
    capacity_units INTEGER NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'operational'
);
CREATE INDEX IF NOT EXISTS idx_warehouses_geom ON warehouses USING GIST (geom);

-- 5. Verified Relief Suppliers
CREATE TABLE IF NOT EXISTS suppliers (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    category_focus VARCHAR(128) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    geom GEOGRAPHY(POINT, 4326),
    reliability_score DOUBLE PRECISION NOT NULL DEFAULT 0.95,
    lead_time_hours DOUBLE PRECISION NOT NULL DEFAULT 4.0,
    contact_email VARCHAR(128) NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'active'
);

-- 6. Emergency Supply Master Catalog
CREATE TABLE IF NOT EXISTS supply_items (
    id VARCHAR(64) PRIMARY KEY,
    sku VARCHAR(32) UNIQUE NOT NULL,
    name VARCHAR(128) NOT NULL,
    category VARCHAR(32) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    unit_weight_kg DOUBLE PRECISION NOT NULL,
    per_person_daily_rate DOUBLE PRECISION NOT NULL,
    critical_threshold INTEGER NOT NULL
);

-- 7. Inventory Records (Warehouses & Suppliers)
CREATE TABLE IF NOT EXISTS inventory_records (
    id VARCHAR(64) PRIMARY KEY,
    warehouse_id VARCHAR(64) REFERENCES warehouses(id) ON DELETE CASCADE,
    supplier_id VARCHAR(64) REFERENCES suppliers(id) ON DELETE CASCADE,
    item_id VARCHAR(64) NOT NULL REFERENCES supply_items(id) ON DELETE CASCADE,
    quantity_available INTEGER NOT NULL DEFAULT 0,
    reserved_quantity INTEGER NOT NULL DEFAULT 0,
    reorder_point INTEGER NOT NULL DEFAULT 100,
    last_updated TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. Road Network Nodes & Segments
CREATE TABLE IF NOT EXISTS road_nodes (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    node_type VARCHAR(32) NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    geom GEOGRAPHY(POINT, 4326)
);

CREATE TABLE IF NOT EXISTS road_segments (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    from_node_id VARCHAR(64) NOT NULL REFERENCES road_nodes(id),
    to_node_id VARCHAR(64) NOT NULL REFERENCES road_nodes(id),
    distance_km DOUBLE PRECISION NOT NULL,
    base_speed_kmh DOUBLE PRECISION NOT NULL DEFAULT 55.0,
    status VARCHAR(24) NOT NULL DEFAULT 'clear' CHECK (status IN ('clear', 'congested', 'flooded', 'blocked', 'restricted')),
    hazard_penalty DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    flood_depth_m DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    waypoints_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    geom GEOGRAPHY(LINESTRING, 4326),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_road_segments_geom ON road_segments USING GIST (geom);

-- 9. Vehicles & Fleet Tracking
CREATE TABLE IF NOT EXISTS vehicles (
    id VARCHAR(64) PRIMARY KEY,
    callsign VARCHAR(32) UNIQUE NOT NULL,
    vehicle_type VARCHAR(32) NOT NULL,
    capacity_kg INTEGER NOT NULL,
    clearance_m DOUBLE PRECISION NOT NULL DEFAULT 0.4,
    driver_name VARCHAR(128) NOT NULL,
    driver_phone VARCHAR(32) NOT NULL,
    home_warehouse_id VARCHAR(64) REFERENCES warehouses(id),
    current_lat DOUBLE PRECISION NOT NULL,
    current_lng DOUBLE PRECISION NOT NULL,
    geom GEOGRAPHY(POINT, 4326),
    status VARCHAR(24) NOT NULL DEFAULT 'available',
    active_order_id VARCHAR(64),
    route_waypoints_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    route_progress_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    fuel_pct DOUBLE PRECISION NOT NULL DEFAULT 95.0,
    eta_minutes INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 10. Relief Orders
CREATE TABLE IF NOT EXISTS relief_orders (
    id VARCHAR(64) PRIMARY KEY,
    order_code VARCHAR(32) UNIQUE NOT NULL,
    region_id VARCHAR(64) NOT NULL REFERENCES disaster_regions(id),
    destination_name VARCHAR(128) NOT NULL,
    destination_type VARCHAR(32) NOT NULL,
    dest_lat DOUBLE PRECISION NOT NULL,
    dest_lng DOUBLE PRECISION NOT NULL,
    priority VARCHAR(16) NOT NULL CHECK (priority IN ('critical', 'high', 'medium', 'low')),
    status VARCHAR(32) NOT NULL,
    items_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    total_weight_kg DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    source_warehouse_id VARCHAR(64) REFERENCES warehouses(id),
    source_supplier_id VARCHAR(64) REFERENCES suppliers(id),
    assigned_vehicle_id VARCHAR(64) REFERENCES vehicles(id),
    route_segment_ids_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    route_waypoints_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    estimated_distance_km DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    estimated_duration_min INTEGER NOT NULL DEFAULT 0,
    execution_mode VARCHAR(32) NOT NULL DEFAULT 'simulated',
    created_by_role VARCHAR(32) NOT NULL,
    approved_by VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    delivered_at TIMESTAMPTZ
);

-- 11. Human-in-the-Loop Governance Approvals
CREATE TABLE IF NOT EXISTS human_approvals (
    id VARCHAR(64) PRIMARY KEY,
    action_type VARCHAR(32) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    impact_level VARCHAR(16) NOT NULL CHECK (impact_level IN ('critical', 'high')),
    requested_by_agent VARCHAR(64) NOT NULL,
    related_order_id VARCHAR(64),
    related_warehouse_id VARCHAR(64),
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(16) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    decision_by VARCHAR(64),
    decision_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    decided_at TIMESTAMPTZ
);

-- 12. Multi-Agent Observability & Audit Tables
CREATE TABLE IF NOT EXISTS agent_states (
    agent_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(64) NOT NULL,
    role_summary TEXT NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'idle',
    current_task TEXT NOT NULL DEFAULT 'Standby',
    tasks_completed INTEGER NOT NULL DEFAULT 0,
    warnings_count INTEGER NOT NULL DEFAULT 0,
    last_run_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS agent_messages (
    id VARCHAR(64) PRIMARY KEY,
    workflow_run_id VARCHAR(64) NOT NULL,
    sender_agent VARCHAR(64) NOT NULL,
    receiver_agent VARCHAR(64) NOT NULL,
    message_type VARCHAR(32) NOT NULL,
    summary TEXT NOT NULL,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence DOUBLE PRECISION NOT NULL DEFAULT 0.9,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_decisions (
    id VARCHAR(64) PRIMARY KEY,
    workflow_run_id VARCHAR(64) NOT NULL,
    agent_name VARCHAR(64) NOT NULL,
    decision_title VARCHAR(200) NOT NULL,
    reasoning TEXT NOT NULL,
    factors_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    confidence_score DOUBLE PRECISION NOT NULL DEFAULT 0.9,
    execution_mode VARCHAR(32) NOT NULL DEFAULT 'simulated',
    status VARCHAR(24) NOT NULL DEFAULT 'executed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS demand_forecasts (
    id VARCHAR(64) PRIMARY KEY,
    region_id VARCHAR(64) NOT NULL REFERENCES disaster_regions(id) ON DELETE CASCADE,
    item_id VARCHAR(64) NOT NULL REFERENCES supply_items(id) ON DELETE CASCADE,
    predicted_24h_need INTEGER NOT NULL,
    predicted_72h_need INTEGER NOT NULL,
    current_regional_stock INTEGER NOT NULL,
    hours_until_stockout DOUBLE PRECISION NOT NULL,
    priority_score DOUBLE PRECISION NOT NULL,
    rationale TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
