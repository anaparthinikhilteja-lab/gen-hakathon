import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { api, getWebSocketUrl, setAuthToken } from '../services/api';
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

export interface ToastNotice {
  id: string;
  title: string;
  detail: string;
  tone: 'info' | 'success' | 'warning' | 'error';
}

interface SwarmContextValue {
  loading: boolean;
  busyAction: string | null;
  wsConnected: boolean;
  currentUser: UserProfile | null;
  availableRoles: UserProfile[];
  summary: DashboardSummary | null;
  regions: DisasterRegion[];
  alerts: EmergencyAlert[];
  warehouses: Warehouse[];
  suppliers: Supplier[];
  supplyItems: SupplyItem[];
  inventory: InventoryRecord[];
  roadNodes: RoadNode[];
  roadSegments: RoadSegment[];
  vehicles: Vehicle[];
  orders: ReliefOrder[];
  agents: AgentState[];
  agentMessages: AgentMessage[];
  agentDecisions: AgentDecision[];
  forecasts: DemandForecast[];
  approvals: HumanApproval[];
  analytics: AnalyticsOverview | null;
  toasts: ToastNotice[];
  dismissToast: (id: string) => void;
  pushToast: (title: string, detail: string, tone?: ToastNotice['tone']) => void;
  switchRole: (role: UserRole) => Promise<void>;
  refreshAll: () => Promise<void>;
  runSwarmWorkflow: () => Promise<void>;
  triggerScenario: (scenarioType: string, regionId?: string) => Promise<void>;
  decideApproval: (id: string, decision: 'approved' | 'rejected', note?: string) => Promise<void>;
  hasPermission: (perm: string) => boolean;
}

const SwarmContext = createContext<SwarmContextValue | undefined>(undefined);

