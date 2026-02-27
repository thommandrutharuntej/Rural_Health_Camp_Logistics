"""
Resource Consumption Tracker
────────────────────────────
Tracks resource usage per village visit and monitors remaining
resources per clinic, with alert thresholds.
"""

from typing import Dict, List, Tuple


def estimate_village_consumption(
    population: int,
    active_cases: int,
    risk_score: float,
) -> Dict[str, float]:
    """
    Estimate resources consumed when visiting a village.

    Based on:
    - Number of patients (estimated as active_cases * treatment_rate)
    - Population coverage factor

    Returns:
        dict of resource_type → amount consumed
    """
    from config import RESOURCE_PER_PATIENT

    # Estimated patients needing treatment: active cases + small % of population for screening
    estimated_patients = active_cases + int(population * 0.02 * risk_score)

    consumption = {}
    for resource, per_patient in RESOURCE_PER_PATIENT.items():
        consumption[resource] = round(estimated_patients * per_patient, 2)

    return consumption


def update_consumed(
    current_consumed: Dict[str, float],
    village_consumption: Dict[str, float],
) -> Dict[str, float]:
    """Add village consumption to running total."""
    updated = dict(current_consumed)
    for key, val in village_consumption.items():
        updated[key] = updated.get(key, 0.0) + val
    return updated


def get_remaining(
    allocated: Dict[str, float],
    consumed: Dict[str, float],
) -> Dict[str, float]:
    """Compute remaining resources."""
    remaining = {}
    for key, total in allocated.items():
        used = consumed.get(key, 0.0)
        remaining[key] = max(0, round(total - used, 2))
    return remaining


def get_resource_pct(
    allocated: Dict[str, float],
    consumed: Dict[str, float],
) -> Dict[str, float]:
    """Get remaining percentage for each resource."""
    pcts = {}
    for key, total in allocated.items():
        if total <= 0:
            pcts[key] = 0.0
        else:
            used = consumed.get(key, 0.0)
            pcts[key] = round(max(0, (total - used) / total) * 100, 1)
    return pcts


def check_alerts(
    allocated: Dict[str, float],
    consumed: Dict[str, float],
) -> List[Dict]:
    """
    Check for resource alerts.

    Returns:
        List of alert dicts with 'resource', 'level', 'message', 'remaining_pct'
    """
    from config import RESOURCE_LOW_THRESHOLD, RESOURCE_CRITICAL_THRESHOLD

    alerts = []
    for key, total in allocated.items():
        if total <= 0:
            continue
        used = consumed.get(key, 0.0)
        remaining_pct = max(0, (total - used) / total)

        if remaining_pct <= RESOURCE_CRITICAL_THRESHOLD:
            alerts.append({
                "resource": key,
                "level": "🔴 CRITICAL",
                "message": f"{key.replace('_', ' ').title()}: only {remaining_pct*100:.0f}% remaining! Resupply needed.",
                "remaining_pct": round(remaining_pct * 100, 1),
            })
        elif remaining_pct <= RESOURCE_LOW_THRESHOLD:
            alerts.append({
                "resource": key,
                "level": "⚠️ LOW",
                "message": f"{key.replace('_', ' ').title()}: {remaining_pct*100:.0f}% remaining.",
                "remaining_pct": round(remaining_pct * 100, 1),
            })

    return alerts


def compute_utilization(
    allocated: Dict[str, float],
    consumed: Dict[str, float],
) -> Dict[str, float]:
    """Compute resource utilization percentage (used / allocated)."""
    util = {}
    for key, total in allocated.items():
        if total <= 0:
            util[key] = 0.0
        else:
            util[key] = round(min(100, consumed.get(key, 0.0) / total * 100), 1)
    return util
