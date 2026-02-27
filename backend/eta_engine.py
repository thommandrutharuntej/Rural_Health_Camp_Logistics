"""
ETA & Delay Prediction Engine
─────────────────────────────
Computes estimated time of arrival for each clinic at each village,
accounting for road conditions. Provides delay status indicators.
"""

from typing import List, Dict, Tuple
import math


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance in km."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def compute_segment_eta(
    distance_km: float,
    speed_kmh: float,
    road_condition: str,
) -> float:
    """
    Compute ETA in minutes for a single route segment.

    Args:
        distance_km: distance of the segment
        speed_kmh: base clinic speed
        road_condition: 'good', 'average', 'poor'

    Returns:
        estimated travel time in minutes
    """
    from config import ROAD_SPEED_MULTIPLIER
    road_factor = ROAD_SPEED_MULTIPLIER.get(road_condition, 0.7)
    effective_speed = speed_kmh * road_factor
    if effective_speed <= 0:
        return float("inf")
    return (distance_km / effective_speed) * 60  # convert hours to minutes


def compute_route_etas(
    route_points: list,
    speed_kmh: float = 40.0,
) -> List[Dict]:
    """
    Compute cumulative ETA for each stop along a clinic's route.

    Args:
        route_points: list of RoutePoint or dicts with lat, lon, road_condition, village_name
        speed_kmh: base speed

    Returns:
        List of dicts with village_name, segment_distance_km, segment_eta_min,
        cumulative_eta_min, baseline_eta_min (no road penalty)
    """
    results = []
    cumulative = 0.0
    baseline_cumulative = 0.0

    for i in range(1, len(route_points)):
        prev = route_points[i - 1]
        curr = route_points[i]

        p_lat = prev.lat if hasattr(prev, 'lat') else prev['lat']
        p_lon = prev.lon if hasattr(prev, 'lon') else prev['lon']
        c_lat = curr.lat if hasattr(curr, 'lat') else curr['lat']
        c_lon = curr.lon if hasattr(curr, 'lon') else curr['lon']
        road = curr.road_condition if hasattr(curr, 'road_condition') else curr.get('road_condition', 'average')
        name = curr.village_name if hasattr(curr, 'village_name') else curr.get('village_name', f'Stop {i}')

        dist = haversine_km(p_lat, p_lon, c_lat, c_lon)

        eta_min = compute_segment_eta(dist, speed_kmh, road)
        baseline_min = (dist / speed_kmh) * 60 if speed_kmh > 0 else 0

        cumulative += eta_min
        baseline_cumulative += baseline_min

        results.append({
            "stop_index": i,
            "village_name": name,
            "segment_distance_km": round(dist, 2),
            "segment_eta_min": round(eta_min, 1),
            "cumulative_eta_min": round(cumulative, 1),
            "baseline_eta_min": round(baseline_cumulative, 1),
        })

    return results


def get_delay_status(
    actual_eta_min: float,
    baseline_eta_min: float,
) -> Tuple[str, str]:
    """
    Determine delay status based on ETA vs baseline.

    Returns:
        (emoji_status, label) e.g. ("🟢", "On Time")
    """
    from config import DELAY_MINOR_FACTOR, DELAY_CRITICAL_FACTOR

    if baseline_eta_min <= 0:
        return "🟢", "On Time"

    ratio = actual_eta_min / baseline_eta_min

    if ratio >= DELAY_CRITICAL_FACTOR:
        return "🔴", "Critical Delay"
    elif ratio >= DELAY_MINOR_FACTOR:
        return "🟠", "Minor Delay"
    else:
        return "🟢", "On Time"


def format_eta(minutes: float) -> str:
    """Format minutes into human-readable string."""
    if minutes < 1:
        return "< 1 min"
    elif minutes < 60:
        return f"{int(minutes)} min"
    else:
        h = int(minutes // 60)
        m = int(minutes % 60)
        return f"{h}h {m}m"
