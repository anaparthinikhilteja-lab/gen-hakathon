import heapq
import math
from dataclasses import dataclass
from typing import Iterable
from app.db.models import RoadNode, RoadSegment


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@dataclass
class RouteResult:
    feasible: bool
    segment_ids: list[str]
    segment_names: list[str]
    waypoints: list[list[float]]
    distance_km: float
    duration_min: int
    safety_score: float
    avoided_hazards: list[str]
    reason: str


def nearest_node_id(lat: float, lng: float, nodes: Iterable[RoadNode]) -> str | None:
    best_id = None
    best_dist = float("inf")
    for n in nodes:
        d = haversine_km(lat, lng, n.latitude, n.longitude)
        if d < best_dist:
            best_dist = d
            best_id = n.id
    return best_id


def calculate_optimal_route(
    origin_lat: float,
    origin_lng: float,
    dest_lat: float,
    dest_lng: float,
    nodes: list[RoadNode],
    segments: list[RoadSegment],
    vehicle_clearance_m: float = 0.5,
) -> RouteResult:
    """Compute safety-weighted optimal route using Dijkstra over the road network."""
    # Airborne / drone asset can traverse direct corridor regardless of road flood depth
    if vehicle_clearance_m >= 50.0:
        dist = round(max(1.5, haversine_km(origin_lat, origin_lng, dest_lat, dest_lng) * 1.08), 2)
        dur = max(6, int((dist / 78.0) * 60))
        return RouteResult(
            feasible=True,
            segment_ids=[],
            segment_names=["Direct Aerial Relief Corridor"],
            waypoints=[[origin_lat, origin_lng], [dest_lat, dest_lng]],
            distance_km=dist,
            duration_min=dur,
            safety_score=99.0,
            avoided_hazards=[],
            reason="Aerial/rotorcraft corridor bypasses ground flood and road blockages.",
        )

    if not nodes or not segments:
        dist = round(haversine_km(origin_lat, origin_lng, dest_lat, dest_lng), 2)
        return RouteResult(
            feasible=True,
            segment_ids=[],
            segment_names=["Direct Corridor"],
            waypoints=[[origin_lat, origin_lng], [dest_lat, dest_lng]],
            distance_km=dist,
            duration_min=max(8, int((dist / 45.0) * 60)),
            safety_score=85.0,
            avoided_hazards=[],
            reason="No graph segments defined; fallback direct corridor used.",
        )

    start_node = nearest_node_id(origin_lat, origin_lng, nodes)
    end_node = nearest_node_id(dest_lat, dest_lng, nodes)
    if not start_node or not end_node:
        return RouteResult(False, [], [], [], 0.0, 0, 0.0, [], "Unable to snap endpoints to road network.")

    adj: dict[str, list[tuple[str, RoadSegment, float, float]]] = {n.id: [] for n in nodes}
    avoided_hazards: list[str] = []

    for seg in segments:
        if seg.status == "blocked":
            avoided_hazards.append(f"{seg.name} (blocked)")
            continue
        if seg.flood_depth_m > vehicle_clearance_m:
            avoided_hazards.append(f"{seg.name} (flood {seg.flood_depth_m:.1f}m > vehicle clearance {vehicle_clearance_m:.2f}m)")
            continue
        if seg.status == "restricted" and vehicle_clearance_m < 0.8:
            avoided_hazards.append(f"{seg.name} (restricted landslide/debris risk)")
            continue

        # Effective traversal cost in minutes weighted by hazard_penalty
        effective_speed = max(15.0, seg.base_speed_kmh / max(1.0, seg.hazard_penalty))
        travel_min = (seg.distance_km / effective_speed) * 60.0
        cost = travel_min * (1.0 + 0.35 * max(0.0, seg.hazard_penalty - 1.0))

        adj.setdefault(seg.from_node_id, []).append((seg.to_node_id, seg, cost, travel_min))
        adj.setdefault(seg.to_node_id, []).append((seg.from_node_id, seg, cost, travel_min))

    # Dijkstra shortest weighted path
    dist_cost: dict[str, float] = {start_node: 0.0}
    prev: dict[str, tuple[str, RoadSegment, float]] = {}
    heap: list[tuple[float, str]] = [(0.0, start_node)]

    while heap:
        curr_cost, u = heapq.heappop(heap)
        if u == end_node:
            break
        if curr_cost > dist_cost.get(u, float("inf")):
            continue
        for v, seg, edge_cost, edge_min in adj.get(u, []):
            cand = curr_cost + edge_cost
            if cand < dist_cost.get(v, float("inf")):
                dist_cost[v] = cand
                prev[v] = (u, seg, edge_min)
                heapq.heappush(heap, (cand, v))

    if start_node != end_node and end_node not in prev:
        return RouteResult(
            feasible=False,
            segment_ids=[],
            segment_names=[],
            waypoints=[],
            distance_km=0.0,
            duration_min=0,
            safety_score=0.0,
            avoided_hazards=list(dict.fromkeys(avoided_hazards)),
            reason="All ground corridors blocked or exceed vehicle flood clearance; amphibious or aerial asset required.",
        )

    # Reconstruct path
    path_segs: list[RoadSegment] = []
    total_min = 0.0
    curr = end_node
    while curr != start_node:
        u, seg, edge_min = prev[curr]
        path_segs.append(seg)
        total_min += edge_min
        curr = u
    path_segs.reverse()

    waypoints: list[list[float]] = [[origin_lat, origin_lng]]
    total_km = 0.0
    penalty_sum = 0.0
    node_map = {n.id: n for n in nodes}

    curr_node = start_node
    for seg in path_segs:
        total_km += seg.distance_km
        penalty_sum += seg.hazard_penalty
        pts = list(seg.waypoints_json or [])
        if seg.to_node_id == curr_node:
            pts = list(reversed(pts))
            curr_node = seg.from_node_id
        else:
            curr_node = seg.to_node_id
        for pt in pts:
            if not waypoints or waypoints[-1] != pt:
                waypoints.append(pt)

    if waypoints[-1] != [dest_lat, dest_lng]:
        waypoints.append([dest_lat, dest_lng])

    # Add endpoint snap overhead if nonzero
    end_n = node_map.get(end_node)
    if end_n:
        tail_km = haversine_km(end_n.latitude, end_n.longitude, dest_lat, dest_lng)
        if tail_km > 0.3:
            total_km += tail_km
            total_min += (tail_km / 35.0) * 60.0

    avg_pen = penalty_sum / max(1, len(path_segs))
    safety_score = round(max(45.0, min(99.5, 102.0 - avg_pen * 8.0)), 1)

    return RouteResult(
        feasible=True,
        segment_ids=[s.id for s in path_segs],
        segment_names=[s.name for s in path_segs],
        waypoints=waypoints,
        distance_km=round(max(1.0, total_km), 2),
        duration_min=max(5, int(round(total_min))),
        safety_score=safety_score,
        avoided_hazards=list(dict.fromkeys(avoided_hazards))[:4],
        reason=(
            f"Safe corridor selected via {' -> '.join(s.name for s in path_segs) or 'Direct Hub Approach'}; "
            f"safety score {safety_score}%."
        ),
    )
