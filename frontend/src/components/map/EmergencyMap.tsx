import React from 'react';
import { Circle, CircleMarker, MapContainer, Polyline, Popup, TileLayer, Tooltip } from 'react-leaflet';
import { useSwarm } from '../../context/SwarmContext';
import { api } from '../../services/api';
import { RoadSegment } from '../../types/domain';
import { StatusBadge } from '../common/StatusBadge';

interface EmergencyMapProps {
  heightClass?: string;
  showDisasterZones?: boolean;
  showRoads?: boolean;
  showLogistics?: boolean;
  showVehicles?: boolean;
  previewWaypoints?: [number, number][];
}

const SEVERITY_COLORS: Record<string, string> = {
  critical: '#ef4444',
  high: '#f97316',
  moderate: '#eab308',
  low: '#22c55e',
};

const ROAD_COLORS: Record<string, { color: string; dashArray?: string; weight: number }> = {
  clear: { color: '#10b981', weight: 3 },
  congested: { color: '#eab308', dashArray: '6 4', weight: 3.5 },
  flooded: { color: '#06b6d4', dashArray: '8 5', weight: 4 },
  restricted: { color: '#f97316', dashArray: '5 5', weight: 4 },
  blocked: { color: '#ef4444', dashArray: '4 6', weight: 4.5 },
};

