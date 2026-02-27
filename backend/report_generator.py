"""
Report Generator — creates a Markdown-formatted logistics report.
"""

import pandas as pd


def generate_report(
    results: list[dict],
    village_df: pd.DataFrame,
) -> str:
    """
    Generate a Markdown report summarising the logistics optimization.

    Parameters
    ----------
    results : list of dict, one per clinic:
        {
            'clinic_id': int,
            'hub': {'lat': float, 'lon': float},
            'route': list of DataFrame indices (ordered),
            'total_distance': float (km),
            'resources': {'doctors': int, 'nurses': int, ...},
            'village_indices': list of DataFrame indices,
        }
    village_df : pd.DataFrame
        Full village data with risk columns.

    Returns
    -------
    str : Markdown formatted report.
    """
    lines = []
    lines.append("# 🏥 Rural Health-Camp Logistics Report\n")
    lines.append(f"**Total Villages:** {len(village_df)}")
    lines.append(f"**Total Clinics:** {len(results)}\n")

    # Summary statistics
    high = (village_df["risk_category"] == "High").sum()
    med = (village_df["risk_category"] == "Medium").sum()
    low = (village_df["risk_category"] == "Low").sum()
    lines.append("## Risk Distribution\n")
    lines.append(f"| Category | Count |")
    lines.append(f"|----------|-------|")
    lines.append(f"| 🔴 High   | {high}  |")
    lines.append(f"| 🟡 Medium | {med}  |")
    lines.append(f"| 🟢 Low    | {low}  |")
    lines.append("")

    # Per-clinic details
    lines.append("---\n")
    for r in results:
        cid = r["clinic_id"]
        lines.append(f"## Mobile Clinic {cid}\n")
        lines.append(f"**Hub:** ({r['hub']['lat']:.4f}, {r['hub']['lon']:.4f})\n")

        # Route
        route_names = []
        for idx in r["route"]:
            name = village_df.loc[idx, "village_name"]
            vid = village_df.loc[idx, "village_id"]
            route_names.append(f"{name} ({vid})")

        route_str = "Hub → " + " → ".join(route_names) + " → Hub" if route_names else "No villages assigned"
        lines.append(f"**Route:** {route_str}\n")
        lines.append(f"**Total Distance:** {r['total_distance']:.1f} km\n")

        # Resources
        lines.append("**Resources Allocated:**\n")
        lines.append("| Resource  | Quantity |")
        lines.append("|-----------|----------|")
        for res_name, qty in r["resources"].items():
            label = res_name.replace("_", " ").title()
            lines.append(f"| {label} | {qty} |")
        lines.append("")

        # Village details
        lines.append("**Assigned Villages:**\n")
        lines.append("| Village | Population | Cases | Severity | Road | Risk Score |")
        lines.append("|---------|-----------|-------|----------|------|------------|")
        for idx in r["village_indices"]:
            v = village_df.loc[idx]
            lines.append(
                f"| {v['village_name']} ({v['village_id']}) "
                f"| {v['population']} "
                f"| {v['active_cases']} "
                f"| {v['disease_severity'].title()} "
                f"| {v['road_condition'].title()} "
                f"| {v['risk_score']:.3f} |"
            )
        lines.append("\n---\n")

    return "\n".join(lines)
