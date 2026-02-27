"""
Resource Allocator — distributes resources across mobile clinics
proportionally to cumulative risk, with constraints.
"""

import math
import pandas as pd
from config import RESOURCE_TYPES, RESOURCE_BASE, RESOURCE_SCALING


def allocate_resources(
    assignments: dict,
    total_resources: dict,
    village_df: pd.DataFrame,
) -> dict:
    """
    Allocate resources to each clinic proportionally to the cumulative
    risk score of assigned villages.

    Logic per resource type:
        1. Compute cumulative risk per clinic.
        2. raw_alloc = base + cumulative_risk × scaling_factor
        3. Normalize so total across clinics ≤ available supply.
        4. Ensure floor ≥ base for each clinic.

    Parameters
    ----------
    assignments : dict
        Output of clinic_assignment.assign_villages().
    total_resources : dict
        e.g. {'doctors': 10, 'nurses': 15, 'medicines': 500, ...}
    village_df : pd.DataFrame
        Must contain 'risk_score'.

    Returns
    -------
    dict[clinic_id] → dict of resource allocations.
    """
    # Step 1: Compute cumulative risk per clinic
    clinic_risks = {}
    for clinic_id, info in assignments.items():
        indices = info["village_indices"]
        if indices:
            cum_risk = village_df.loc[indices, "risk_score"].sum()
        else:
            cum_risk = 0.0
        clinic_risks[clinic_id] = cum_risk

    total_risk = sum(clinic_risks.values()) or 1.0

    # Step 2: Allocate each resource type
    allocations = {cid: {} for cid in assignments}

    for res in RESOURCE_TYPES:
        available = total_resources.get(res, 0)
        base = RESOURCE_BASE.get(res, 0)
        scale = RESOURCE_SCALING.get(res, 1.0)

        # Raw allocation per clinic
        raw = {}
        for cid in assignments:
            raw[cid] = base + clinic_risks[cid] * scale

        raw_total = sum(raw.values()) or 1.0

        # Normalize to fit within available supply
        for cid in assignments:
            proportion = raw[cid] / raw_total
            allocated = proportion * available
            # Ensure minimum floor
            allocated = max(allocated, base) if available >= base * len(assignments) else allocated
            allocations[cid][res] = int(math.floor(allocated))

        # Distribute any remainder to highest-risk clinic
        used = sum(allocations[cid][res] for cid in assignments)
        remainder = available - used
        if remainder > 0:
            # Give remainder to highest-risk clinic
            top_clinic = max(clinic_risks, key=clinic_risks.get)
            allocations[top_clinic][res] += remainder

        # Final safety check: cap at available
        total_used = sum(allocations[cid][res] for cid in assignments)
        if total_used > available:
            # Proportionally reduce (shouldn't happen, but safety)
            factor = available / total_used
            for cid in assignments:
                allocations[cid][res] = int(math.floor(allocations[cid][res] * factor))

    return allocations
