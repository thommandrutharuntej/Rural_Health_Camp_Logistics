"""
Route Optimizer — greedy nearest-neighbour TSP with risk-aware effective cost.
"""

import numpy as np
import pandas as pd
from config import ROAD_PENALTY


def optimize_route(
    village_df: pd.DataFrame,
    village_indices: list,
    hub: dict,
    distance_matrix: np.ndarray,
    index_map: dict,
) -> tuple[list, float]:
    """
    Compute an optimized itinerary for a single clinic using greedy
    nearest-neighbour with effective cost.

    Effective Cost = distance × road_penalty / risk_score

    The route starts and ends at the hub.

    Parameters
    ----------
    village_df : pd.DataFrame
        Full village DataFrame (with risk_score, road_condition columns).
    village_indices : list
        Indices into village_df for this clinic's assigned villages.
    hub : dict
        {'lat': float, 'lon': float} of the clinic hub.
    distance_matrix : np.ndarray
        Square distance matrix. Index 0 = hub, indices 1..N = villages.
    index_map : dict
        Maps village DataFrame index → distance matrix row/col index.

    Returns
    -------
    (ordered_route, total_distance)
        ordered_route : list of village DataFrame indices (hub not included,
                        but route is Hub → ordered villages → Hub)
        total_distance : float, total travel distance in km
    """
    if not village_indices:
        return [], 0.0

    hub_idx = 0  # Hub is always index 0 in the distance matrix
    unvisited = set(village_indices)
    route = []
    total_distance = 0.0
    current_matrix_idx = hub_idx

    while unvisited:
        best_cost = float("inf")
        best_village = None
        best_dist = 0.0

        for v_idx in unvisited:
            m_idx = index_map[v_idx]
            dist = distance_matrix[current_matrix_idx][m_idx]

            # Get road penalty and risk for effective cost
            road = village_df.loc[v_idx, "road_condition"]
            penalty = ROAD_PENALTY.get(road, 1.5)
            risk = max(village_df.loc[v_idx, "risk_score"], 0.01)  # Avoid div-by-zero

            effective_cost = dist * penalty / risk

            if effective_cost < best_cost:
                best_cost = effective_cost
                best_village = v_idx
                best_dist = dist

        route.append(best_village)
        total_distance += best_dist
        current_matrix_idx = index_map[best_village]
        unvisited.remove(best_village)

    # Return to hub
    if route:
        last_matrix_idx = index_map[route[-1]]
        total_distance += distance_matrix[last_matrix_idx][hub_idx]

    return route, round(total_distance, 2)


def build_clinic_distance_matrix(
    hub: dict,
    village_df: pd.DataFrame,
    village_indices: list,
) -> tuple[np.ndarray, dict]:
    """
    Build a local distance matrix for one clinic:
    index 0 = hub, then villages in order.

    Returns (matrix, index_map) where index_map maps
    village DataFrame index → matrix row/col.
    """
    from utils.distance import build_distance_matrix

    locations = [(hub["lat"], hub["lon"])]
    index_map = {}

    for i, v_idx in enumerate(village_indices):
        row = village_df.loc[v_idx]
        locations.append((row["latitude"], row["longitude"]))
        index_map[v_idx] = i + 1  # offset by 1 because hub is index 0

    matrix = build_distance_matrix(locations)
    return matrix, index_map
