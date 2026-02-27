"""
Dynamic Re-routing Engine
─────────────────────────
Simulates outbreak spikes and road condition changes,
then re-optimizes remaining clinic routes in response.
"""

import random
import pandas as pd
from typing import Dict, List, Tuple

from backend.risk_engine import calculate_risk_scores
from backend.route_optimizer import optimize_route, build_clinic_distance_matrix


def simulate_outbreak_spike(
    village_df: pd.DataFrame,
    num_villages: int = 2,
    seed: int = None,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Simulate a sudden outbreak spike in random villages.
    Increases active_cases and may escalate severity.

    Returns:
        (updated_df, list_of_affected_village_names)
    """
    if seed is not None:
        random.seed(seed)

    df = village_df.copy()
    n = min(num_villages, len(df))
    affected_idx = random.sample(range(len(df)), n)
    affected_names = []

    for idx in affected_idx:
        # Increase cases by 50-200%
        multiplier = random.uniform(1.5, 3.0)
        df.at[df.index[idx], "active_cases"] = int(
            df.iloc[idx]["active_cases"] * multiplier
        )
        # Possibly escalate severity
        current = df.iloc[idx]["disease_severity"]
        if current == "mild":
            df.at[df.index[idx], "disease_severity"] = random.choice(["moderate", "severe"])
        elif current == "moderate":
            df.at[df.index[idx], "disease_severity"] = "severe"

        affected_names.append(df.iloc[idx]["village_name"])

    return df, affected_names


def simulate_road_change(
    village_df: pd.DataFrame,
    num_villages: int = 2,
    seed: int = None,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Simulate road condition degradation in random villages.

    Returns:
        (updated_df, list_of_affected_village_names)
    """
    if seed is not None:
        random.seed(seed)

    df = village_df.copy()
    n = min(num_villages, len(df))
    affected_idx = random.sample(range(len(df)), n)
    affected_names = []

    for idx in affected_idx:
        current = df.iloc[idx]["road_condition"]
        if current == "good":
            df.at[df.index[idx], "road_condition"] = random.choice(["average", "poor"])
        elif current == "average":
            df.at[df.index[idx], "road_condition"] = "poor"
        affected_names.append(df.iloc[idx]["village_name"])

    return df, affected_names


def reroute_remaining(
    clinic_id: int,
    visited_village_ids: List[str],
    village_df: pd.DataFrame,
    hub: Dict,
    weights: Dict,
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Re-optimize the remaining route for a clinic after dynamic events.

    Args:
        clinic_id: which clinic
        visited_village_ids: villages already visited (exclude from route)
        village_df: updated village DataFrame (with new risk data)
        hub: hub location dict {'lat', 'lon'}
        weights: risk weights

    Returns:
        (recalculated_village_df, new_itinerary_order)
    """
    # Recalculate risk scores with updated data
    df = calculate_risk_scores(village_df, weights)

    # Filter to only unvisited villages assigned to this clinic
    remaining = df[~df["village_id"].astype(str).isin(visited_village_ids)]

    if remaining.empty:
        return df, []

    # Build distance matrix for remaining villages
    dist_matrix = build_clinic_distance_matrix(remaining, hub)

    # Re-optimize route through remaining villages
    new_itinerary = optimize_route(remaining, hub, dist_matrix)

    return df, new_itinerary
