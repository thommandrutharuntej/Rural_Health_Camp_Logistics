"""
Configuration for Rural Health-Camp Logistics Optimization Agent.
All tunable parameters are centralized here.
"""

# ── Risk Score Weights ──────────────────────────────────────────────
# Formula: risk = w1*severity + w2*norm_cases + w3*norm_population + w4*road_risk
RISK_WEIGHTS = {
    "w1_severity": 0.35,
    "w2_cases": 0.30,
    "w3_population": 0.20,
    "w4_road": 0.15,
}

# ── Severity Mapping ────────────────────────────────────────────────
SEVERITY_MAP = {
    "mild": 0.3,
    "moderate": 0.6,
    "severe": 1.0,
}

# ── Road Condition Mapping ──────────────────────────────────────────
ROAD_CONDITION_MAP = {
    "good": 0.2,
    "average": 0.5,
    "poor": 1.0,
}

# ── Road Penalty Multipliers (for route cost) ──────────────────────
ROAD_PENALTY = {
    "good": 1.0,
    "average": 1.5,
    "poor": 2.5,
}

# ── Risk Category Thresholds ────────────────────────────────────────
RISK_HIGH_THRESHOLD = 0.7
RISK_MEDIUM_THRESHOLD = 0.4

# ── Resource Scaling ────────────────────────────────────────────────
RESOURCE_TYPES = ["doctors", "nurses", "medicines", "test_kits", "vaccines"]

# Base allocation per clinic (minimum floor)
RESOURCE_BASE = {
    "doctors": 1,
    "nurses": 1,
    "medicines": 20,
    "test_kits": 10,
    "vaccines": 10,
}

# Scaling factor — additional units per unit of cumulative risk score
RESOURCE_SCALING = {
    "doctors": 1.5,
    "nurses": 2.0,
    "medicines": 40.0,
    "test_kits": 15.0,
    "vaccines": 20.0,
}

# ── Default Hub Location (Hyderabad area) ───────────────────────────
DEFAULT_HUB = {"lat": 17.385, "lon": 78.4867}

# ── Mock Data Bounding Box (Telangana rural region) ─────────────────
MOCK_LAT_RANGE = (16.5, 17.5)
MOCK_LON_RANGE = (78.0, 79.0)
MOCK_NUM_VILLAGES = 20

# ── Live Tracking / Simulation ──────────────────────────────────────
DEFAULT_CLINIC_SPEED = 40          # km/h
TRACKING_UPDATE_INTERVAL = 2       # seconds between position updates

# Speed multiplier per road condition (fraction of base speed)
ROAD_SPEED_MULTIPLIER = {
    "good": 1.0,
    "average": 0.7,
    "poor": 0.4,
}

# ── ETA Delay Thresholds ────────────────────────────────────────────
DELAY_MINOR_FACTOR = 1.15   # > 15% over baseline → 🟠 Minor
DELAY_CRITICAL_FACTOR = 1.4  # > 40% over baseline → 🔴 Critical

# ── Resource Consumption ────────────────────────────────────────────
# Average resources consumed per patient treated
RESOURCE_PER_PATIENT = {
    "doctors": 0.01,     # fraction of a doctor's time
    "nurses": 0.02,
    "medicines": 2.0,    # units per patient
    "test_kits": 1.0,
    "vaccines": 1.0,
}
RESOURCE_LOW_THRESHOLD = 0.20    # 20% remaining → warning
RESOURCE_CRITICAL_THRESHOLD = 0.10  # 10% remaining → critical

