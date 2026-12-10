-- Sample SQL Seed for PostgreSQL + PostGIS (mirrors backend/app/db/seed_data.py)
INSERT INTO users (id, username, full_name, role, email) VALUES
('usr-admin', 'cmd.reyes', 'Elena Reyes (Incident Commander)', 'emergency_admin', 'reyes@aegis-swarm.org'),
('usr-log', 'mgr.patel', 'Arjun Patel (Logistics Director)', 'logistics_manager', 'patel@aegis-swarm.org'),
('usr-sup', 'sup.chen', 'Mei Chen (MedCore Depot Lead)', 'supplier', 'chen@medcore-relief.org'),
('usr-drv', 'drv.okafor', 'Samuel Okafor (Heavy Fleet Unit 01)', 'driver', 'okafor@aegis-fleet.org'),
('usr-off', 'off.garcia', 'Lucia Garcia (Field Response Officer)', 'emergency_officer', 'garcia@aegis-swarm.org')
ON CONFLICT (id) DO NOTHING;

INSERT INTO disaster_regions (
    id, code, name, hazard_type, severity, latitude, longitude, radius_km,
    center_geom, population, vulnerable_population, critical_facilities_count,
    rainfall_mm_hr, flood_level_m, wind_speed_kmh, seismic_magnitude, status, telemetry_source
) VALUES
(
    'reg-delta', 'Z-01', 'Riverhaven Delta Basin', 'flood', 'critical',
    13.0827, 80.2707, 14.5, ST_SetSRID(ST_MakePoint(80.2707, 13.0827), 4326)::geography,
    185000, 42000, 6, 84.5, 3.2, 48.0, 0.0, 'active', 'simulated'
),
(
    'reg-aurora', 'Z-02', 'Port Aurora Coastal Zone', 'cyclone', 'high',
    12.8200, 80.2200, 12.0, ST_SetSRID(ST_MakePoint(80.2200, 12.8200), 4326)::geography,
    112000, 26500, 4, 62.0, 1.9, 118.0, 0.0, 'active', 'simulated'
),
(
    'reg-highland', 'Z-03', 'Highland Ridge District', 'earthquake', 'high',
    13.1900, 79.9100, 11.0, ST_SetSRID(ST_MakePoint(79.9100, 13.1900), 4326)::geography,
    68000, 15200, 3, 18.0, 0.3, 24.0, 6.3, 'active', 'simulated'
),
(
    'reg-valley', 'Z-04', 'Metro Industrial Corridor', 'supply_disruption', 'moderate',
    12.9700, 80.0400, 9.5, ST_SetSRID(ST_MakePoint(80.0400, 12.9700), 4326)::geography,
    95000, 14800, 4, 31.0, 0.8, 35.0, 0.0, 'monitoring', 'simulated'
)
ON CONFLICT (id) DO NOTHING;
