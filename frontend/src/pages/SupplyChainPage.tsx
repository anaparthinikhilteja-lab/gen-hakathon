import React, { useState } from 'react';
import { AlertTriangle, Building2, Check, Edit3, Package, Search, Truck } from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { api } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const SupplyChainPage: React.FC = () => {
  const { warehouses, suppliers, inventory, approvals, hasPermission, decideApproval, pushToast, refreshAll } =
    useSwarm();

  const [search, setSearch] = useState('');
  const [ownerFilter, setOwnerFilter] = useState<'all' | 'warehouse' | 'supplier' | 'low_stock'>('all');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editQty, setEditQty] = useState<number>(0);

  const canEditStock = hasPermission('inventory:write');

  const filtered = inventory.filter((rec) => {
    if (ownerFilter === 'warehouse' && rec.owner_type !== 'warehouse') return false;
    if (ownerFilter === 'supplier' && rec.owner_type !== 'supplier') return false;
    if (ownerFilter === 'low_stock' && !rec.is_low_stock) return false;
    if (search) {
      const q = search.toLowerCase();
      return (
        rec.item_name.toLowerCase().includes(q) ||
        rec.owner_name.toLowerCase().includes(q) ||
        rec.category.toLowerCase().includes(q) ||
        rec.sku.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const pendingReplenishments = approvals.filter((a) => a.action_type === 'supplier_purchase' && a.status === 'pending');

  const saveStockEdit = async (id: string) => {
    try {
      await api.updateInventoryRecord(id, editQty);
      pushToast('Inventory Updated', 'Stock level updated and synced across swarm.', 'success');
      setEditingId(null);
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Update Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  return (
    <div className="space-y-6">
      {/* Warehouses Overview */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <Building2 className="w-4 h-4 text-cyan-400" />
          <h2 className="text-sm font-semibold text-white">Regional Warehouses &amp; Supply Hubs</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {warehouses.map((w) => {
            const utilPct = Math.min(100, Math.round((w.total_available / Math.max(1, w.capacity_units)) * 100));
            return (
              <div key={w.id} className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-mono font-bold text-cyan-400">{w.code}</span>
                  <StatusBadge value={w.status} />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-white">{w.name}</h3>
                  <p className="text-[11px] text-slate-400">{w.region_name}</p>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs pt-1">
                  <div className="bg-[#111a2e] rounded-lg p-2 border border-slate-800">
                    <div className="text-[10px] text-slate-400">On Hand</div>
                    <div className="font-mono font-bold text-white tabular-nums">{w.total_available.toLocaleString()}</div>
                  </div>
                  <div className="bg-[#111a2e] rounded-lg p-2 border border-slate-800">
                    <div className="text-[10px] text-slate-400">Reserved</div>
                    <div className="font-mono font-bold text-amber-300 tabular-nums">{w.total_reserved.toLocaleString()}</div>
                  </div>
                </div>
                <div className="space-y-1">
                  <div className="flex justify-between text-[10px] text-slate-400">
                    <span>Capacity Utilisation ({utilPct}%)</span>
                    <span className={w.low_stock_count > 0 ? 'text-red-400 font-semibold' : 'text-emerald-400'}>
                      {w.low_stock_count} low stock
                    </span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-cyan-500" style={{ width: `${utilPct}%` }} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Automated Replenishment Recommendations */}
      {pendingReplenishments.length > 0 && (
        <div className="rounded-xl border border-amber-500/35 bg-[#0b1120] p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              <h2 className="text-sm font-semibold text-white">
                AI Replenishment Recommendations ({pendingReplenishments.length} Pending Approval)
              </h2>
            </div>
            <StatusBadge value="requires_human_approval" label="HUMAN PO SIGN-OFF" />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {pendingReplenishments.map((apr) => {
              const canConfirm = hasPermission('approvals:decide') || hasPermission('approvals:confirm_supply');
              return (
                <div key={apr.id} className="rounded-lg bg-[#111a2e] border border-slate-700 p-3 flex flex-col justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-white">{apr.title}</div>
                    <p className="text-[11px] text-slate-300 mt-1">{apr.description}</p>
                  </div>
                  {canConfirm && (
                    <div className="flex justify-end gap-2 pt-2 border-t border-slate-800">
                      <button
                        onClick={() => decideApproval(apr.id, 'rejected')}
                        className="px-2.5 py-1 rounded text-xs bg-red-500/15 text-red-300 border border-red-500/30"
                      >
                        Decline
                      </button>
                      <button
                        onClick={() => decideApproval(apr.id, 'approved')}
                        className="px-3 py-1 rounded text-xs bg-emerald-600 hover:bg-emerald-500 text-white font-semibold"
                      >
                        Confirm &amp; Replenish Stock
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Verified Suppliers Strip */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <Truck className="w-4 h-4 text-purple-400" />
          <h2 className="text-sm font-semibold text-white">Verified Emergency Suppliers</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
          {suppliers.map((s) => (
            <div key={s.id} className="rounded-xl border border-slate-800 bg-[#0b1120] p-3.5 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-xs font-bold text-white truncate">{s.name}</h3>
                <StatusBadge value={s.status} />
              </div>
              <div className="text-[11px] text-purple-300">{s.category_focus}</div>
              <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono pt-1 border-t border-slate-800/80">
                <span>Rel: {Math.round(s.reliability_score * 100)}%</span>
                <span>Lead: {s.lead_time_hours}h</span>
                <span>{s.total_supply_units.toLocaleString()} units</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Inventory Master Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0b1120] overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Package className="w-4 h-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">Real-Time Stock Matrix</h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search SKU, item, hub..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-8 pr-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-xs text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-cyan-500"
              />
            </div>

            {(['all', 'warehouse', 'supplier', 'low_stock'] as const).map((f) => (
              <button
                key={f}
                onClick={() => setOwnerFilter(f)}
                className={`px-2.5 py-1.5 rounded-lg text-xs font-medium border ${
                  ownerFilter === f
                    ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                    : 'bg-[#111a2e] text-slate-400 border-slate-800 hover:text-slate-200'
                }`}
              >
                {f === 'low_stock' ? 'Low Stock Only' : f.charAt(0).toUpperCase() + f.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-[#111a2e] text-slate-400 border-b border-slate-800">
                <th className="py-2.5 px-4 font-medium">Facility / Owner</th>
                <th className="py-2.5 px-4 font-medium">Supply Item</th>
                <th className="py-2.5 px-4 font-medium">Category</th>
                <th className="py-2.5 px-4 font-medium text-right">On Hand</th>
                <th className="py-2.5 px-4 font-medium text-right">Reserved</th>
                <th className="py-2.5 px-4 font-medium text-right">Net Available</th>
                <th className="py-2.5 px-4 font-medium">Status</th>
                {canEditStock && <th className="py-2.5 px-4 font-medium text-right">Adjust</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filtered.map((r) => (
                <tr key={r.id} className="hover:bg-slate-800/30">
                  <td className="py-2.5 px-4">
                    <div className="font-medium text-slate-200">{r.owner_name}</div>
                    <div className="text-[10px] font-mono text-slate-500 uppercase">{r.owner_type}</div>
                  </td>
                  <td className="py-2.5 px-4">
                    <div className="font-medium text-white">{r.item_name}</div>
                    <div className="text-[10px] font-mono text-slate-500">{r.sku}</div>
                  </td>
                  <td className="py-2.5 px-4 capitalize text-slate-300">{r.category.replace('_', ' ')}</td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums text-slate-200">
                    {editingId === r.id ? (
                      <input
                        type="number"
                        min={0}
                        value={editQty}
                        onChange={(e) => setEditQty(Number(e.target.value))}
                        className="w-20 px-2 py-1 rounded bg-[#060a13] border border-cyan-500 text-right text-white"
                      />
                    ) : (
                      `${r.quantity_available.toLocaleString()} ${r.unit}`
                    )}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums text-amber-300">
                    {r.reserved_quantity.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4 text-right font-mono tabular-nums font-bold text-white">
                    {r.net_available.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-4">
                    <StatusBadge value={r.is_low_stock ? 'critical' : 'operational'} label={r.is_low_stock ? 'SHORTAGE' : 'ADEQUATE'} />
                  </td>
                  {canEditStock && (
                    <td className="py-2.5 px-4 text-right">
                      {editingId === r.id ? (
                        <button
                          onClick={() => saveStockEdit(r.id)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-emerald-600 text-white text-[11px] font-semibold"
                        >
                          <Check className="w-3 h-3" /> Save
                        </button>
                      ) : (
                        <button
                          onClick={() => {
                            setEditingId(r.id);
                            setEditQty(r.quantity_available);
                          }}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px]"
                        >
                          <Edit3 className="w-3 h-3" /> Edit
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
