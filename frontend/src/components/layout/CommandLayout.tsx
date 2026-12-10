import React, { useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  Bot,
  CheckCircle2,
  ClipboardList,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  Package,
  Play,
  Radio,
  ShieldAlert,
  ShieldCheck,
  Truck,
  UserCheck,
  X,
} from 'lucide-react';
import { useSwarm } from '../../context/SwarmContext';
import { UserRole } from '../../types/domain';
import { StatusBadge } from '../common/StatusBadge';

export type NavTab =
  | 'dashboard'
  | 'map'
  | 'supply'
  | 'vehicles'
  | 'agents'
  | 'orders'
  | 'analytics';

interface CommandLayoutProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  children: React.ReactNode;
}

const ROLE_LABELS: Record<UserRole, string> = {
  emergency_admin: 'Emergency Administrator',
  logistics_manager: 'Logistics Manager',
  supplier: 'Verified Supplier',
  driver: 'Fleet Driver',
  emergency_officer: 'Emergency Response Officer',
};

export const CommandLayout: React.FC<CommandLayoutProps> = ({ activeTab, onSelectTab, children }) => {
  const {
    summary,
    alerts,
    approvals,
    currentUser,
    availableRoles,
    wsConnected,
    busyAction,
    toasts,
    dismissToast,
    switchRole,
    runSwarmWorkflow,
    hasPermission,
  } = useSwarm();

  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const pendingApprovals = approvals.filter((a) => a.status === 'pending').length;
  const unackAlerts = alerts.filter((a) => !a.acknowledged && a.is_active).length;

  const navItems: { id: NavTab; label: string; icon: React.ReactNode; badge?: number }[] = [
    { id: 'dashboard', label: 'Command Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'map', label: 'Live Emergency Map', icon: <MapIcon className="w-4 h-4" /> },
    { id: 'supply', label: 'Supply Chain & Stock', icon: <Package className="w-4 h-4" />, badge: summary?.low_stock_alerts || undefined },
    { id: 'vehicles', label: 'Vehicles & Deliveries', icon: <Truck className="w-4 h-4" /> },
    { id: 'agents', label: 'AI Agent Control Centre', icon: <Bot className="w-4 h-4" /> },
    { id: 'orders', label: 'Relief Orders & Gates', icon: <ClipboardList className="w-4 h-4" />, badge: pendingApprovals || undefined },
    { id: 'analytics', label: 'Analytics & Reports', icon: <BarChart3 className="w-4 h-4" /> },
  ];

  const handleNav = (id: NavTab) => {
    onSelectTab(id);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex bg-[#060a13] text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-[#0b1120] border-r border-slate-800/80 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand */}
        <div className="px-4 py-4 border-b border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-cyan-500 to-blue-700 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <ShieldAlert className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-wider text-white">AEGIS SWARM</div>
              <div className="text-[10px] font-mono text-cyan-400 tracking-widest uppercase">Relief Logistics AI</div>
            </div>
          </div>
          <button
            className="lg:hidden p-1 text-slate-400 hover:text-white"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Simulation Mode Disclaimer Pill */}
        <div className="mx-3 mt-3 px-3 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-200">
          <div className="flex items-center gap-1.5 font-semibold text-amber-300">
            <Radio className="w-3.5 h-3.5 animate-pulse" />
            SIMULATED COMMAND SANDBOX
          </div>
          <p className="mt-0.5 text-[10px] text-amber-200/80 leading-relaxed">
            Live GPS & weather telemetry are simulated. High-impact actions require explicit human sign-off.
          </p>
        </div>

        {/* Nav Links */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleNav(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30 shadow-sm'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border border-transparent'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  {item.icon}
                  <span>{item.label}</span>
                </span>
                {item.badge !== undefined && item.badge > 0 && (
                  <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-red-500/20 text-red-300 border border-red-500/40 tabular-nums">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* System Status Footer */}
        <div className="p-3 border-t border-slate-800/80 space-y-2 text-[11px] text-slate-400">
          <div className="flex items-center justify-between">
            <span>Telemetry Stream</span>
            <span className={`inline-flex items-center gap-1.5 font-mono ${wsConnected ? 'text-emerald-400' : 'text-amber-400'}`}>
              <span className={`h-2 w-2 rounded-full ${wsConnected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
              {wsConnected ? 'WS LIVE' : 'POLLING'}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span>State Bus</span>
            <span className="font-mono text-slate-300">{summary?.redis_mode === 'redis' ? 'Redis Live' : 'Shared Store'}</span>
          </div>
          <div className="flex items-center justify-between">
            <span>Active Agents</span>
            <span className="font-mono text-cyan-400">6 / 6 Online</span>
          </div>
        </div>
      </aside>

      {/* Mobile backdrop */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={() => setMobileMenuOpen(false)} />
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="sticky top-0 z-20 bg-[#0b1120]/90 backdrop-blur-md border-b border-slate-800/80 px-4 lg:px-6 py-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                className="lg:hidden p-2 rounded-lg bg-slate-800/70 text-slate-300 hover:text-white"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation"
              >
                <Menu className="w-5 h-5" />
              </button>
              <div>
                <h1 className="text-base lg:text-lg font-semibold text-white tracking-tight">
                  {navItems.find((n) => n.id === activeTab)?.label}
                </h1>
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <Activity className="w-3.5 h-3.5 text-cyan-400" />
                  <span>Multi-Hazard Emergency Response &amp; Autonomous Relief Logistics</span>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              {/* Pending Human Approvals Shortcut */}
              {pendingApprovals > 0 && (
                <button
                  onClick={() => onSelectTab('orders')}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/40 text-amber-300 text-xs font-semibold transition-colors"
                >
                  <ShieldCheck className="w-4 h-4" />
                  <span>{pendingApprovals} Awaiting Human Sign-Off</span>
                </button>
              )}

              {/* Run Swarm Action */}
              {hasPermission('agents:run') && (
                <button
                  onClick={runSwarmWorkflow}
                  disabled={busyAction !== null}
                  className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white text-xs font-semibold shadow-lg shadow-cyan-900/30 transition-all"
                >
                  <Play className={`w-3.5 h-3.5 ${busyAction === 'swarm' ? 'animate-spin' : ''}`} />
                  <span>{busyAction === 'swarm' ? 'Swarm Orchestrating...' : 'Run Swarm Cycle'}</span>
                </button>
              )}

              {/* Role Switcher */}
              <div className="flex items-center gap-2 bg-[#111a2e] border border-slate-700/80 rounded-lg px-2.5 py-1">
                <UserCheck className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                <select
                  aria-label="Switch active user role"
                  value={currentUser?.role || 'emergency_admin'}
                  onChange={(e) => switchRole(e.target.value as UserRole)}
                  className="bg-transparent text-xs font-medium text-slate-200 focus:outline-none cursor-pointer"
                >
                  {(availableRoles.length > 0
                    ? availableRoles.map((r) => r.role)
                    : (Object.keys(ROLE_LABELS) as UserRole[])
                  ).map((role) => (
                    <option key={role} value={role} className="bg-[#0b1120] text-slate-200">
                      {ROLE_LABELS[role]}
                    </option>
                  ))}
                </select>
              </div>

              {/* Notifications Bell */}
              <div className="relative">
                <button
                  onClick={() => setNotifOpen((v) => !v)}
                  className="relative p-2 rounded-lg bg-[#111a2e] border border-slate-700/80 text-slate-300 hover:text-white transition-colors"
                  aria-label="Toggle live alerts"
                >
                  <Bell className="w-4 h-4" />
                  {unackAlerts > 0 && (
                    <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-red-500 text-white text-[10px] font-bold flex items-center justify-center">
                      {unackAlerts > 9 ? '9+' : unackAlerts}
                    </span>
                  )}
                </button>

                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-[#0f172a] border border-slate-700 rounded-xl shadow-2xl z-50 overflow-hidden">
                    <div className="px-4 py-2.5 border-b border-slate-800 flex items-center justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                        Live Emergency Alerts ({alerts.length})
                      </span>
                      <button onClick={() => setNotifOpen(false)} className="text-slate-400 hover:text-white">
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                    <div className="max-h-80 overflow-y-auto divide-y divide-slate-800/80">
                      {alerts.slice(0, 10).map((a) => (
                        <div key={a.id} className="p-3 hover:bg-slate-800/40">
                          <div className="flex items-center justify-between gap-2">
                            <StatusBadge value={a.severity} />
                            <span className="text-[10px] font-mono text-slate-400">{a.source_agent}</span>
                          </div>
                          <div className="mt-1 text-xs font-semibold text-slate-100">{a.title}</div>
                          <p className="mt-0.5 text-[11px] text-slate-400 leading-snug">{a.description}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* Active Role Banner on Restricted Views */}
        {currentUser && (
          <div className="bg-[#090f1d] border-b border-slate-800/60 px-4 lg:px-6 py-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
            <div>
              Signed in as <span className="text-slate-200 font-medium">{currentUser.full_name}</span>{' '}
              <span className="text-slate-600">|</span> Role:{' '}
              <span className="text-cyan-400 font-mono">{currentUser.role}</span>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-emerald-400/90 flex items-center gap-1">
                <CheckCircle2 className="w-3 h-3" /> RBAC Active
              </span>
              <span className="text-slate-500">Weather: {summary?.weather_mode || 'Hybrid Live/Sim'}</span>
            </div>
          </div>
        )}

        {/* Page Body */}
        <main className="flex-1 p-4 lg:p-6 overflow-y-auto">{children}</main>
      </div>

      {/* Live Toast Feed */}
      <div className="fixed bottom-4 right-4 z-50 space-y-2 max-w-sm w-full pointer-events-none px-4 sm:px-0">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto p-3.5 rounded-xl border shadow-2xl backdrop-blur-md flex items-start gap-3 ${
              t.tone === 'error'
                ? 'bg-red-950/90 border-red-500/50 text-red-100'
                : t.tone === 'warning'
                ? 'bg-amber-950/90 border-amber-500/50 text-amber-100'
                : t.tone === 'success'
                ? 'bg-emerald-950/90 border-emerald-500/50 text-emerald-100'
                : 'bg-[#0f172a]/95 border-cyan-500/40 text-slate-100'
            }`}
          >
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
              <div className="text-xs font-bold">{t.title}</div>
              <div className="text-[11px] opacity-90 mt-0.5 leading-snug">{t.detail}</div>
            </div>
            <button onClick={() => dismissToast(t.id)} className="opacity-70 hover:opacity-100">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
