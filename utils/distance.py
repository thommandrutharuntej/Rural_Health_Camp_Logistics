"""
Distance utilities — Haversine formula and distance matrix builder.
Used as a mock replacement for Google Maps Distance Matrix API.
"""

import math
import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth (km).
    """
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return EARTH_RADIUS_KM * c


def build_distance_matrix(locations: list[tuple[float, float]]) -> np.ndarray:
    """
    Build a symmetric pairwise distance matrix for a list of (lat, lon) tuples.
    Index 0 is typically the hub; remaining indices are villages.

    Parameters
    ----------
    locations : list of (lat, lon) tuples

    Returns
    -------
    np.ndarray of shape (n, n) with distances in km.
    """
    n = len(locations)
    matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = haversine(locations[i][0], locations[i][1],
                          locations[j][0], locations[j][1])
            matrix[i][j] = d
            matrix[j][i] = d
    return matrix


def get_distance(matrix: np.ndarray, i: int, j: int) -> float:
    """Lookup helper for the distance matrix."""
    return matrix[i][j]
