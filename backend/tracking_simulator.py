"""
Live Clinic Tracking Simulator
──────────────────────────────
Simulates GPS movement of mobile clinics along their optimized routes.
Each clinic interpolates between route waypoints at a configurable speed,
adjusted by road condition.
"""

import math
import time
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class RoutePoint:
    """A single point on a clinic's route."""
    village_id: str
    village_name: str
    lat: float
    lon: float
    road_condition: str = "average"
    risk_score: float = 0.5
    visited: bool = False


@dataclass
class ClinicState:
    """Live state of a single mobile clinic."""
    clinic_id: int
    route: List[RoutePoint] = field(default_factory=list)
    current_index: int = 0      # index of last visited point
    progress: float = 0.0       # 0-1 between current and next point
    current_lat: float = 0.0
    current_lon: float = 0.0
    speed_kmh: float = 40.0
    started: bool = False
    finished: bool = False
    start_time: float = 0.0
    total_distance_km: float = 0.0
    distance_covered_km: float = 0.0
    # Resource tracking
    allocated_resources: Dict[str, float] = field(default_factory=dict)
    consumed_resources: Dict[str, float] = field(default_factory=dict)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance between two lat/lon points in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def build_clinic_states(
    assignments: Dict,
    village_df,
    hub_locations: List[Dict],
    allocated_resources: Dict,
    speed_kmh: float = 40.0,
) -> List[ClinicState]:
    """
    Build initial ClinicState objects from optimization results.

    Args:
        assignments: dict with 'clinics' list, each having 'itinerary'
        village_df: DataFrame with village data
        hub_locations: list of hub dicts with 'lat', 'lon'
        allocated_resources: dict mapping clinic_id → resource dict
        speed_kmh: base speed
    """
    states = []
    clinics = assignments.get("clinics", [])

    for i, clinic in enumerate(clinics):
        hub = hub_locations[i] if i < len(hub_locations) else hub_locations[0]
        itinerary = clinic.get("itinerary", [])

        route_points = []

        # Start at hub
        route_points.append(RoutePoint(
            village_id="HUB",
            village_name=f"Hub #{i+1}",
            lat=hub["lat"],
            lon=hub["lon"],
            road_condition="good",
            risk_score=0.0,
        ))

        # Route villages
        for vid in itinerary:
            row = village_df[village_df["village_id"] == vid]
            if row.empty:
                continue
            r = row.iloc[0]
            route_points.append(RoutePoint(
                village_id=str(r["village_id"]),
                village_name=str(r["village_name"]),
                lat=float(r["latitude"]),
                lon=float(r["longitude"]),
                road_condition=str(r.get("road_condition", "average")),
                risk_score=float(r.get("risk_score", 0.5)),
            ))

        # Return to hub
        route_points.append(RoutePoint(
            village_id="HUB_RETURN",
            village_name=f"Hub #{i+1} (Return)",
            lat=hub["lat"],
            lon=hub["lon"],
            road_condition="good",
            risk_score=0.0,
        ))

        # Compute total distance
        total_dist = sum(
            haversine_km(route_points[j].lat, route_points[j].lon,
                         route_points[j+1].lat, route_points[j+1].lon)
            for j in range(len(route_points) - 1)
        )

        res = allocated_resources.get(i, {})
        consumed = {k: 0.0 for k in res}

        state = ClinicState(
            clinic_id=i,
            route=route_points,
            current_lat=route_points[0].lat,
            current_lon=route_points[0].lon,
            speed_kmh=speed_kmh,
            total_distance_km=total_dist,
            allocated_resources=dict(res),
            consumed_resources=consumed,
        )
        states.append(state)

    return states


def get_road_speed_factor(road_condition: str) -> float:
    """Get speed multiplier for road condition."""
    from config import ROAD_SPEED_MULTIPLIER
    return ROAD_SPEED_MULTIPLIER.get(road_condition, 0.7)


def advance_clinic(state: ClinicState, elapsed_seconds: float) -> ClinicState:
    """
    Advance a clinic's position based on elapsed time.
    Updates current_lat, current_lon, progress, and marks villages as visited.
    """
    if state.finished or not state.route or len(state.route) < 2:
        state.finished = True
        return state

    if not state.started:
        state.started = True
        state.start_time = time.time()

    idx = state.current_index
    if idx >= len(state.route) - 1:
        state.finished = True
        return state

    current_pt = state.route[idx]
    next_pt = state.route[idx + 1]

    seg_dist = haversine_km(current_pt.lat, current_pt.lon,
                            next_pt.lat, next_pt.lon)

    # Effective speed adjusted by road condition of next segment
    road_factor = get_road_speed_factor(next_pt.road_condition)
    effective_speed = state.speed_kmh * road_factor  # km/h
    effective_speed_kps = effective_speed / 3600.0    # km/s

    if seg_dist < 0.001:  # negligible distance
        state.route[idx].visited = True
        state.current_index += 1
        return advance_clinic(state, elapsed_seconds)

    # Distance to travel in this update
    distance_step = effective_speed_kps * elapsed_seconds

    # How much progress does this represent on current segment?
    progress_step = distance_step / seg_dist
    state.progress += progress_step
    state.distance_covered_km += distance_step

    if state.progress >= 1.0:
        # Arrived at next point
        state.route[idx].visited = True
        state.current_index += 1
        state.progress = 0.0
        state.current_lat = next_pt.lat
        state.current_lon = next_pt.lon

        if state.current_index >= len(state.route) - 1:
            state.finished = True
    else:
        # Interpolate position
        state.current_lat = current_pt.lat + state.progress * (next_pt.lat - current_pt.lat)
        state.current_lon = current_pt.lon + state.progress * (next_pt.lon - current_pt.lon)

    return state


def get_clinic_status(state: ClinicState) -> Dict:
    """Get a summary dict of the clinic's current status."""
    if state.finished:
        return {
            "clinic_id": state.clinic_id,
            "status": "✅ Completed",
            "current_village": "Hub (returned)",
            "next_village": "—",
            "distance_remaining_km": 0.0,
            "progress_pct": 100.0,
            "lat": state.current_lat,
            "lon": state.current_lon,
        }

    idx = state.current_index
    current_name = state.route[idx].village_name if idx < len(state.route) else "—"
    next_name = state.route[idx + 1].village_name if idx + 1 < len(state.route) else "—"

    remaining = state.total_distance_km - state.distance_covered_km
    pct = (state.distance_covered_km / state.total_distance_km * 100) if state.total_distance_km > 0 else 0

    return {
        "clinic_id": state.clinic_id,
        "status": "🚑 En Route",
        "current_village": current_name,
        "next_village": next_name,
        "distance_remaining_km": max(0, round(remaining, 2)),
        "progress_pct": min(100, round(pct, 1)),
        "lat": state.current_lat,
        "lon": state.current_lon,
    }
