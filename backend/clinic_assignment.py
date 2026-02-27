"""
Clinic Assignment — divides villages among mobile clinics with load balancing.
"""

import pandas as pd


def assign_villages(
    df: pd.DataFrame,
    num_clinics: int,
    hub_locations: list[dict],
) -> dict:
    """
    Assign villages to clinics using risk-balanced round-robin.

    Algorithm:
        1. Sort villages by risk_score descending (highest-risk first).
        2. Round-robin assign so that high-risk villages are evenly distributed.

    Parameters
    ----------
    df : pd.DataFrame
        Must contain 'risk_score' column.
    num_clinics : int
        Number of mobile clinics.
    hub_locations : list of dict
        Each dict has {'lat': float, 'lon': float} for the clinic's starting hub.

    Returns
    -------
    dict with keys as clinic IDs (1-indexed) and values as dicts:
        {
            'hub': {'lat': ..., 'lon': ...},
            'village_indices': [list of DataFrame indices],
        }
    """
    if num_clinics <= 0:
        raise ValueError("num_clinics must be >= 1")

    # Sort by risk descending
    sorted_df = df.sort_values("risk_score", ascending=False)

    # Initialize assignments
    assignments = {}
    for c in range(num_clinics):
        hub = hub_locations[c] if c < len(hub_locations) else hub_locations[-1]
        assignments[c + 1] = {
            "hub": hub,
            "village_indices": [],
        }

    # Round-robin assignment
    for i, idx in enumerate(sorted_df.index):
        clinic_id = (i % num_clinics) + 1
        assignments[clinic_id]["village_indices"].append(idx)

    return assignments
