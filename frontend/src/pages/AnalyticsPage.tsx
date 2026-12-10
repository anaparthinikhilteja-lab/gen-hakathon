import React from 'react';
import { BarChart3, Clock, Download, Gauge, PackageCheck, TrendingUp } from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useSwarm } from '../context/SwarmContext';
import { api } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const AnalyticsPage: React.FC = () => {
  const { analytics, pushToast } = useSwarm();

  const handleDownloadReport = async () => {
    try {
      const text = await api.exportReport();
      const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'aegis-swarm-logistics-report.md';
      a.click();
      URL.revokeObjectURL(url);
      pushToast('Report Exported', 'Downloaded aegis-swarm-logistics-report.md', 'success');
    } catch (err: unknown) {
      pushToast('Export Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  if (!analytics) {
    return <div className="text-sm text-slate-400">Loading analytics telemetry...</div>;
  }

  const k = analytics.kpis;

  return (
    <div className="space-y-6">
      {/* Header + Export */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-white">Logistics Performance &amp; Predictive Demand Analytics</h2>
          <p className="text-xs text-slate-400">
            Real-time response latency, delivery success rate, warehouse consumption, fleet utilisation, and 72h demand outlook.
          </p>
        </div>
        <button
          onClick={handleDownloadReport}
          className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
        >
          <Download className="w-4 h-4" /> Export Performance Report
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Avg Response Time</span>
            <Clock className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white tabular-nums">{k.avg_response_time_min} min</div>
          <div className="text-[11px] text-emerald-400 mt-1">Dispatch to drop-off latency</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Delivery Success Rate</span>
            <PackageCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white tabular-nums">{k.delivery_success_rate_pct}%</div>
          <div className="text-[11px] text-slate-400 mt-1">
            {k.delivered_orders} completed / {k.total_orders} total orders
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Fleet Utilisation</span>
            <Gauge className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white tabular-nums">{k.vehicle_utilisation_pct}%</div>
          <div className="text-[11px] text-slate-400 mt-1">{k.active_orders} orders active in pipeline</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>24h Predicted Demand</span>
            <TrendingUp className="w-4 h-4 text-orange-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-white tabular-nums">
            {k.total_predicted_24h_units.toLocaleString()}
          </div>
          <div className="text-[11px] text-red-400 mt-1">{k.critical_shortages_count} SKU shortage risks (&lt;16h)</div>
        </div>
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center gap-2 mb-3">
            <BarChart3 className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">Response Time &amp; Consumption Trend</h3>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics.response_timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="window" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Area type="monotone" dataKey="water_consumed" name="Water Units" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.2} />
                <Area type="monotone" dataKey="medical_consumed" name="Medical Units" stroke="#f97316" fill="#f97316" fillOpacity={0.2} />
                <Area type="monotone" dataKey="response_min" name="Resp. Time (m)" stroke="#22c55e" fill="#22c55e" fillOpacity={0.15} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <div className="flex items-center gap-2 mb-3">
            <BarChart3 className="w-4 h-4 text-emerald-400" />
            <h3 className="text-sm font-semibold text-white">Supply Distribution by Category</h3>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.supply_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '12px' }} />
                <Bar dataKey="units" name="Allocated / Delivered Units" fill="#06b6d4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Predicted Regional Demand (24h vs 72h) vs Stock</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.regional_demand}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="code" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="regional_stock" name="Regional Stock" fill="#22c55e" radius={[4, 4, 0, 0]} />
                <Bar dataKey="predicted_24h" name="24h Need" fill="#eab308" radius={[4, 4, 0, 0]} />
                <Bar dataKey="predicted_72h" name="72h Need" fill="#ef4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Warehouse Available vs Reserved Stock</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.warehouse_health}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="warehouse" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="available" name="Available Units" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="reserved" name="Reserved Units" fill="#f97316" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Regional Stockout Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0b1120] overflow-hidden">
        <div className="p-4 border-b border-slate-800">
          <h3 className="text-sm font-semibold text-white">Regional Resource Shortage Horizon</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-[#111a2e] text-slate-400 border-b border-slate-800">
                <th className="py-2.5 px-4 font-medium">Region</th>
                <th className="py-2.5 px-4 font-medium">Severity</th>
                <th className="py-2.5 px-4 font-medium text-right">Regional Stock</th>
                <th className="py-2.5 px-4 font-medium text-right">24h Predicted Need</th>
                <th className="py-2.5 px-4 font-medium text-right">72h Predicted Need</th>
                <th className="py-2.5 px-4 font-medium text-right">Shortest Stockout Horizon</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {analytics.regional_demand.map((r) => (
                <tr key={r.code} className="hover:bg-slate-800/30">
                  <td className="py-2.5 px-4 font-semibold text-white">
                    {r.code} — {r.region}
                  </td>
                  <td className="py-2.5 px-4">
                    <StatusBadge value={r.severity} />
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums text-emerald-400">
                    {r.regional_stock.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums text-amber-300">
                    {r.predicted_24h.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums text-red-300">
                    {r.predicted_72h.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums font-bold">
                    <span className={r.min_hours_until_stockout < 16 ? 'text-red-400' : 'text-slate-200'}>
                      {r.min_hours_until_stockout} hrs
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
