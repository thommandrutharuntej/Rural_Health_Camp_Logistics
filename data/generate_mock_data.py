"""
Mock Data Generator — creates sample village + outbreak data for demonstration.
Generates a CSV with realistic rural Telangana region villages.
"""

import os
import random
import csv
import sys

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import MOCK_LAT_RANGE, MOCK_LON_RANGE, MOCK_NUM_VILLAGES

# ── Village name pool ───────────────────────────────────────────────
VILLAGE_NAMES = [
    "Rampur", "Sitapur", "Govindpalli", "Laxminagar", "Chandrapur",
    "Kishanpet", "Devarkonda", "Mahabubnagar", "Yellareddy", "Narsapur",
    "Sultanabad", "Janampet", "Kothagudem", "Bhimavaram", "Palwancha",
    "Siddipet", "Kamareddy", "Nizamabad", "Wanaparthy", "Gadwal",
    "Achampet", "Kalwakurthy", "Kollapur", "Makthal", "Narayanpet",
]


def generate_mock_data(num_villages: int = MOCK_NUM_VILLAGES, output_path: str = None) -> str:
    """
    Generate a CSV file with mock village data.

    Returns the output file path.
    """
    if output_path is None:
        output_path = os.path.join(os.path.dirname(__file__), "sample_villages.csv")

    random.seed(42)  # Reproducible results
    names = random.sample(VILLAGE_NAMES, min(num_villages, len(VILLAGE_NAMES)))

    rows = []
    for i, name in enumerate(names):
        severity = random.choice(["mild", "moderate", "severe"])
        road = random.choice(["good", "average", "poor"])
        population = random.randint(500, 5000)

        # Higher population → more likely to have more cases
        max_cases = min(int(population * 0.15), 200)
        active_cases = random.randint(0, max(1, max_cases))

        lat = round(random.uniform(*MOCK_LAT_RANGE), 4)
        lon = round(random.uniform(*MOCK_LON_RANGE), 4)

        rows.append({
            "village_id": f"V{i+1:03d}",
            "village_name": name,
            "latitude": lat,
            "longitude": lon,
            "population": population,
            "active_cases": active_cases,
            "disease_severity": severity,
            "road_condition": road,
        })

    # Write CSV
    fieldnames = list(rows[0].keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"✅ Generated {num_villages} villages → {output_path}")
    return output_path


if __name__ == "__main__":
    generate_mock_data()