export const SwarmProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [wsConnected, setWsConnected] = useState(false);

  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null);
  const [availableRoles, setAvailableRoles] = useState<UserProfile[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [regions, setRegions] = useState<DisasterRegion[]>([]);
  const [alerts, setAlerts] = useState<EmergencyAlert[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [supplyItems, setSupplyItems] = useState<SupplyItem[]>([]);
  const [inventory, setInventory] = useState<InventoryRecord[]>([]);
  const [roadNodes, setRoadNodes] = useState<RoadNode[]>([]);
  const [roadSegments, setRoadSegments] = useState<RoadSegment[]>([]);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [orders, setOrders] = useState<ReliefOrder[]>([]);
  const [agents, setAgents] = useState<AgentState[]>([]);
  const [agentMessages, setAgentMessages] = useState<AgentMessage[]>([]);
  const [agentDecisions, setAgentDecisions] = useState<AgentDecision[]>([]);
  const [forecasts, setForecasts] = useState<DemandForecast[]>([]);
  const [approvals, setApprovals] = useState<HumanApproval[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [toasts, setToasts] = useState<ToastNotice[]>([]);

  const wsRef = useRef<WebSocket | null>(null);

  const dismissToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const pushToast = useCallback((title: string, detail: string, tone: ToastNotice['tone'] = 'info') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [{ id, title, detail, tone }, ...prev].slice(0, 5));
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5500);
  }, []);

  const refreshAll = useCallback(async () => {
    try {
      const [
        sumRes,
        regRes,
        altRes,
        whRes,
        supRes,
        itmRes,
        invRes,
        roadRes,
        vehRes,
        ordRes,
        agRes,
        msgRes,
        decRes,
        fcRes,
        aprRes,
        anaRes,
      ] = await Promise.all([
        api.getSummary(),
        api.getRegions(),
        api.getAlerts(),
        api.getWarehouses(),
        api.getSuppliers(),
        api.getSupplyItems(),
        api.getInventoryRecords(),
        api.getRoads(),
        api.getVehicles(),
        api.getOrders(),
        api.getAgents(),
        api.getAgentMessages(),
        api.getAgentDecisions(),
        api.getDemandForecasts(),
        api.getApprovals(),
        api.getAnalytics(),
      ]);
      setSummary(sumRes);
      setRegions(regRes);
      setAlerts(altRes);
      setWarehouses(whRes);
      setSuppliers(supRes);
      setSupplyItems(itmRes);
      setInventory(invRes);
      setRoadNodes(roadRes.nodes);
      setRoadSegments(roadRes.segments);
      setVehicles(vehRes);
      setOrders(ordRes);
      setAgents(agRes);
      setAgentMessages(msgRes);
      setAgentDecisions(decRes);
      setForecasts(fcRes);
      setApprovals(aprRes);
      setAnalytics(anaRes);
    } catch (err) {
      console.error('Failed to sync state:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const switchRole = useCallback(
    async (role: UserRole) => {
      try {
        const res = await api.loginRole(role);
        setAuthToken(res.access_token);
        setCurrentUser({ ...res.user, permissions: res.permissions });
        pushToast('Role Session Active', `Authenticated as ${res.user.full_name}`, 'info');
      } catch (err: unknown) {
        pushToast('Role Switch Error', err instanceof Error ? err.message : 'Auth failed', 'error');
      }
    },
    [pushToast]
  );

  // Initial bootstrap: roles, default Emergency Admin session, full state fetch
  useEffect(() => {
    const init = async () => {
      try {
        const roles = await api.listRoles();
        setAvailableRoles(roles);
        const savedRole = (localStorage.getItem('aegis_role') as UserRole) || 'emergency_admin';
        const login = await api.loginRole(savedRole);
        setAuthToken(login.access_token);
        setCurrentUser({ ...login.user, permissions: login.permissions });
      } catch (err) {
        console.error('Auth init failed:', err);
      }
      await refreshAll();
    };
    init();
  }, [refreshAll]);

  useEffect(() => {
    if (currentUser?.role) {
      localStorage.setItem('aegis_role', currentUser.role);
    }
  }, [currentUser]);

  // Real-time WebSocket subscription + resilient fallback refresh
  useEffect(() => {
    let closed = false;
    let reconnectTimer: number | undefined;

    const connectWs = () => {
      if (closed) return;
      try {
        const ws = new WebSocket(getWebSocketUrl());
        wsRef.current = ws;

        ws.onopen = () => {
          setWsConnected(true);
        };
        ws.onmessage = (evt) => {
          try {
            const payload = JSON.parse(evt.data);
            if (payload.event === 'simulation_tick') {
              const completed = payload.data?.completed_orders as string[] | undefined;
              if (completed && completed.length > 0) {
                pushToast('Delivery Completed', `${completed.join(', ')} dropped off; warehouse inventory updated.`, 'success');
              }
              refreshAll();
            } else if (
              ['swarm_completed', 'scenario_injected', 'approval_decided', 'order_created', 'order_dispatched', 'road_updated', 'inventory_updated', 'vehicle_updated'].includes(
                payload.event
              )
            ) {
              refreshAll();
            }
          } catch {
            // ignore malformed frame
          }
        };
        ws.onclose = () => {
          setWsConnected(false);
          if (!closed) {
            reconnectTimer = window.setTimeout(connectWs, 3500);
          }
        };
        ws.onerror = () => {
          setWsConnected(false);
        };
      } catch {
        setWsConnected(false);
      }
    };

    connectWs();
    const poll = window.setInterval(refreshAll, 8000);
    return () => {
      closed = true;
      window.clearInterval(poll);
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [pushToast, refreshAll]);

  const runSwarmWorkflow = useCallback(async () => {
    setBusyAction('swarm');
    try {
      const res = await api.runSwarm();
      pushToast('Multi-Agent Swarm Cycle Complete', res.orchestrator_summary, 'success');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Swarm Execution Blocked', err instanceof Error ? err.message : 'Execution failed', 'error');
    } finally {
      setBusyAction(null);
    }
  }, [pushToast, refreshAll]);

  const triggerScenario = useCallback(
    async (scenarioType: string, regionId?: string) => {
      setBusyAction('scenario');
      try {
        await api.injectScenario(scenarioType, regionId);
        const label = scenarioType.replace(/_/g, ' ').toUpperCase();
        pushToast('Scenario Executed', `Applied ${label} & synchronized AI swarm.`, 'warning');
        await refreshAll();
      } catch (err: unknown) {
        pushToast('Scenario Error', err instanceof Error ? err.message : 'Failed', 'error');
      } finally {
        setBusyAction(null);
      }
    },
    [pushToast, refreshAll]
  );

  const decideApproval = useCallback(
    async (id: string, decision: 'approved' | 'rejected', note?: string) => {
      setBusyAction(id);
      try {
        const res = await api.decideApproval(id, decision, note);
        pushToast(
          decision === 'approved' ? 'Human Command Authorized' : 'Proposal Rejected',
          res.execution_summary,
          decision === 'approved' ? 'success' : 'warning'
        );
        await refreshAll();
      } catch (err: unknown) {
        pushToast('Authorization Error', err instanceof Error ? err.message : 'Permission denied', 'error');
      } finally {
        setBusyAction(null);
      }
    },
    [pushToast, refreshAll]
  );

  const hasPermission = useCallback(
    (perm: string) => Boolean(currentUser?.permissions?.includes(perm)),
    [currentUser]
  );

  return (
    <SwarmContext.Provider
      value={{
        loading,
        busyAction,
        wsConnected,
        currentUser,
        availableRoles,
        summary,
        regions,
        alerts,
        warehouses,
        suppliers,
        supplyItems,
        inventory,
        roadNodes,
        roadSegments,
        vehicles,
        orders,
        agents,
        agentMessages,
        agentDecisions,
        forecasts,
        approvals,
        analytics,
        toasts,
        dismissToast,
        pushToast,
        switchRole,
        refreshAll,
        runSwarmWorkflow,
        triggerScenario,
        decideApproval,
        hasPermission,
      }}
    >
      {children}
    </SwarmContext.Provider>
  );
};

export function useSwarm() {
  const ctx = useContext(SwarmContext);
  if (!ctx) throw new Error('useSwarm must be used inside SwarmProvider');
  return ctx;
}
