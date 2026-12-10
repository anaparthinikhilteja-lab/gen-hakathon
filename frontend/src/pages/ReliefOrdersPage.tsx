import React, { useState } from 'react';
import { ClipboardList, Plus, ShieldCheck, ThumbsDown, ThumbsUp, Truck, XCircle } from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { api } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const ReliefOrdersPage: React.FC = () => {
  const {
    orders,
    regions,
    supplyItems,
    vehicles,
    approvals,
    busyAction,
    hasPermission,
    decideApproval,
    pushToast,
    refreshAll,
  } = useSwarm();

  const [showCreate, setShowCreate] = useState(false);
  const [regionId, setRegionId] = useState('reg-delta');
  const [destName, setDestName] = useState('');
  const [destType, setDestType] = useState<'hospital' | 'shelter' | 'distribution_camp' | 'community_hub'>('hospital');
  const [priority, setPriority] = useState<'critical' | 'high' | 'medium' | 'low'>('critical');
  const [itemId, setItemId] = useState('item-water');
  const [itemQty, setItemQty] = useState(120);
  const [autoOrchestrate, setAutoOrchestrate] = useState(true);

  const [assigningOrderId, setAssigningOrderId] = useState<string | null>(null);
  const [selectedVehicleId, setSelectedVehicleId] = useState<string>('');

  const canCreate = hasPermission('orders:create');
  const canAssign = hasPermission('orders:assign');
  const availableVehicles = vehicles.filter((v) => v.status === 'available');
  const pendingApprovals = approvals.filter((a) => a.status === 'pending');

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.createOrder({
        region_id: regionId,
        destination_name: destName,
        destination_type: destType,
        priority,
        items: [{ item_id: itemId, quantity_requested: itemQty }],
        auto_orchestrate: autoOrchestrate,
      });
      pushToast(
        `Order ${res.order_code} Created`,
        res.swarm_summary || 'Relief order logged and queued for matching.',
        'success'
      );
      setShowCreate(false);
      setDestName('');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Order Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  const handleManualAssign = async (orderId: string) => {
    if (!selectedVehicleId) return;
    try {
      await api.assignOrder(orderId, selectedVehicleId);
      pushToast('Dispatch Authorized', 'Vehicle assigned and launched onto safe corridor.', 'success');
      setAssigningOrderId(null);
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Assignment Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  const handleMarkFailed = async (orderId: string) => {
    try {
      await api.failOrder(orderId);
      pushToast('Order Marked Failed', 'Incident logged and assigned vehicle released.', 'warning');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Action Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Create Trigger */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-white">Relief Order Fulfilment &amp; Human Governance Gates</h2>
          <p className="text-xs text-slate-400">
            Create emergency relief requests, auto-match stock via AI Swarm, and approve high-impact dispatches.
          </p>
        </div>
        {canCreate && (
          <button
            onClick={() => setShowCreate((v) => !v)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
          >
            <Plus className="w-4 h-4" /> New Relief Request
          </button>
        )}
      </div>

      {/* Create Relief Order Form */}
      {showCreate && (
        <form onSubmit={handleCreateOrder} className="rounded-xl border border-cyan-500/40 bg-[#0b1120] p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
          <div>
            <label className="block text-slate-400 mb-1">Affected Disaster Region</label>
            <select
              value={regionId}
              onChange={(e) => setRegionId(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            >
              {regions.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.code} — {r.name} ({r.severity})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Destination Facility Name</label>
            <input
              required
              placeholder="e.g. East Delta Evacuation Clinic"
              value={destName}
              onChange={(e) => setDestName(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Facility Type &amp; Priority</label>
            <div className="flex gap-2">
              <select
                value={destType}
                onChange={(e) => setDestType(e.target.value as typeof destType)}
                className="flex-1 px-2 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
              >
                <option value="hospital">Hospital</option>
                <option value="shelter">Shelter</option>
                <option value="distribution_camp">Camp</option>
                <option value="community_hub">Community Hub</option>
              </select>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as typeof priority)}
                className="flex-1 px-2 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
              >
                <option value="critical">CRITICAL</option>
                <option value="high">HIGH</option>
                <option value="medium">MEDIUM</option>
                <option value="low">LOW</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Primary Supply Item</label>
            <select
              value={itemId}
              onChange={(e) => setItemId(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            >
              {supplyItems.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.name} ({i.unit})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-slate-400 mb-1">Quantity Requested</label>
            <input
              type="number"
              min={1}
              required
              value={itemQty}
              onChange={(e) => setItemQty(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>

          <div className="flex flex-col justify-between">
            <label className="flex items-center gap-2 text-slate-300 cursor-pointer pt-4">
              <input
                type="checkbox"
                checked={autoOrchestrate}
                onChange={(e) => setAutoOrchestrate(e.target.checked)}
                className="rounded border-slate-600 bg-slate-800 text-cyan-500"
              />
              <span>Auto-match &amp; route via AI Swarm</span>
            </label>
            <div className="flex gap-2 mt-2">
              <button type="submit" className="flex-1 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold">
                Submit Request
              </button>
              <button type="button" onClick={() => setShowCreate(false)} className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300">
                Cancel
              </button>
            </div>
          </div>
        </form>
      )}

      {/* Pending Human Approval Queue */}
      {pendingApprovals.length > 0 && (
        <div className="rounded-xl border border-amber-500/35 bg-[#0b1120] p-4 space-y-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-amber-400" />
            <h3 className="text-sm font-semibold text-white">Pending Human Decisions ({pendingApprovals.length})</h3>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            {pendingApprovals.map((apr) => {
              const canDecide =
                hasPermission('approvals:decide') ||
                (hasPermission('approvals:confirm_supply') && apr.action_type === 'supplier_purchase');
              return (
                <div key={apr.id} className="p-3 rounded-lg bg-[#111a2e] border border-slate-700 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge value={apr.impact_level} />
                    <span className="text-[10px] font-mono text-slate-400">{apr.action_type.replace('_', ' ')}</span>
                  </div>
                  <div className="text-xs font-bold text-white">{apr.title}</div>
                  <p className="text-[11px] text-slate-300">{apr.description}</p>
                  {canDecide && (
                    <div className="flex justify-end gap-2 pt-2 border-t border-slate-800">
                      <button
                        disabled={busyAction !== null}
                        onClick={() => decideApproval(apr.id, 'rejected')}
                        className="flex items-center gap-1 px-2.5 py-1 rounded bg-red-500/15 text-red-300 border border-red-500/35 text-xs font-semibold"
                      >
                        <ThumbsDown className="w-3 h-3" /> Reject
                      </button>
                      <button
                        disabled={busyAction !== null}
                        onClick={() => decideApproval(apr.id, 'approved')}
                        className="flex items-center gap-1 px-3 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                      >
                        <ThumbsUp className="w-3 h-3" /> Approve
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Orders Table */}
      <div className="rounded-xl border border-slate-800 bg-[#0b1120] overflow-hidden">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ClipboardList className="w-4 h-4 text-cyan-400" />
            <h3 className="text-sm font-semibold text-white">Emergency Relief Orders ({orders.length})</h3>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="bg-[#111a2e] text-slate-400 border-b border-slate-800">
                <th className="py-2.5 px-4 font-medium">Order</th>
                <th className="py-2.5 px-4 font-medium">Destination &amp; Region</th>
                <th className="py-2.5 px-4 font-medium">Requested Items</th>
                <th className="py-2.5 px-4 font-medium">Priority &amp; Status</th>
                <th className="py-2.5 px-4 font-medium">Source / Vehicle</th>
                <th className="py-2.5 px-4 font-medium">Execution Mode</th>
                {canAssign && <th className="py-2.5 px-4 font-medium text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {orders.map((o) => (
                <tr key={o.id} className="hover:bg-slate-800/30 align-top">
                  <td className="py-3 px-4">
                    <div className="font-mono font-bold text-cyan-300">{o.order_code}</div>
                    <div className="text-[10px] font-mono text-slate-500">{o.total_weight_kg} kg</div>
                  </td>
                  <td className="py-3 px-4">
                    <div className="font-semibold text-white">{o.destination_name}</div>
                    <div className="text-[11px] text-slate-400">
                      {o.region_name} • <span className="capitalize">{o.destination_type.replace('_', ' ')}</span>
                    </div>
                  </td>
                  <td className="py-3 px-4">
                    <ul className="space-y-0.5 text-[11px] text-slate-300">
                      {o.items.map((it) => (
                        <li key={it.item_id}>
                          <span className="font-mono text-white">{it.quantity_requested}x</span> {it.item_name}
                          {it.quantity_allocated > 0 && (
                            <span className="text-emerald-400 font-mono"> ({it.quantity_allocated} alloc)</span>
                          )}
                        </li>
                      ))}
                    </ul>
                  </td>
                  <td className="py-3 px-4 space-y-1">
                    <div><StatusBadge value={o.priority} /></div>
                    <div><StatusBadge value={o.status} /></div>
                  </td>
                  <td className="py-3 px-4 text-[11px]">
                    <div className="text-slate-200">{o.source_warehouse_name || 'Unassigned Hub'}</div>
                    <div className="font-mono text-cyan-300">{o.assigned_vehicle_callsign || 'No vehicle'}</div>
                    {o.estimated_distance_km > 0 && (
                      <div className="text-slate-500 font-mono">
                        {o.estimated_distance_km} km • {o.estimated_duration_min}m
                      </div>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <StatusBadge value={o.execution_mode} />
                    {o.approved_by && <div className="text-[10px] text-slate-400 mt-1">By: {o.approved_by}</div>}
                  </td>
                  {canAssign && (
                    <td className="py-3 px-4 text-right space-y-1.5">
                      {o.status === 'pending_matching' && (
                        <>
                          {assigningOrderId === o.id ? (
                            <div className="flex flex-col gap-1 items-end">
                              <select
                                value={selectedVehicleId}
                                onChange={(e) => setSelectedVehicleId(e.target.value)}
                                className="px-2 py-1 rounded bg-[#060a13] border border-cyan-500 text-white text-[11px]"
                              >
                                <option value="">Select vehicle...</option>
                                {availableVehicles.map((v) => (
                                  <option key={v.id} value={v.id}>
                                    {v.callsign} ({v.capacity_kg}kg)
                                  </option>
                                ))}
                              </select>
                              <div className="flex gap-1">
                                <button
                                  onClick={() => handleManualAssign(o.id)}
                                  className="px-2 py-1 rounded bg-emerald-600 text-white text-[10px] font-semibold"
                                >
                                  Dispatch
                                </button>
                                <button
                                  onClick={() => setAssigningOrderId(null)}
                                  className="px-2 py-1 rounded bg-slate-800 text-slate-300 text-[10px]"
                                >
                                  Cancel
                                </button>
                              </div>
                            </div>
                          ) : (
                            <button
                              onClick={() => {
                                setAssigningOrderId(o.id);
                                setSelectedVehicleId(availableVehicles[0]?.id || '');
                              }}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-cyan-600/20 border border-cyan-500/40 text-cyan-300 text-[11px] font-semibold"
                            >
                              <Truck className="w-3 h-3" /> Assign
                            </button>
                          )}
                        </>
                      )}
                      {['in_transit', 'dispatched', 'rerouting'].includes(o.status) && (
                        <button
                          onClick={() => handleMarkFailed(o.id)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-red-500/15 border border-red-500/35 text-red-300 text-[10px]"
                        >
                          <XCircle className="w-3 h-3" /> Mark Failed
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
