import {
  AgentDecision,
  AgentMessage,
  AgentState,
  AnalyticsOverview,
  DashboardSummary,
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
  UserProfile,
  UserRole,
  Vehicle,
  Warehouse,
} from '../types/domain';

const API_BASE = import.meta.env.VITE_API_URL || '';

let authToken: string | null = localStorage.getItem('aegis_token');

export function setAuthToken(token: string | null) {
  authToken = token;
  if (token) {
    localStorage.setItem('aegis_token', token);
  } else {
    localStorage.removeItem('aegis_token');
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body.detail) detail = body.detail;
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }

  if (res.headers.get('content-type')?.includes('text/plain')) {
    return (await res.text()) as unknown as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  listRoles: () => request<UserProfile[]>('/api/auth/roles'),
  loginRole: (role: UserRole) =>
    request<{ access_token: string; user: UserProfile; permissions: string[] }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ role }),
    }),
  getSummary: () => request<DashboardSummary>('/api/dashboard/summary'),
  getRegions: () => request<DisasterRegion[]>('/api/emergencies/regions'),
  getAlerts: () => request<EmergencyAlert[]>('/api/emergencies/alerts'),
  ackAlert: (id: string) => request<{ status: string }>(`/api/emergencies/alerts/${id}/ack`, { method: 'POST' }),
  getRoads: () => request<{ nodes: RoadNode[]; segments: RoadSegment[] }>('/api/emergencies/roads'),
  updateRoadStatus: (id: string, status: RoadSegment['status'], flood_depth_m?: number) =>
    request<{ status: string }>(`/api/emergencies/roads/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status, flood_depth_m }),
    }),
  previewRoute: (payload: {
    origin_lat: number;
    origin_lng: number;
    dest_lat: number;
    dest_lng: number;
    vehicle_clearance_m: number;
  }) =>
    request<{
      feasible: boolean;
      segment_ids: string[];
      segment_names: string[];
      waypoints: [number, number][];
      distance_km: number;
      duration_min: number;
      safety_score: number;
      avoided_hazards: string[];
      reason: string;
    }>('/api/emergencies/route-preview', { method: 'POST', body: JSON.stringify(payload) }),
  injectScenario: (scenario_type: string, region_id?: string) =>
    request<{ status: string; result: Record<string, unknown> }>('/api/emergencies/scenarios', {
      method: 'POST',
      body: JSON.stringify({ scenario_type, region_id }),
    }),
  getWarehouses: () => request<Warehouse[]>('/api/inventory/warehouses'),
  getSuppliers: () => request<Supplier[]>('/api/inventory/suppliers'),
  getSupplyItems: () => request<SupplyItem[]>('/api/inventory/items'),
  getInventoryRecords: () => request<InventoryRecord[]>('/api/inventory/records'),
  updateInventoryRecord: (id: string, quantity_available: number, reorder_point?: number) =>
    request<{ status: string }>(`/api/inventory/records/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ quantity_available, reorder_point }),
    }),
  getVehicles: () => request<Vehicle[]>('/api/vehicles'),
  registerVehicle: (payload: {
    callsign: string;
    vehicle_type: string;
    capacity_kg: number;
    clearance_m: number;
    driver_name: string;
    driver_phone: string;
    home_warehouse_id: string;
  }) => request<{ status: string; id: string }>('/api/vehicles', { method: 'POST', body: JSON.stringify(payload) }),
  updateVehicleStatus: (id: string, status: string) =>
    request<{ status: string }>(`/api/vehicles/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  getOrders: () => request<ReliefOrder[]>('/api/orders'),
  createOrder: (payload: {
    region_id: string;
    destination_name: string;
    destination_type: string;
    priority: string;
    items: { item_id: string; quantity_requested: number }[];
    auto_orchestrate: boolean;
  }) => request<{ status: string; order_code: string; swarm_summary?: string }>('/api/orders', { method: 'POST', body: JSON.stringify(payload) }),
  assignOrder: (orderId: string, vehicle_id: string, warehouse_id?: string) =>
    request<{ status: string }>(`/api/orders/${orderId}/assign`, {
      method: 'POST',
      body: JSON.stringify({ vehicle_id, warehouse_id }),
    }),
  failOrder: (orderId: string) => request<{ status: string }>(`/api/orders/${orderId}/fail`, { method: 'PATCH' }),
  getAgents: () => request<AgentState[]>('/api/agents'),
  getAgentMessages: () => request<AgentMessage[]>('/api/agents/messages'),
  getAgentDecisions: () => request<AgentDecision[]>('/api/agents/decisions'),
  getDemandForecasts: () => request<DemandForecast[]>('/api/agents/forecasts'),
  runSwarm: () =>
    request<{
      status: string;
      workflow_run_id: string;
      orchestrator_summary: string;
      dispatch_proposals_count: number;
      route_updates_count: number;
    }>('/api/agents/run', { method: 'POST' }),
  getApprovals: () => request<HumanApproval[]>('/api/approvals'),
  decideApproval: (id: string, decision: 'approved' | 'rejected', note?: string) =>
    request<{ status: string; execution_summary: string }>(`/api/approvals/${id}/decide`, {
      method: 'POST',
      body: JSON.stringify({ decision, note }),
    }),
  getAnalytics: () => request<AnalyticsOverview>('/api/analytics/overview'),
  exportReport: () => request<string>('/api/analytics/report'),
};

export function getWebSocketUrl(): string {
  const apiUrl = import.meta.env.VITE_API_URL;
  if (apiUrl) {
    return apiUrl.replace(/^http/, 'ws') + '/ws/live';
  }
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws/live`;
}