export const EmergencyMap: React.FC<EmergencyMapProps> = ({
  heightClass = 'h-[540px]',
  showDisasterZones = true,
  showRoads = true,
  showLogistics = true,
  showVehicles = true,
  previewWaypoints = [],
}) => {
  const { regions, warehouses, suppliers, roadSegments, vehicles, orders, hasPermission, pushToast, refreshAll } =
    useSwarm();

  const canModifyRoad = hasPermission('scenarios:inject') || hasPermission('orders:assign');

  const handleRoadToggle = async (seg: RoadSegment, nextStatus: RoadSegment['status']) => {
    try {
      const depth = nextStatus === 'blocked' ? 2.5 : nextStatus === 'flooded' ? 1.4 : nextStatus === 'clear' ? 0.0 : 0.3;
      await api.updateRoadStatus(seg.id, nextStatus, depth);
      pushToast('Road Status Updated', `${seg.name} marked ${nextStatus.toUpperCase()}.`, 'warning');
      await refreshAll();
    } catch (err: unknown) {
      pushToast('Update Blocked', err instanceof Error ? err.message : 'Unauthorized', 'error');
    }
  };

  return (
    <div className={`relative w-full ${heightClass} rounded-xl overflow-hidden border border-slate-800 bg-[#070d19]`}>
      <MapContainer center={[13.025, 80.11]} zoom={11} className="w-full h-full z-10" scrollWheelZoom={true}>
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Disaster Impact Zones */}
        {showDisasterZones &&
          regions.map((reg) => {
            const color = SEVERITY_COLORS[reg.severity] || '#eab308';
            return (
              <React.Fragment key={reg.id}>
                <Circle
                  center={[reg.latitude, reg.longitude]}
                  radius={reg.radius_km * 700}
                  pathOptions={{
                    color,
                    fillColor: color,
                    fillOpacity: reg.severity === 'critical' ? 0.22 : 0.14,
                    weight: 1.5,
                  }}
                >
                  <Popup>
                    <div className="space-y-1.5 min-w-[200px]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-xs text-white">{reg.name}</span>
                        <StatusBadge value={reg.severity} />
                      </div>
                      <div className="text-[11px] text-slate-300">
                        Hazard: <strong className="uppercase">{reg.hazard_type}</strong> | Pop: {reg.population.toLocaleString()}
                      </div>
                      <div className="grid grid-cols-2 gap-1 text-[10px] text-slate-400 font-mono">
                        <span>Rain: {reg.rainfall_mm_hr} mm/h</span>
                        <span>Flood: {reg.flood_level_m} m</span>
                        <span>Wind: {reg.wind_speed_kmh} km/h</span>
                        <span>Seismic: M{reg.seismic_magnitude}</span>
                      </div>
                    </div>
                  </Popup>
                </Circle>

                <CircleMarker
                  center={[reg.latitude, reg.longitude]}
                  radius={6}
                  pathOptions={{ color: '#fff', fillColor: color, fillOpacity: 0.95, weight: 1.5 }}
                >
                  <Tooltip direction="top" offset={[0, -6]} permanent={false}>
                    <span className="text-xs font-semibold">
                      {reg.code}: {reg.name} ({reg.severity.toUpperCase()})
                    </span>
                  </Tooltip>
                </CircleMarker>
              </React.Fragment>
            );
          })}

        {/* Road Network Segments */}
        {showRoads &&
          roadSegments.map((seg) => {
            const style = ROAD_COLORS[seg.status] || ROAD_COLORS.clear;
            if (!seg.waypoints || seg.waypoints.length < 2) return null;
            return (
              <Polyline
                key={seg.id}
                positions={seg.waypoints}
                pathOptions={{ color: style.color, weight: style.weight, dashArray: style.dashArray, opacity: 0.85 }}
              >
                <Popup>
                  <div className="space-y-2 min-w-[210px]">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-xs text-white">{seg.name}</span>
                      <StatusBadge value={seg.status} />
                    </div>
                    <div className="text-[11px] text-slate-300 font-mono">
                      {seg.distance_km} km | Flood: {seg.flood_depth_m}m | Penalty: {seg.hazard_penalty}x
                    </div>
                    {canModifyRoad && (
                      <div className="flex flex-wrap gap-1 pt-1 border-t border-slate-700">
                        {(['clear', 'congested', 'flooded', 'blocked'] as const).map((st) => (
                          <button
                            key={st}
                            onClick={() => handleRoadToggle(seg, st)}
                            className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase border ${
                              seg.status === st
                                ? 'bg-cyan-600 text-white border-cyan-400'
                                : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700'
                            }`}
                          >
                            {st}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </Popup>
              </Polyline>
            );
          })}

        {/* Warehouses & Suppliers */}
        {showLogistics &&
          warehouses.map((w) => (
            <CircleMarker
              key={w.id}
              center={[w.latitude, w.longitude]}
              radius={8}
              pathOptions={{ color: '#38bdf8', fillColor: '#0284c7', fillOpacity: 0.95, weight: 2 }}
            >
              <Popup>
                <div className="space-y-1 min-w-[180px]">
                  <div className="font-bold text-xs text-sky-300">
                    {w.code}: {w.name}
                  </div>
                  <div className="text-[11px] text-slate-300">
                    Available: <strong className="font-mono">{w.total_available.toLocaleString()}</strong> units
                  </div>
                  <div className="text-[11px] text-slate-400">
                    Low-stock alerts: <strong className="text-amber-400">{w.low_stock_count}</strong>
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          ))}

        {showLogistics &&
          suppliers.map((s) => (
            <CircleMarker
              key={s.id}
              center={[s.latitude, s.longitude]}
              radius={6}
              pathOptions={{ color: '#c084fc', fillColor: '#9333ea', fillOpacity: 0.9, weight: 1.5 }}
            >
              <Popup>
                <div className="space-y-1">
                  <div className="font-bold text-xs text-purple-300">SUPPLIER: {s.name}</div>
                  <div className="text-[11px] text-slate-300">{s.category_focus}</div>
                  <div className="text-[10px] font-mono text-slate-400">
                    Reliability {Math.round(s.reliability_score * 100)}% | Lead {s.lead_time_hours}h
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          ))}

        {/* Active Delivery Orders Destinations */}
        {showVehicles &&
          orders
            .filter((o) => o.status !== 'delivered' && o.status !== 'cancelled')
            .map((o) => (
              <CircleMarker
                key={o.id}
                center={[o.dest_lat, o.dest_lng]}
                radius={5}
                pathOptions={{ color: '#fef08a', fillColor: '#eab308', fillOpacity: 0.9, weight: 1.5 }}
              >
                <Popup>
                  <div className="space-y-1">
                    <div className="font-bold text-xs text-amber-300">{o.order_code}</div>
                    <div className="text-[11px] text-white">{o.destination_name}</div>
                    <StatusBadge value={o.status} />
                  </div>
                </Popup>
              </CircleMarker>
            ))}

        {/* Active Vehicle Routes & Moving Vehicles */}
        {showVehicles &&
          vehicles.map((v) => (
            <React.Fragment key={v.id}>
              {v.route_waypoints && v.route_waypoints.length >= 2 && (
                <Polyline
                  positions={v.route_waypoints}
                  pathOptions={{
                    color: v.status === 'rerouting' ? '#f97316' : '#22d3ee',
                    weight: 4,
                    dashArray: '10 6',
                    opacity: 0.95,
                  }}
                />
              )}
              <CircleMarker
                center={[v.current_lat, v.current_lng]}
                radius={7}
                pathOptions={{
                  color: '#ffffff',
                  fillColor: v.status === 'en_route' ? '#22c55e' : v.status === 'rerouting' ? '#f97316' : '#64748b',
                  fillOpacity: 1,
                  weight: 2,
                }}
              >
                <Popup>
                  <div className="space-y-1.5 min-w-[190px]">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-xs text-emerald-300 font-mono">{v.callsign}</span>
                      <StatusBadge value={v.status} />
                    </div>
                    <div className="text-[11px] text-slate-300">
                      Driver: {v.driver_name} ({v.vehicle_type.replace(/_/g, ' ')})
                    </div>
                    {v.active_order_code && (
                      <div className="text-[11px] text-cyan-300 font-mono">
                        Order: {v.active_order_code} | {v.route_progress_pct}% | ETA {v.eta_minutes}m
                      </div>
                    )}
                    <div className="text-[10px] text-slate-400 font-mono">
                      GPS: {v.current_lat.toFixed(4)}, {v.current_lng.toFixed(4)}
                    </div>
                  </div>
                </Popup>
              </CircleMarker>
            </React.Fragment>
          ))}

        {/* Route Preview Polyline */}
        {previewWaypoints.length >= 2 && (
          <Polyline
            positions={previewWaypoints}
            pathOptions={{ color: '#38bdf8', weight: 5, opacity: 0.95 }}
          />
        )}
      </MapContainer>

      {/* Map Legend Overlay */}
      <div className="absolute bottom-3 left-3 z-[400] bg-[#0b1120]/90 backdrop-blur-md border border-slate-700/80 rounded-lg px-3 py-2 text-[10px] text-slate-300 space-y-1 pointer-events-auto">
        <div className="font-semibold text-slate-200 uppercase tracking-wider mb-1">Tactical Legend</div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-red-500" /> Critical Zone</span>
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-sky-500" /> Warehouse</span>
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-purple-500" /> Supplier</span>
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-emerald-500 border border-white" /> Active Vehicle</span>
          <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-red-500 inline-block" /> Blocked Road</span>
          <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-cyan-400 inline-block" /> Safe Route</span>
        </div>
      </div>
    </div>
  );
};
