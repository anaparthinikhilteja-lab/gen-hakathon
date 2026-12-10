import React, { useState } from 'react';
import { CheckCircle2, Fuel, Navigation, Plus, Truck, User } from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { api } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';

export const FleetManagementPage: React.FC = () => {
  const { vehicles, warehouses, hasPermission, pushToast, refreshAll } = useSwarm();

  const [showRegister, setShowRegister] = useState(false);
  const [callsign, setCallsign] = useState('AEGIS-TRK-07');
  const [vehicleType, setVehicleType] = useState('high_clearance_4x4');
  const [capacityKg, setCapacityKg] = useState(5000);
  const [clearanceM, setClearanceM] = useState(1.2);
  const [driverName, setDriverName] = useState('');
  const [driverPhone, setDriverPhone] = useState('+1-555-0190');
  const [homeWh, setHomeWh] = useState('wh-central');

  const canRegister = hasPermission('vehicles:write');
  const canUpdateDelivery = hasPermission('vehicles:update_delivery') || hasPermission('vehicles:write');

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.registerVehicle({
        callsign,
        vehicle_type: vehicleType,
        capacity_kg: capacityKg,
        clearance_m: clearanceM,
        driver_name: driverName,
        driver_phone: driverPhone,
        home_warehouse_id: homeWh,
      });
      pushToast('Vehicle Registered', `${callsign} joined emergency fleet.`, 'success');
      setShowRegister(false);
      setDriverName('');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Registration Failed', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  const handleStatusChange = async (vehicleId: string, nextStatus: string) => {
    try {
      await api.updateVehicleStatus(vehicleId, nextStatus);
      pushToast('Fleet Telemetry Updated', `Vehicle status changed to ${nextStatus.toUpperCase()}.`, 'success');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Update Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-white">Emergency Fleet &amp; Live GPS Dispatch</h2>
          <p className="text-xs text-slate-400">
            Track vehicle capacity, flood-clearance ratings, driver telemetry, and real-time simulated GPS movement.
          </p>
        </div>
        {canRegister && (
          <button
            onClick={() => setShowRegister((v) => !v)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
          >
            <Plus className="w-4 h-4" /> Register Vehicle
          </button>
        )}
      </div>

      {showRegister && (
        <form onSubmit={handleRegister} className="rounded-xl border border-cyan-500/40 bg-[#0b1120] p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div>
            <label className="block text-slate-400 mb-1">Callsign</label>
            <input
              required
              value={callsign}
              onChange={(e) => setCallsign(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Vehicle Type</label>
            <select
              value={vehicleType}
              onChange={(e) => setVehicleType(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            >
              <option value="heavy_truck">Heavy Truck</option>
              <option value="high_clearance_4x4">High-Clearance 4x4</option>
              <option value="medical_van">Cold-Chain Medical Van</option>
              <option value="amphibious_carrier">Amphibious Carrier</option>
              <option value="cargo_drone">Cargo Drone / Rotorcraft</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Capacity (kg)</label>
            <input
              type="number"
              required
              min={200}
              value={capacityKg}
              onChange={(e) => setCapacityKg(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Flood Clearance (m)</label>
            <input
              type="number"
              step="0.1"
              required
              value={clearanceM}
              onChange={(e) => setClearanceM(Number(e.target.value))}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Driver Name</label>
            <input
              required
              placeholder="e.g. Jordan Lee"
              value={driverName}
              onChange={(e) => setDriverName(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Driver Phone</label>
            <input
              required
              value={driverPhone}
              onChange={(e) => setDriverPhone(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1">Home Warehouse</label>
            <select
              value={homeWh}
              onChange={(e) => setHomeWh(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-[#111a2e] border border-slate-700 text-white"
            >
              {warehouses.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-end gap-2">
            <button type="submit" className="flex-1 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold">
              Save Vehicle
            </button>
            <button type="button" onClick={() => setShowRegister(false)} className="px-3 py-1.5 rounded-lg bg-slate-800 text-slate-300">
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Fleet Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {vehicles.map((v) => (
          <div key={v.id} className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 flex flex-col justify-between gap-3">
            <div className="space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="p-2 rounded-lg bg-[#111a2e] border border-slate-800">
                    <Truck className="w-4 h-4 text-cyan-400" />
                  </div>
                  <div>
                    <div className="text-sm font-mono font-bold text-white">{v.callsign}</div>
                    <div className="text-[11px] text-slate-400 capitalize">{v.vehicle_type.replace(/_/g, ' ')}</div>
                  </div>
                </div>
                <StatusBadge value={v.status} pulse={v.status === 'en_route' || v.status === 'rerouting'} />
              </div>

              <div className="grid grid-cols-3 gap-2 text-[11px]">
                <div className="bg-[#111a2e] rounded-lg p-2 border border-slate-800">
                  <div className="text-slate-400 text-[10px]">Payload</div>
                  <div className="font-mono font-semibold text-white">{v.capacity_kg.toLocaleString()} kg</div>
                </div>
                <div className="bg-[#111a2e] rounded-lg p-2 border border-slate-800">
                  <div className="text-slate-400 text-[10px]">Clearance</div>
                  <div className="font-mono font-semibold text-cyan-300">
                    {v.clearance_m >= 50 ? 'Aerial' : `${v.clearance_m}m`}
                  </div>
                </div>
                <div className="bg-[#111a2e] rounded-lg p-2 border border-slate-800">
                  <div className="text-slate-400 text-[10px] flex items-center gap-1">
                    <Fuel className="w-3 h-3" /> Fuel
                  </div>
                  <div className="font-mono font-semibold text-emerald-400">{v.fuel_pct}%</div>
                </div>
              </div>

              <div className="text-xs text-slate-300 space-y-1">
                <div className="flex items-center gap-1.5">
                  <User className="w-3.5 h-3.5 text-slate-400" />
                  <span>{v.driver_name}</span>
                  <span className="text-slate-500 font-mono text-[10px]">({v.driver_phone})</span>
                </div>
                <div className="flex items-center gap-1.5 text-[11px] font-mono text-slate-400">
                  <Navigation className="w-3.5 h-3.5 text-cyan-400" />
                  <span>
                    GPS {v.current_lat.toFixed(4)}, {v.current_lng.toFixed(4)}
                  </span>
                </div>
              </div>

              {v.active_order_code && (
                <div className="p-2.5 rounded-lg bg-[#111a2e] border border-cyan-500/30 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono font-bold text-cyan-300">{v.active_order_code}</span>
                    <span className="font-mono text-[11px] text-slate-300">ETA {v.eta_minutes}m</span>
                  </div>
                  <div className="text-[11px] text-slate-300 truncate">{v.active_destination}</div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-emerald-400 transition-all duration-500" style={{ width: `${v.route_progress_pct}%` }} />
                  </div>
                  <div className="text-[10px] font-mono text-slate-400 text-right">{v.route_progress_pct}% route progress</div>
                </div>
              )}
            </div>

            {canUpdateDelivery && v.active_order_id && (
              <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-800">
                {v.status !== 'en_route' && (
                  <button
                    onClick={() => handleStatusChange(v.id, 'en_route')}
                    className="flex-1 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold"
                  >
                    Mark En Route
                  </button>
                )}
                <button
                  onClick={() => handleStatusChange(v.id, 'delivered')}
                  className="flex-1 flex items-center justify-center gap-1 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Confirm Delivered
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
