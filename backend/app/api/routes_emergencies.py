from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.routes_ws import ws_manager
from app.auth.rbac import require_roles
from app.db.database import get_db
from app.db.models import DisasterRegion, EmergencyAlert, RoadNode, RoadSegment
from app.integrations.routing import calculate_optimal_route
from app.schemas.domain import (
    RoadStatusUpdateRequest,
    RouteCalculationRequest,
    ScenarioInjectRequest,
    UserProfile,
)
from app.services.simulation import inject_scenario

router = APIRouter(prefix="/api/emergencies", tags=["Emergencies & Map Routing"])


@router.get("/regions")
def list_regions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    regions = db.query(DisasterRegion).all()
    return [
        {
            "id": r.id,
            "code": r.code,
            "name": r.name,
            "hazard_type": r.hazard_type,
            "severity": r.severity,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "radius_km": r.radius_km,
            "population": r.population,
            "vulnerable_population": r.vulnerable_population,
            "critical_facilities_count": r.critical_facilities_count,
            "rainfall_mm_hr": r.rainfall_mm_hr,
            "flood_level_m": r.flood_level_m,
            "wind_speed_kmh": r.wind_speed_kmh,
            "seismic_magnitude": r.seismic_magnitude,
            "status": r.status,
            "telemetry_source": r.telemetry_source,
            "updated_at": r.updated_at,
        }
        for r in regions
    ]


@router.get("/alerts")
def list_alerts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    alerts = db.query(EmergencyAlert).order_by(EmergencyAlert.created_at.desc()).limit(50).all()
    return [
        {
            "id": a.id,
            "region_id": a.region_id,
            "title": a.title,
            "description": a.description,
            "severity": a.severity,
            "category": a.category,
            "source_agent": a.source_agent,
            "is_active": a.is_active,
            "acknowledged": a.acknowledged,
            "execution_mode": a.execution_mode,
            "created_at": a.created_at,
        }
        for a in alerts
    ]


@router.post("/alerts/{alert_id}/ack")
def acknowledge_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "emergency_officer", "logistics_manager"])),
) -> dict[str, Any]:
    alert = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    return {"status": "acknowledged", "id": alert_id}


@router.get("/roads")
def list_road_network(db: Session = Depends(get_db)) -> dict[str, Any]:
    nodes = db.query(RoadNode).all()
    segments = db.query(RoadSegment).all()
    return {
        "nodes": [
            {
                "id": n.id,
                "name": n.name,
                "node_type": n.node_type,
                "latitude": n.latitude,
                "longitude": n.longitude,
            }
            for n in nodes
        ],
        "segments": [
            {
                "id": s.id,
                "name": s.name,
                "from_node_id": s.from_node_id,
                "to_node_id": s.to_node_id,
                "distance_km": s.distance_km,
                "base_speed_kmh": s.base_speed_kmh,
                "status": s.status,
                "hazard_penalty": s.hazard_penalty,
                "flood_depth_m": s.flood_depth_m,
                "waypoints": s.waypoints_json,
            }
            for s in segments
        ],
    }


@router.patch("/roads/{segment_id}")
async def update_road_status(
    segment_id: str,
    payload: RoadStatusUpdateRequest,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "emergency_officer", "logistics_manager"])),
) -> dict[str, Any]:
    seg = db.query(RoadSegment).filter(RoadSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Road segment not found")

    seg.status = payload.status
    if payload.flood_depth_m is not None:
        seg.flood_depth_m = payload.flood_depth_m

    penalty_map = {"clear": 1.0, "congested": 1.35, "flooded": 2.2, "restricted": 3.5, "blocked": 99.0}
    seg.hazard_penalty = penalty_map.get(payload.status, 1.0)
    db.commit()
    await ws_manager.broadcast("road_updated", {"segment_id": segment_id, "status": seg.status})
    return {"status": "updated", "segment_id": segment_id, "road_status": seg.status}


@router.post("/route-preview")
def preview_optimal_route(payload: RouteCalculationRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    nodes = db.query(RoadNode).all()
    segments = db.query(RoadSegment).all()
    res = calculate_optimal_route(
        payload.origin_lat,
        payload.origin_lng,
        payload.dest_lat,
        payload.dest_lng,
        nodes,
        segments,
        vehicle_clearance_m=payload.vehicle_clearance_m,
    )
    return {
        "feasible": res.feasible,
        "segment_ids": res.segment_ids,
        "segment_names": res.segment_names,
        "waypoints": res.waypoints,
        "distance_km": res.distance_km,
        "duration_min": res.duration_min,
        "safety_score": res.safety_score,
        "avoided_hazards": res.avoided_hazards,
        "reason": res.reason,
    }


@router.post("/scenarios")
async def trigger_scenario(
    payload: ScenarioInjectRequest,
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_roles(["emergency_admin", "emergency_officer"])),
) -> dict[str, Any]:
    result = inject_scenario(db, payload.scenario_type, payload.region_id)
    await ws_manager.broadcast("scenario_injected", {"scenario_type": payload.scenario_type})
    return {"status": "executed", "result": result}
