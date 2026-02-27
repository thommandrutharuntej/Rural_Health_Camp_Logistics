"""
Data Loader — loads and preprocesses village CSV data.
"""

import pandas as pd
import numpy as np
from config import SEVERITY_MAP, ROAD_CONDITION_MAP


def load_village_data(source) -> pd.DataFrame:
    """
    Load village data from a file path (str) or an uploaded file object.

    Expected CSV columns:
        village_id, village_name, latitude, longitude,
        population, active_cases, disease_severity, road_condition
    """
    df = pd.read_csv(source)

    # Standardize column names (strip whitespace, lowercase)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    required = [
        "village_id", "village_name", "latitude", "longitude",
        "population", "active_cases", "disease_severity", "road_condition",
    ]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in CSV: {missing}")

    return df


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map categorical fields to numeric values and normalize columns to [0, 1].

    Adds columns:
        severity_score, road_risk_score,
        norm_cases, norm_population
    """
    df = df.copy()

    # Map severity and road condition to numeric scores
    df["disease_severity"] = df["disease_severity"].str.strip().str.lower()
    df["road_condition"] = df["road_condition"].str.strip().str.lower()

    df["severity_score"] = df["disease_severity"].map(SEVERITY_MAP).fillna(0.5)
    df["road_risk_score"] = df["road_condition"].map(ROAD_CONDITION_MAP).fillna(0.5)

    # Min-max normalize continuous columns to [0, 1]
    for col, target in [("active_cases", "norm_cases"), ("population", "norm_population")]:
        col_min = df[col].min()
        col_max = df[col].max()
        if col_max > col_min:
            df[target] = (df[col] - col_min) / (col_max - col_min)
        else:
            df[target] = 0.5  # All values identical

    return df
