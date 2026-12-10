import React from 'react';
import {
  AlertOctagon,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Flame,
  MapPin,
  Package,
  RefreshCw,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
  Truck,
  Zap,
} from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { StatusBadge } from '../components/common/StatusBadge';
import { NavTab } from '../components/layout/CommandLayout';
import { EmergencyMap } from '../components/map/EmergencyMap';

interface EmergencyCommandPageProps {
  onNavigate: (tab: NavTab) => void;
}

const WORKFLOW_STAGES = [
  'Weather & Alert Detection',
  'Geospatial Impact Mapping',
  'Demand Forecasting',
  'Warehouse & Supplier Search',
  'Stock-to-Order Matching',
  'Safe Route Pathfinding',
  'Vehicle & Driver Assignment',
  'Human Approval Gate',
  'Live GPS Fleet Tracking',
  'Dynamic Rerouting',
  'Inventory Auto-Deduction',
  'Analytics & Reporting',
];

export const EmergencyCommandPage: React.FC<EmergencyCommandPageProps> = ({ onNavigate }) => {
  const {
    summary,
    regions,
    alerts,
    agents,
    approvals,
    orders,
    busyAction,
    triggerScenario,
    decideApproval,
    hasPermission,
  } = useSwarm();

  const pendingApprovals = approvals.filter((a) => a.status === 'pending');

  const kpis = [
    {
      label: 'Active Emergencies',
      value: summary?.total_active_emergencies ?? 0,
      sub: `${summary?.affected_regions_count ?? 0} total affected regions`,
      icon: <Flame className="w-4 h-4 text-red-400" />,
      accent: 'border-red-500/30 bg-red-500/5',
    },
    {
      label: 'Available Supply Units',
      value: (summary?.available_supply_units ?? 0).toLocaleString(),
      sub: `${summary?.low_stock_alerts ?? 0} low-stock SKU alerts`,
      icon: <Package className="w-4 h-4 text-cyan-400" />,
      accent: 'border-cyan-500/30 bg-cyan-500/5',
    },
    {
      label: 'Active Delivery Vehicles',
      value: `${summary?.active_delivery_vehicles ?? 0} / ${summary?.total_vehicles ?? 0}`,
      sub: 'Live GPS telemetry active',
      icon: <Truck className="w-4 h-4 text-emerald-400" />,
      accent: 'border-emerald-500/30 bg-emerald-500/5',
    },
    {
      label: 'Pending / Completed Orders',
      value: `${summary?.pending_relief_orders ?? 0} / ${summary?.completed_deliveries ?? 0}`,
      sub: `${summary?.critical_alerts_count ?? 0} critical alerts active`,
      icon: <ClipboardCheck className="w-4 h-4 text-amber-400" />,
      accent: 'border-amber-500/30 bg-amber-500/5',
    },
  ];

  const activeStepCount = orders.some((o) => o.status === 'delivered')
    ? 12
    : orders.some((o) => o.status === 'in_transit')
    ? 9
    : 7;

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {kpis.map((k) => (
          <div key={k.label} className={`rounded-xl border p-4 bg-[#0b1120] ${k.accent}`}>
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-400">{k.label}</span>
              <div className="p-2 rounded-lg bg-[#111a2e] border border-slate-800">{k.icon}</div>
            </div>
            <div className="mt-2 text-2xl font-bold text-white tabular-nums">{k.value}</div>
            <div className="mt-1 text-[11px] text-slate-400">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* Autonomous 12-Step Workflow Bar & Demo Scenario Injector */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-cyan-400" />
              <h2 className="text-sm font-semibold text-white">Autonomous 12-Step Emergency Logistics Pipeline</h2>
            </div>
            <StatusBadge value="simulated" label="SIMULATED TELEMETRY + HITL GATE" />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2">
            {WORKFLOW_STAGES.map((stage, idx) => {
              const done = idx < activeStepCount;
              const isGate = stage === 'Human Approval Gate' && pendingApprovals.length > 0;
              return (
                <div
                  key={stage}
                  className={`px-2.5 py-2 rounded-lg border text-[11px] flex items-center gap-2 ${
                    isGate
                      ? 'bg-amber-500/15 border-amber-500/40 text-amber-200'
                      : done
                      ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-200'
                      : 'bg-[#111a2e] border-slate-800 text-slate-400'
                  }`}
                >
                  <span className="font-mono text-[10px] opacity-75">{String(idx + 1).padStart(2, '0')}</span>
                  <span className="truncate font-medium">{stage}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Scenario Simulator Controls */}
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Zap className="w-4 h-4 text-orange-400" />
                <h2 className="text-sm font-semibold text-white">Live Crisis Scenario Simulator</h2>
              </div>
              <span className="text-[10px] font-mono text-slate-400">DEMO CONTROLS</span>
            </div>
            <p className="text-[11px] text-slate-400 mb-3">
              Inject real-time hazard changes to test multi-agent collaboration, route recalculation, and stock alerts.
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button
                disabled={!hasPermission('scenarios:inject') || busyAction !== null}
                onClick={() => triggerScenario('flash_flood_bridge_collapse')}
                className="px-2.5 py-2 rounded-lg bg-red-500/15 hover:bg-red-500/25 disabled:opacity-40 border border-red-500/35 text-red-300 text-xs font-medium text-left"
              >
                Flash Flood + Bridge Out
              </button>
              <button
                disabled={!hasPermission('scenarios:inject') || busyAction !== null}
                onClick={() => triggerScenario('cyclone_intensification')}
                className="px-2.5 py-2 rounded-lg bg-orange-500/15 hover:bg-orange-500/25 disabled:opacity-40 border border-orange-500/35 text-orange-300 text-xs font-medium text-left"
              >
                Cyclone Storm Surge
              </button>
              <button
                disabled={!hasPermission('scenarios:inject') || busyAction !== null}
                onClick={() => triggerScenario('earthquake_aftershock')}
                className="px-2.5 py-2 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 disabled:opacity-40 border border-amber-500/35 text-amber-300 text-xs font-medium text-left"
              >
                M6.7 Aftershock Slide
              </button>
              <button
                disabled={!hasPermission('scenarios:inject') || busyAction !== null}
                onClick={() => triggerScenario('medical_surge')}
                className="px-2.5 py-2 rounded-lg bg-cyan-500/15 hover:bg-cyan-500/25 disabled:opacity-40 border border-cyan-500/35 text-cyan-300 text-xs font-medium text-left"
              >
                Hospital Trauma Surge
              </button>
            </div>
          </div>
          <button
            disabled={!hasPermission('scenarios:inject') || busyAction !== null}
            onClick={() => triggerScenario('reset_baseline')}
            className="mt-3 w-full flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-slate-200 text-xs font-medium border border-slate-700"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Reset Demo Scenario Baseline
          </button>
        </div>
      </div>

      {/* Human-in-the-Loop Governance Queue */}
      <div className="rounded-xl border border-amber-500/30 bg-[#0b1120] p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-amber-400" />
            <h2 className="text-sm font-semibold text-white">
              Human-in-the-Loop Escalation Gate ({pendingApprovals.length} Pending)
            </h2>
          </div>
          <span className="text-[11px] text-slate-400">
            High-impact supplier POs, hazardous dispatches &amp; safety reroutes require authorized human approval.
          </span>
        </div>

        {pendingApprovals.length === 0 ? (
          <div className="flex items-center gap-2 text-xs text-emerald-400 py-2">
            <CheckCircle2 className="w-4 h-4" />
            All high-impact agent proposals have been reviewed.
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {pendingApprovals.map((apr) => {
              const canApprove =
                hasPermission('approvals:decide') ||
                (hasPermission('approvals:confirm_supply') && apr.action_type === 'supplier_purchase');
              return (
                <div key={apr.id} className="rounded-lg border border-slate-700/80 bg-[#111a2e] p-3.5 flex flex-col justify-between gap-3">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <StatusBadge value={apr.impact_level} label={`${apr.impact_level.toUpperCase()} IMPACT`} />
                      <span className="text-[10px] font-mono text-cyan-400">{apr.requested_by_agent}</span>
                    </div>
                    <h3 className="mt-2 text-xs font-bold text-white">{apr.title}</h3>
                    <p className="mt-1 text-[11px] text-slate-300 leading-relaxed">{apr.description}</p>
                  </div>

                  <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-800">
                    <span className="text-[10px] font-mono text-amber-300 uppercase">Awaiting Human Commander</span>
                    {canApprove ? (
                      <div className="flex items-center gap-2">
                        <button
                          disabled={busyAction !== null}
                          onClick={() => decideApproval(apr.id, 'rejected')}
                          className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-red-500/15 hover:bg-red-500/25 border border-red-500/35 text-red-300 text-xs font-semibold"
                        >
                          <ThumbsDown className="w-3 h-3" /> Reject
                        </button>
                        <button
                          disabled={busyAction !== null}
                          onClick={() => decideApproval(apr.id, 'approved')}
                          className="flex items-center gap-1 px-3 py-1 rounded-md bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                        >
                          <ThumbsUp className="w-3 h-3" /> Approve &amp; Execute
                        </button>
                      </div>
                    ) : (
                      <span className="text-[10px] text-slate-400">Switch to Admin/Logistics Mgr to authorize</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Live Map + AI Agents + Alerts Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0b1120] p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <MapPin className="w-4 h-4 text-cyan-400" />
              <h2 className="text-sm font-semibold text-white">Live Theater Overview</h2>
            </div>
            <button onClick={() => onNavigate('map')} className="text-xs text-cyan-400 hover:text-cyan-300 font-medium">
              Open Full Tactical Map &rarr;
            </button>
          </div>
          <EmergencyMap heightClass="h-[370px]" />

          {/* Active Regions Summary Strip */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 pt-1">
            {regions.map((r) => (
              <div key={r.id} className="rounded-lg border border-slate-800 bg-[#111a2e] p-2.5">
                <div className="flex items-center justify-between gap-1">
                  <span className="text-[11px] font-bold text-white truncate">{r.name}</span>
                  <StatusBadge value={r.severity} />
                </div>
                <div className="mt-1.5 text-[10px] font-mono text-slate-400 flex justify-between">
                  <span>Rain {r.rainfall_mm_hr}mm/h</span>
                  <span>Flood {r.flood_level_m}m</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: AI Agent Activity + Critical Alerts */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-cyan-400" />
                <h2 className="text-sm font-semibold text-white">AI Swarm Status</h2>
              </div>
              <button onClick={() => onNavigate('agents')} className="text-xs text-cyan-400 hover:text-cyan-300">
                Control Centre &rarr;
              </button>
            </div>
            <div className="space-y-2">
              {agents.map((a) => (
                <div key={a.agent_id} className="p-2.5 rounded-lg bg-[#111a2e] border border-slate-800/80">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-100 truncate">{a.name}</span>
                    <StatusBadge value={a.status} pulse={a.status === 'monitoring' || a.status === 'coordinating'} />
                  </div>
                  <p className="mt-1 text-[11px] text-slate-400 line-clamp-1">{a.current_task}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
            <div className="flex items-center gap-2 mb-3">
              <AlertOctagon className="w-4 h-4 text-red-400" />
              <h2 className="text-sm font-semibold text-white">Recent Critical Alerts</h2>
            </div>
            <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
              {alerts.slice(0, 6).map((al) => (
                <div key={al.id} className="p-2.5 rounded-lg bg-[#111a2e] border border-slate-800">
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge value={al.severity} />
                    <span className="text-[10px] font-mono text-slate-500">{al.source_agent}</span>
                  </div>
                  <div className="mt-1 text-xs font-semibold text-slate-100">{al.title}</div>
                  <p className="mt-0.5 text-[11px] text-slate-400 line-clamp-2">{al.description}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
