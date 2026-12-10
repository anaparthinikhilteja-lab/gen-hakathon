import React, { useState } from 'react';
import { Compass, Layers, Navigation, Route, ShieldAlert } from 'lucide-react';
import { useSwarm } from '../context/SwarmContext';
import { api } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { EmergencyMap } from '../components/map/EmergencyMap';

export const LiveMapPage: React.FC = () => {
  const { warehouses, regions, roadSegments, vehicles, pushToast } = useSwarm();

  const [showDisasterZones, setShowDisasterZones] = useState(true);
  const [showRoads, setShowRoads] = useState(true);
  const [showLogistics, setShowLogistics] = useState(true);
  const [showVehicles, setShowVehicles] = useState(true);

  const [originWhId, setOriginWhId] = useState('wh-central');
  const [destRegionId, setDestRegionId] = useState('reg-delta');
  const [clearanceM, setClearanceM] = useState(0.55);
  const [previewWaypoints, setPreviewWaypoints] = useState<[number, number][]>([]);
  const [routeResult, setRouteResult] = useState<{
    feasible: boolean;
    distance_km: number;
    duration_min: number;
    safety_score: number;
    segment_names: string[];
    avoided_hazards: string[];
    reason: string;
  } | null>(null);

  const runRoutePreview = async () => {
    const wh = warehouses.find((w) => w.id === originWhId) || warehouses[0];
    const reg = regions.find((r) => r.id === destRegionId) || regions[0];
    if (!wh || !reg) return;

    try {
      const res = await api.previewRoute({
        origin_lat: wh.latitude,
        origin_lng: wh.longitude,
        dest_lat: reg.latitude,
        dest_lng: reg.longitude,
        vehicle_clearance_m: clearanceM,
      });
      setPreviewWaypoints(res.waypoints);
      setRouteResult(res);
    } catch (err: unknown) {
      pushToast('Route Calculation Error', err instanceof Error ? err.message : 'Failed', 'error');
    }
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 xl:grid-cols-4 gap-4">
        {/* Interactive Map Viewport */}
        <div className="xl:col-span-3 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0b1120] border border-slate-800 rounded-xl px-4 py-2.5">
            <div className="flex items-center gap-2 text-xs font-semibold text-white">
              <Layers className="w-4 h-4 text-cyan-400" />
              <span>Map Layers</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {[
                { label: 'Disaster Zones', active: showDisasterZones, toggle: () => setShowDisasterZones((v) => !v) },
                { label: 'Roads & Hazards', active: showRoads, toggle: () => setShowRoads((v) => !v) },
                { label: 'Warehouses & Suppliers', active: showLogistics, toggle: () => setShowLogistics((v) => !v) },
                { label: 'Fleet & Live Routes', active: showVehicles, toggle: () => setShowVehicles((v) => !v) },
              ].map((layer) => (
                <button
                  key={layer.label}
                  onClick={layer.toggle}
                  className={`px-2.5 py-1 rounded-md text-xs font-medium border transition-colors ${
                    layer.active
                      ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40'
                      : 'bg-[#111a2e] text-slate-400 border-slate-800 hover:text-slate-200'
                  }`}
                >
                  {layer.label}
                </button>
              ))}
            </div>
          </div>

          <EmergencyMap
            heightClass="h-[580px]"
            showDisasterZones={showDisasterZones}
            showRoads={showRoads}
            showLogistics={showLogistics}
            showVehicles={showVehicles}
            previewWaypoints={previewWaypoints}
          />
        </div>

        {/* Tactical Route Simulator & Hazard Inspector */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 space-y-3">
            <div className="flex items-center gap-2">
              <Route className="w-4 h-4 text-cyan-400" />
              <h2 className="text-sm font-semibold text-white">Route Optimisation Tester</h2>
            </div>
            <p className="text-[11px] text-slate-400">
              Test safety-weighted Dijkstra pathfinding across flooded and blocked segments. Click any road segment on the map to toggle closures live.
            </p>

            <div className="space-y-2.5 text-xs">
              <div>
                <label className="block text-slate-400 mb-1">Origin Warehouse</label>
                <select
                  value={originWhId}
                  onChange={(e) => setOriginWhId(e.target.value)}
                  className="w-full bg-[#111a2e] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.code} — {w.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Destination Disaster Zone</label>
                <select
                  value={destRegionId}
                  onChange={(e) => setDestRegionId(e.target.value)}
                  className="w-full bg-[#111a2e] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200"
                >
                  {regions.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.code} — {r.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-400 mb-1">Vehicle Flood Clearance</label>
                <select
                  value={clearanceM}
                  onChange={(e) => setClearanceM(Number(e.target.value))}
                  className="w-full bg-[#111a2e] border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200"
                >
                  <option value={0.45}>Medical Van (0.45m)</option>
                  <option value={0.55}>Heavy Cargo Truck (0.55m)</option>
                  <option value={1.25}>High-Clearance 4x4 (1.25m)</option>
                  <option value={2.5}>Amphibious Carrier (2.50m)</option>
                  <option value={99}>Cargo Rotorcraft / Drone (Airborne)</option>
                </select>
              </div>

              <button
                onClick={runRoutePreview}
                className="w-full flex items-center justify-center gap-1.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-semibold transition-colors"
              >
                <Navigation className="w-3.5 h-3.5" />
                Calculate Safe Route
              </button>
            </div>

            {routeResult && (
              <div className="p-3 rounded-lg bg-[#111a2e] border border-slate-700/80 space-y-1.5 text-[11px]">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white">Path Analysis</span>
                  <StatusBadge value={routeResult.feasible ? 'clear' : 'blocked'} label={routeResult.feasible ? 'SAFE ROUTE' : 'IMPASSABLE'} />
                </div>
                {routeResult.feasible && (
                  <div className="font-mono text-cyan-300">
                    {routeResult.distance_km} km | ETA {routeResult.duration_min} min | Safety {routeResult.safety_score}%
                  </div>
                )}
                <p className="text-slate-300 leading-snug">{routeResult.reason}</p>
                {routeResult.avoided_hazards.length > 0 && (
                  <div className="text-amber-300/90 text-[10px]">
                    Avoided: {routeResult.avoided_hazards.join('; ')}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Road Hazard Monitor */}
          <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 space-y-2.5">
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-orange-400" />
              <h2 className="text-sm font-semibold text-white">Corridor Hazard Feed</h2>
            </div>
            <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
              {roadSegments
                .filter((s) => s.status !== 'clear')
                .map((s) => (
                  <div key={s.id} className="p-2.5 rounded-lg bg-[#111a2e] border border-slate-800 flex items-center justify-between gap-2">
                    <div>
                      <div className="text-xs font-semibold text-slate-200">{s.name}</div>
                      <div className="text-[10px] font-mono text-slate-400">
                        Flood {s.flood_depth_m}m | Penalty {s.hazard_penalty}x
                      </div>
                    </div>
                    <StatusBadge value={s.status} />
                  </div>
                ))}
            </div>
          </div>

          {/* Active En-Route Vehicles */}
          <div className="rounded-xl border border-slate-800 bg-[#0b1120] p-4 space-y-2">
            <div className="flex items-center gap-2">
              <Compass className="w-4 h-4 text-emerald-400" />
              <h2 className="text-sm font-semibold text-white">Moving Convoys</h2>
            </div>
            {vehicles.filter((v) => v.status === 'en_route' || v.status === 'rerouting').length === 0 ? (
              <p className="text-xs text-slate-400">No vehicles currently en route.</p>
            ) : (
              vehicles
                .filter((v) => v.status === 'en_route' || v.status === 'rerouting')
                .map((v) => (
                  <div key={v.id} className="p-2.5 rounded-lg bg-[#111a2e] border border-slate-800 space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono font-bold text-white">{v.callsign}</span>
                      <StatusBadge value={v.status} />
                    </div>
                    <div className="text-[11px] text-slate-400 truncate">{v.active_destination || v.active_order_code}</div>
                    <div className="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                      <div className="bg-cyan-400 h-full transition-all duration-500" style={{ width: `${v.route_progress_pct}%` }} />
                    </div>
                    <div className="flex justify-between text-[10px] font-mono text-slate-400">
                      <span>{v.route_progress_pct}% complete</span>
                      <span>ETA {v.eta_minutes}m</span>
                    </div>
                  </div>
                ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
