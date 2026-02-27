"""
Risk Engine — calculates per-village risk scores and categorizes risk levels.
"""

import pandas as pd
from config import RISK_WEIGHTS, RISK_HIGH_THRESHOLD, RISK_MEDIUM_THRESHOLD


def calculate_risk_scores(df: pd.DataFrame, weights: dict = None) -> pd.DataFrame:
    """
    Compute a composite risk score for each village.

    Formula:
        risk = w1 × severity_score
             + w2 × norm_cases
             + w3 × norm_population
             + w4 × road_risk_score

    Parameters
    ----------
    df : pd.DataFrame
        Preprocessed village data (must contain severity_score, norm_cases,
        norm_population, road_risk_score).
    weights : dict, optional
        Override default weights from config. Keys: w1_severity, w2_cases,
        w3_population, w4_road.

    Returns
    -------
    pd.DataFrame with added 'risk_score' and 'risk_category' columns.
    """
    df = df.copy()
    w = weights or RISK_WEIGHTS

    df["risk_score"] = (
        w["w1_severity"]   * df["severity_score"]
        + w["w2_cases"]    * df["norm_cases"]
        + w["w3_population"] * df["norm_population"]
        + w["w4_road"]     * df["road_risk_score"]
    )

    # Clamp to [0, 1]
    df["risk_score"] = df["risk_score"].clip(0, 1)

    # Categorize
    df["risk_category"] = df["risk_score"].apply(categorize_risk)

    return df


def categorize_risk(score: float) -> str:
    """Map a numeric risk score to High / Medium / Low."""
    if score >= RISK_HIGH_THRESHOLD:
        return "High"
    elif score >= RISK_MEDIUM_THRESHOLD:
        return "Medium"
    else:
        return "Low"
