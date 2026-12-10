export type UserRole =
  | 'emergency_admin'
  | 'logistics_manager'
  | 'supplier'
  | 'driver'
  | 'emergency_officer';

export type SeverityLevel = 'critical' | 'high' | 'moderate' | 'low';

export interface UserProfile {
  id: string;
  username: string;
  full_name: string;
  role: UserRole;
  email: string;
  assigned_entity_id?: string | null;
  permissions?: string[];
}

export interface DashboardSummary {
  total_active_emergencies: number;
  affected_regions_count: number;
  available_supply_units: number;
  low_stock_alerts: number;
  active_delivery_vehicles: number;
  total_vehicles: number;
  pending_relief_orders: number;
  completed_deliveries: number;
  critical_alerts_count: number;
  pending_human_approvals: number;
  simulation_mode: string;
  redis_mode: string;
  weather_mode: string;
  last_swarm_run_at: string | null;
}

export interface DisasterRegion {
  id: string;
  code: string;
  name: string;
  hazard_type: string;
  severity: SeverityLevel;
  latitude: number;
  longitude: number;
  radius_km: number;
  population: number;
  vulnerable_population: number;
  critical_facilities_count: number;
  rainfall_mm_hr: number;
  flood_level_m: number;
  wind_speed_kmh: number;
  seismic_magnitude: number;
  status: string;
  telemetry_source: string;
  updated_at: string;
}

export interface EmergencyAlert {
  id: string;
  region_id: string | null;
  title: string;
  description: string;
  severity: SeverityLevel;
  category: string;
  source_agent: string;
  is_active: boolean;
  acknowledged: boolean;
  execution_mode: string;
  created_at: string;
}

export interface Warehouse {
  id: string;
  code: string;
  name: string;
  region_name: string;
  latitude: number;
  longitude: number;
  capacity_units: number;
  status: string;
  total_available: number;
  total_reserved: number;
  low_stock_count: number;
}

export interface Supplier {
  id: string;
  name: string;
  category_focus: string;
  latitude: number;
  longitude: number;
  reliability_score: number;
  lead_time_hours: number;
  contact_email: string;
  status: string;
  total_supply_units: number;
}

export interface SupplyItem {
  id: string;
  sku: string;
  name: string;
  category: string;
  unit: string;
  unit_weight_kg: number;
  per_person_daily_rate: number;
  critical_threshold: number;
}

export interface InventoryRecord {
  id: string;
  owner_type: 'warehouse' | 'supplier';
  owner_id: string;
  owner_name: string;
  item_id: string;
  item_name: string;
  sku: string;
  category: string;
  unit: string;
  quantity_available: number;
  reserved_quantity: number;
  net_available: number;
  reorder_point: number;
  is_low_stock: boolean;
  last_updated: string;
}

export interface RoadNode {
  id: string;
  name: string;
  node_type: string;
  latitude: number;
  longitude: number;
}

export interface RoadSegment {
  id: string;
  name: string;
  from_node_id: string;
  to_node_id: string;
  distance_km: number;
  base_speed_kmh: number;
  status: 'clear' | 'congested' | 'flooded' | 'blocked' | 'restricted';
  hazard_penalty: number;
  flood_depth_m: number;
  waypoints: [number, number][];
}

export interface Vehicle {
  id: string;
  callsign: string;
  vehicle_type: string;
  capacity_kg: number;
  clearance_m: number;
  driver_name: string;
  driver_phone: string;
  home_warehouse_id: string | null;
  home_warehouse_name: string;
  current_lat: number;
  current_lng: number;
  status: string;
  active_order_id: string | null;
  active_order_code: string | null;
  active_destination: string | null;
  route_waypoints: [number, number][];
  route_progress_pct: number;
  fuel_pct: number;
  eta_minutes: number;
  updated_at: string;
}

export interface OrderItemLine {
  item_id: string;
  item_name: string;
  quantity_requested: number;
  quantity_allocated: number;
}

export interface ReliefOrder {
  id: string;
  order_code: string;
  region_id: string;
  region_name: string;
  destination_name: string;
  destination_type: string;
  dest_lat: number;
  dest_lng: number;
  priority: 'critical' | 'high' | 'medium' | 'low';
  status: string;
  items: OrderItemLine[];
  total_weight_kg: number;
  source_warehouse_id: string | null;
  source_warehouse_name: string | null;
  assigned_vehicle_id: string | null;
  assigned_vehicle_callsign: string | null;
  route_segment_ids: string[];
  route_waypoints: [number, number][];
  estimated_distance_km: number;
  estimated_duration_min: number;
  execution_mode: string;
  created_by_role: string;
  approved_by: string | null;
  created_at: string;
  delivered_at: string | null;
}

export interface HumanApproval {
  id: string;
  action_type: string;
  title: string;
  description: string;
  impact_level: 'critical' | 'high';
  requested_by_agent: string;
  related_order_id: string | null;
  related_warehouse_id: string | null;
  payload: Record<string, unknown>;
  status: 'pending' | 'approved' | 'rejected';
  decision_by: string | null;
  decision_note: string | null;
  created_at: string;
  decided_at: string | null;
}

export interface AgentState {
  agent_id: string;
  name: string;
  role_summary: string;
  status: string;
  current_task: string;
  tasks_completed: number;
  warnings_count: number;
  last_run_at: string | null;
}

export interface AgentMessage {
  id: string;
  workflow_run_id: string;
  sender_agent: string;
  receiver_agent: string;
  message_type: string;
  summary: string;
  payload: Record<string, unknown>;
  confidence: number;
  created_at: string;
}

export interface AgentDecision {
  id: string;
  workflow_run_id: string;
  agent_name: string;
  decision_title: string;
  reasoning: string;
  factors: Record<string, unknown>;
  confidence_score: number;
  execution_mode: string;
  status: string;
  created_at: string;
}

export interface DemandForecast {
  id: string;
  region_id: string;
  region_name: string;
  item_id: string;
  item_name: string;
  predicted_24h_need: number;
  predicted_72h_need: number;
  current_regional_stock: number;
  hours_until_stockout: number;
  priority_score: number;
  rationale: string;
}

export interface AnalyticsOverview {
  kpis: {
    avg_response_time_min: number;
    delivery_success_rate_pct: number;
    vehicle_utilisation_pct: number;
    total_orders: number;
    delivered_orders: number;
    active_orders: number;
    total_predicted_24h_units: number;
    critical_shortages_count: number;
  };
  supply_distribution: { category: string; units: number }[];
  warehouse_health: {
    warehouse: string;
    name: string;
    available: number;
    reserved: number;
    low_stock_items: number;
  }[];
  regional_demand: {
    region: string;
    code: string;
    severity: SeverityLevel;
    predicted_24h: number;
    predicted_72h: number;
    regional_stock: number;
    min_hours_until_stockout: number;
  }[];
  vehicle_breakdown: {
    callsign: string;
    type: string;
    status: string;
    capacity_kg: number;
    progress_pct: number;
    fuel_pct: number;
  }[];
  response_timeline: {
    window: string;
    response_min: number;
    deliveries: number;
    water_consumed: number;
    medical_consumed: number;
  }[];
}
