"""
🏥 Rural Health-Camp Logistics Optimization Agent
──────────────────────────────────────────────────
Streamlit dashboard for mobile clinic route optimization
and resource allocation in rural healthcare delivery.
"""

import os
import sys
import streamlit as st
import pandas as pd
import numpy as np
import folium
from streamlit_folium import st_folium

# ── Ensure project root is on sys.path ──────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    RISK_WEIGHTS, RESOURCE_TYPES, DEFAULT_HUB,
    RISK_HIGH_THRESHOLD, RISK_MEDIUM_THRESHOLD,
)
from backend.data_loader import load_village_data, preprocess
from backend.risk_engine import calculate_risk_scores
from backend.clinic_assignment import assign_villages
from backend.route_optimizer import optimize_route, build_clinic_distance_matrix
from backend.resource_allocator import allocate_resources
from backend.report_generator import generate_report
from backend.firebase_auth import sign_in, sign_up, reset_password, friendly_error
from backend.tracking_simulator import (
    build_clinic_states, advance_clinic, get_clinic_status, haversine_km,
)
from backend.eta_engine import compute_route_etas, get_delay_status, format_eta
from backend.dynamic_rerouter import simulate_outbreak_spike, simulate_road_change
from backend.resource_tracker import (
    estimate_village_consumption, update_consumed,
    get_remaining, get_resource_pct, check_alerts, compute_utilization,
)
from config import DEFAULT_CLINIC_SPEED

# ── Page Config ─────────────────────────────────────────────────────
st.set_page_config(
    page_title="Rural Health-Camp Logistics Agent",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Theme state ──────────────────────────────────────────────────────
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

is_dark = st.session_state.dark_mode

# ── Base CSS (shared) ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body {
    font-family: 'Inter', sans-serif;
}
.main .block-container {
    padding-top: 1.5rem;
    max-width: 1200px;
}

/* ── Theme toggle button ──────────────────────────── */
.theme-toggle-container {
    position: fixed;
    top: 14px;
    right: 80px;
    z-index: 999999;
}
.theme-toggle-btn {
    background: linear-gradient(135deg, #1e3a5f, #2ecc71);
    color: white;
    border: none;
    border-radius: 50px;
    padding: 8px 18px;
    font-size: 0.85rem;
    font-weight: 600;
    font-family: 'Inter', sans-serif;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.2);
    transition: all 0.3s ease;
}
.theme-toggle-btn:hover {
    transform: translateY(-1px);
    box-shadow: 0 5px 18px rgba(0,0,0,0.3);
}

/* ── Sidebar (always dark) ────────────────────────── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
}
section[data-testid="stSidebar"] > div { color: #ecf0f1; }
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4,
section[data-testid="stSidebar"] .stMarkdown { color: #ecf0f1 !important; }
section[data-testid="stSidebar"] .stSlider > div > div > div { color: #2ecc71 !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.2); }

/* ── Buttons (shared) ─────────────────────────────── */
.stButton > button {
    background: linear-gradient(135deg, #1e3a5f 0%, #2ecc71 100%);
    color: white !important;
    border: none;
    border-radius: 8px;
    padding: 0.6rem 2rem;
    font-weight: 600;
    letter-spacing: 0.3px;
    transition: all 0.3s ease;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(46, 204, 113, 0.35);
}
.stDownloadButton > button {
    background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
    color: white !important;
    border: none;
    border-radius: 8px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# ── Theme-specific CSS ───────────────────────────────────────────────
if is_dark:
    st.markdown("""
    <style>
    .main { background-color: #0e1117 !important; }
    .main .block-container { background-color: #0e1117; }
    .stApp { background-color: #0e1117; }

    .main h1 {
        background: linear-gradient(135deg, #5dade2 0%, #2ecc71 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700 !important; font-size: 2.2rem !important; letter-spacing: -0.5px;
    }
    .main h2 {
        color: #5dade2 !important;
        font-weight: 600 !important;
        border-bottom: 2px solid #2ecc71;
        padding-bottom: 6px;
    }
    .main h3 { color: #aeb6bf !important; font-weight: 500 !important; }
    .main p, .main span, .main label, .main div, .main li {
        color: #dfe6e9 !important;
    }

    /* Metric cards — dark */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 12px; padding: 12px 16px;
        border-left: 4px solid #2ecc71;
        box-shadow: 0 2px 12px rgba(0,0,0,0.3);
    }
    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] div { color: #ecf0f1 !important; }

    /* Expander — dark */
    div[data-testid="stExpander"] {
        border: 1px solid #2c3e50;
        border-radius: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.2);
        background-color: #1a1a2e;
        margin-bottom: 16px;
    }
    div[data-testid="stExpander"] summary span { color: #dfe6e9 !important; }

    /* Info/warning boxes */
    div[data-testid="stAlert"] { background-color: #1a1a2e; border-color: #2c3e50; }

    .risk-high { color: #ff6b6b !important; font-weight: 700; }
    .risk-medium { color: #feca57 !important; font-weight: 700; }
    .risk-low { color: #2ecc71 !important; font-weight: 700; }
    </style>
    """, unsafe_allow_html=True)
else:
    st.markdown("""
    <style>
    .main h1 {
        background: linear-gradient(135deg, #1e3a5f 0%, #2ecc71 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 700 !important; font-size: 2.2rem !important; letter-spacing: -0.5px;
    }
    .main h2 {
        color: #1e3a5f;
        font-weight: 600 !important;
        border-bottom: 2px solid #2ecc71;
        padding-bottom: 6px;
    }
    .main h3 { color: #2c3e50; font-weight: 500 !important; }

    /* Metric cards — light */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        border-radius: 12px; padding: 12px 16px;
        border-left: 4px solid #2ecc71;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }
    div[data-testid="stMetric"] label,
    div[data-testid="stMetric"] div { color: #2c3e50 !important; }

    /* Expander — light */
    div[data-testid="stExpander"] {
        border: 1px solid #dee2e6;
        border-radius: 12px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.04);
        margin-bottom: 16px;
    }

    .risk-high { color: #e74c3c; font-weight: 700; }
    .risk-medium { color: #f39c12; font-weight: 700; }
    .risk-low { color: #27ae60; font-weight: 700; }
    </style>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
#  AUTHENTICATION GATE
# ═══════════════════════════════════════════════════════════════════

def render_login_page():
    """Render the login/signup page with Firebase authentication."""

    st.markdown("""
    <style>
    .login-header {
        text-align: center;
        padding: 2rem 0 1rem;
    }
    .login-header h1 {
        background: linear-gradient(135deg, #1e3a5f 0%, #2ecc71 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem !important;
        font-weight: 700 !important;
        margin-bottom: 0.3rem;
    }
    .login-subtitle {
        color: #7f8c8d;
        font-size: 1.1rem;
        text-align: center;
        margin-bottom: 2rem;
    }
    div[data-testid="stTabs"] button {
        font-weight: 600;
        font-size: 1rem;
    }
    div[data-testid="stTabs"] button[aria-selected="true"] {
        border-bottom: 3px solid #2ecc71;
        color: #1e3a5f;
    }
    </style>
    """, unsafe_allow_html=True)

    col_left, col_center, col_right = st.columns([1.5, 2, 1.5])

    with col_center:
        st.markdown('<div class="login-header"><h1>🏥 Rural Health-Camp</h1></div>', unsafe_allow_html=True)
        st.markdown('<p class="login-subtitle">Logistics Optimization Agent — Sign in to continue</p>', unsafe_allow_html=True)

        tab_signin, tab_signup, tab_reset = st.tabs(["🔑 Sign In", "📝 Sign Up", "🔄 Reset Password"])

        with tab_signin:
            with st.form("signin_form", clear_on_submit=False):
                st.markdown("##### Welcome back")
                email = st.text_input("Email", placeholder="you@example.com", key="si_email")
                password = st.text_input("Password", type="password", placeholder="Enter your password", key="si_pass")
                submitted = st.form_submit_button("Sign In", use_container_width=True)

                if submitted:
                    if not email or not password:
                        st.error("Please enter both email and password.")
                    else:
                        with st.spinner("Signing in…"):
                            result = sign_in(email.strip(), password)
                        if "error" in result:
                            st.error(f"❌ {friendly_error(result['error'])}")
                        else:
                            st.session_state["authenticated"] = True
                            st.session_state["user_email"] = result.get("email", email)
                            st.session_state["user_token"] = result.get("idToken", "")
                            st.session_state["user_id"] = result.get("localId", "")
                            st.success(f"✅ Welcome, {result.get('email', '')}!")
                            st.rerun()

        with tab_signup:
            with st.form("signup_form", clear_on_submit=False):
                st.markdown("##### Create an account")
                new_email = st.text_input("Email", placeholder="you@example.com", key="su_email")
                new_password = st.text_input("Password", type="password", placeholder="Min 6 characters", key="su_pass")
                confirm_password = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="su_confirm")
                submitted = st.form_submit_button("Create Account", use_container_width=True)

                if submitted:
                    if not new_email or not new_password:
                        st.error("Please fill in all fields.")
                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")
                    elif len(new_password) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        with st.spinner("Creating your account…"):
                            result = sign_up(new_email.strip(), new_password)
                        if "error" in result:
                            st.error(f"❌ {friendly_error(result['error'])}")
                        else:
                            st.session_state["authenticated"] = True
                            st.session_state["user_email"] = result.get("email", new_email)
                            st.session_state["user_token"] = result.get("idToken", "")
                            st.session_state["user_id"] = result.get("localId", "")
                            st.success("✅ Account created! Redirecting…")
                            st.rerun()

        with tab_reset:
            with st.form("reset_form", clear_on_submit=False):
                st.markdown("##### Forgot your password?")
                reset_email = st.text_input("Email", placeholder="you@example.com", key="rst_email")
                submitted = st.form_submit_button("Send Reset Link", use_container_width=True)

                if submitted:
                    if not reset_email:
                        st.error("Please enter your email address.")
                    else:
                        with st.spinner("Sending reset link…"):
                            result = reset_password(reset_email.strip())
                        if "error" in result:
                            st.error(f"❌ {friendly_error(result['error'])}")
                        else:
                            st.success("✅ Password reset email sent! Check your inbox.")

        st.markdown("---")
        st.markdown(
            '<p style="text-align:center; color:#95a5a6; font-size:0.85rem;">'
            'Powered by Firebase Authentication</p>',
            unsafe_allow_html=True,
        )


# ── Check authentication ────────────────────────────────────────────
if not st.session_state.get("authenticated", False):
    render_login_page()
    st.stop()


# ═══════════════════════════════════════════════════════════════════
#  SIDEBAR — INPUTS
# ═══════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 🏥 Logistics Agent")

    # ── User Info & Logout ──────────────────────────────────────
    user_email = st.session_state.get("user_email", "User")
    st.markdown(f"👤 **{user_email}**")
    if st.button("🚪 Sign Out", use_container_width=True, key="logout_btn"):
        for key in ["authenticated", "user_email", "user_token", "user_id", "results", "village_df"]:
            st.session_state.pop(key, None)
        st.rerun()

    st.markdown("---")

    # ── Data Source ──────────────────────────────────────────────
    st.markdown("### 📂 Village Data")
    data_source = st.radio(
        "Data source",
        ["📄 Use Sample Data", "📤 Upload CSV"],
        index=0,
        label_visibility="collapsed",
    )

    uploaded_file = None
    if data_source == "📤 Upload CSV":
        uploaded_file = st.file_uploader(
            "Upload village CSV",
            type=["csv"],
            help="CSV with columns: village_id, village_name, latitude, longitude, population, active_cases, disease_severity, road_condition",
        )

    st.markdown("---")

    # ── Clinic Configuration ────────────────────────────────────
    st.markdown("### 🚑 Mobile Clinics")
    num_clinics = st.slider("Number of clinics", 1, 10, 3)

    st.markdown("**Hub Locations** (lat, lon)")
    hub_locations = []
    for i in range(num_clinics):
        col1, col2 = st.columns(2)
        with col1:
            lat = st.number_input(
                f"Lat #{i+1}", value=DEFAULT_HUB["lat"] + i * 0.05,
                format="%.4f", key=f"hub_lat_{i}",
            )
        with col2:
            lon = st.number_input(
                f"Lon #{i+1}", value=DEFAULT_HUB["lon"] + i * 0.05,
                format="%.4f", key=f"hub_lon_{i}",
            )
        hub_locations.append({"lat": lat, "lon": lon})

    st.markdown("---")

    # ── Resource Availability ───────────────────────────────────
    st.markdown("### 💊 Resources Available")
    total_resources = {}
    resource_defaults = {
        "doctors": 10,
        "nurses": 15,
        "medicines": 500,
        "test_kits": 200,
        "vaccines": 300,
    }
    for res in RESOURCE_TYPES:
        label = res.replace("_", " ").title()
        total_resources[res] = st.number_input(
            label, min_value=0,
            value=resource_defaults.get(res, 50),
            step=1, key=f"res_{res}",
        )

    st.markdown("---")

    # ── Risk Weights ────────────────────────────────────────────
    st.markdown("### ⚖️ Risk Weights")
    weights = {}
    weight_labels = {
        "w1_severity": "Disease Severity",
        "w2_cases": "Active Cases",
        "w3_population": "Population",
        "w4_road": "Road Condition",
    }
    for key, label in weight_labels.items():
        weights[key] = st.slider(
            label, 0.0, 1.0, RISK_WEIGHTS[key], 0.05, key=f"wt_{key}",
        )

    st.markdown("---")

    # ── Optimize Button ─────────────────────────────────────────
    optimize_btn = st.button("🚀 Optimize Routes", use_container_width=True)


# ═══════════════════════════════════════════════════════════════════
#  MAIN AREA — HEADER + THEME TOGGLE
# ═══════════════════════════════════════════════════════════════════

# Top bar with title and theme toggle
st.markdown("""
<div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem;">
    <div style="flex: 1;">
        <h1 style="margin-bottom: 0;">🏥 Rural Health-Camp Logistics Agent</h1>
    </div>
    <div class="theme-toggle-container">
        <form action="#" method="post">
            <button class="theme-toggle-btn" type="submit" onclick="window.location.reload();" style="min-width: 90px;">
                <span>{}</span>
            </button>
        </form>
    </div>
</div>
<div style="margin-bottom: 1rem;">
    <em>AI-powered mobile clinic routing & resource allocation for rural healthcare delivery</em>
</div>
""".format("☀️ Light" if is_dark else "🌙 Dark"), unsafe_allow_html=True)

if st.button("🌓", key="theme_toggle_hidden"):
    st.session_state.dark_mode = not st.session_state.dark_mode
    st.rerun()

# ═══════════════════════════════════════════════════════════════════
#  LOAD & PROCESS DATA
# ═══════════════════════════════════════════════════════════════════

SAMPLE_PATH = os.path.join(PROJECT_ROOT, "data", "sample_villages.csv")


@st.cache_data
def get_village_data(source, _weights):
    """Load, preprocess, and score village data (cached)."""
    df = load_village_data(source)
    df = preprocess(df)
    df = calculate_risk_scores(df, _weights)
    return df


# Attempt to load data
village_df = None
try:
    if data_source == "📤 Upload CSV" and uploaded_file is not None:
        village_df = get_village_data(uploaded_file, weights)
    elif data_source == "📄 Use Sample Data":
        if not os.path.exists(SAMPLE_PATH):
            # Auto-generate sample data
            from data.generate_mock_data import generate_mock_data
            generate_mock_data()
        village_df = get_village_data(SAMPLE_PATH, weights)
except Exception as e:
    st.error(f"❌ Error loading data: {e}")

if village_df is None:
    st.info("👈 **Upload a CSV file** or **select 'Use Sample Data'** to get started.")
    st.stop()

# ═══════════════════════════════════════════════════════════════════
#  OVERVIEW METRICS
# ═══════════════════════════════════════════════════════════════════

st.markdown("## 📊 Overview")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric("🏘️ Villages", len(village_df))
with col2:
    st.metric("🚑 Clinics", num_clinics)
with col3:
    high_ct = (village_df["risk_category"] == "High").sum()
    st.metric("🔴 High Risk", high_ct)
with col4:
    med_ct = (village_df["risk_category"] == "Medium").sum()
    st.metric("🟡 Medium Risk", med_ct)
with col5:
    low_ct = (village_df["risk_category"] == "Low").sum()
    st.metric("🟢 Low Risk", low_ct)

# ═══════════════════════════════════════════════════════════════════
#  VILLAGE DATA TABLE
# ═══════════════════════════════════════════════════════════════════

with st.expander("📋 Village Data & Risk Scores", expanded=False):
    display_cols = [
        "village_id", "village_name", "latitude", "longitude",
        "population", "active_cases", "disease_severity",
        "road_condition", "risk_score", "risk_category",
    ]
    styled_df = village_df[display_cols].sort_values("risk_score", ascending=False).reset_index(drop=True)
    st.dataframe(
        styled_df,
        use_container_width=True,
        height=400,
        column_config={
            "risk_score": st.column_config.NumberColumn("Risk Score", format="%.3f"),
            "latitude": st.column_config.NumberColumn("Latitude", format="%.4f"),
            "longitude": st.column_config.NumberColumn("Longitude", format="%.4f"),
        },
    )


# ═══════════════════════════════════════════════════════════════════
#  OPTIMIZATION ENGINE
# ═══════════════════════════════════════════════════════════════════

def run_optimization(village_df, num_clinics, hub_locations, total_resources):
    """Run the full optimization pipeline and return results."""

    # 1. Assign villages to clinics
    assignments = assign_villages(village_df, num_clinics, hub_locations)

    # 2. Optimize routes per clinic
    results = []
    for clinic_id, info in assignments.items():
        hub = info["hub"]
        v_indices = info["village_indices"]

        # Build local distance matrix
        matrix, idx_map = build_clinic_distance_matrix(hub, village_df, v_indices)

        # Optimize route
        route, total_dist = optimize_route(village_df, v_indices, hub, matrix, idx_map)

        results.append({
            "clinic_id": clinic_id,
            "hub": hub,
            "route": route,
            "total_distance": total_dist,
            "village_indices": v_indices,
        })

    # 3. Allocate resources
    alloc = allocate_resources(assignments, total_resources, village_df)
    for r in results:
        r["resources"] = alloc[r["clinic_id"]]

    return results


# ═══════════════════════════════════════════════════════════════════
#  RUN WHEN BUTTON PRESSED
# ═══════════════════════════════════════════════════════════════════

if optimize_btn:
    with st.spinner("🔄 Optimizing routes and allocating resources…"):
        results = run_optimization(village_df, num_clinics, hub_locations, total_resources)
    st.session_state["results"] = results
    st.session_state["village_df"] = village_df

# Check if results exist in session
if "results" not in st.session_state:
    st.markdown("---")
    st.info("👈 Configure inputs in the sidebar and click **🚀 Optimize Routes** to run the optimization.")
    st.stop()

results = st.session_state["results"]
village_df = st.session_state["village_df"]

# ═══════════════════════════════════════════════════════════════════
#  MAP VISUALIZATION
# ═══════════════════════════════════════════════════════════════════

st.markdown("## 🗺️ Optimized Route Map")

CLINIC_COLORS = [
    "#e74c3c", "#3498db", "#2ecc71", "#9b59b6", "#f39c12",
    "#1abc9c", "#e67e22", "#2c3e50", "#d35400", "#8e44ad",
]

RISK_COLORS = {"High": "#e74c3c", "Medium": "#f1c40f", "Low": "#27ae60"}

# Compute map center
all_lats = list(village_df["latitude"]) + [h["lat"] for h in hub_locations]
all_lons = list(village_df["longitude"]) + [h["lon"] for h in hub_locations]
center_lat = sum(all_lats) / len(all_lats)
center_lon = sum(all_lons) / len(all_lons)

m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=9,
    tiles="CartoDB positron",
)

# Add village markers
for idx, row in village_df.iterrows():
    risk_color = RISK_COLORS.get(row["risk_category"], "#95a5a6")
    popup_html = f"""
    <div style="font-family:Inter,sans-serif; min-width:180px;">
        <b style="font-size:14px;">{row['village_name']}</b> <small>({row['village_id']})</small><br>
        <hr style="margin:4px 0;">
        👥 Pop: {row['population']}<br>
        🦠 Cases: {row['active_cases']}<br>
        ⚠️ Severity: {row['disease_severity'].title()}<br>
        🛣️ Road: {row['road_condition'].title()}<br>
        📊 Risk: <b style="color:{risk_color}">{row['risk_score']:.3f} ({row['risk_category']})</b>
    </div>
    """
    folium.CircleMarker(
        location=[row["latitude"], row["longitude"]],
        radius=8 + row["risk_score"] * 10,
        color=risk_color,
        fill=True,
        fill_color=risk_color,
        fill_opacity=0.7,
        weight=2,
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=f"{row['village_name']} — Risk: {row['risk_score']:.2f}",
    ).add_to(m)

# Add hub markers and route polylines per clinic
for r in results:
    cid = r["clinic_id"]
    hub = r["hub"]
    color = CLINIC_COLORS[(cid - 1) % len(CLINIC_COLORS)]

    # Hub marker
    folium.Marker(
        location=[hub["lat"], hub["lon"]],
        icon=folium.Icon(color="darkblue", icon="plus-sign", prefix="glyphicon"),
        popup=f"<b>🏥 Clinic {cid} Hub</b><br>({hub['lat']:.4f}, {hub['lon']:.4f})",
        tooltip=f"Clinic {cid} Hub",
    ).add_to(m)

    # Route polyline
    if r["route"]:
        route_coords = [(hub["lat"], hub["lon"])]
        for v_idx in r["route"]:
            v = village_df.loc[v_idx]
            route_coords.append((v["latitude"], v["longitude"]))
        route_coords.append((hub["lat"], hub["lon"]))  # Return to hub

        folium.PolyLine(
            locations=route_coords,
            color=color,
            weight=3,
            opacity=0.8,
            dash_array="10 5",
            tooltip=f"Clinic {cid} Route — {r['total_distance']:.1f} km",
        ).add_to(m)

# Add legend
legend_html = """
<div style="position:fixed; bottom:30px; left:30px; z-index:1000;
     background:white; padding:12px 16px; border-radius:10px;
     box-shadow:0 2px 12px rgba(0,0,0,0.15); font-family:Inter,sans-serif; font-size:13px;">
    <b style="font-size:14px;">Risk Level</b><br>
    <span style="color:#e74c3c;">⬤</span> High (≥0.7)<br>
    <span style="color:#f1c40f;">⬤</span> Medium (0.4–0.7)<br>
    <span style="color:#27ae60;">⬤</span> Low (<0.4)<br>
    <span style="color:#2c3e50;">📍</span> Clinic Hub
</div>
"""
m.get_root().html.add_child(folium.Element(legend_html))

st_folium(m, use_container_width=True, height=550)


# ═══════════════════════════════════════════════════════════════════
#  CLINIC-WISE RESULTS
# ═══════════════════════════════════════════════════════════════════

st.markdown("## 🚑 Clinic-Wise Results")

for r in results:
    cid = r["clinic_id"]
    color = CLINIC_COLORS[(cid - 1) % len(CLINIC_COLORS)]

    with st.expander(f"🚑 Mobile Clinic {cid}  •  {len(r['village_indices'])} villages  •  {r['total_distance']:.1f} km", expanded=True):

        # ── Route summary ───────────────────────────────────────
        route_names = []
        for idx in r["route"]:
            name = village_df.loc[idx, "village_name"]
            vid = village_df.loc[idx, "village_id"]
            route_names.append(f"**{name}** ({vid})")

        route_str = "🏥 Hub → " + " → ".join(route_names) + " → 🏥 Hub" if route_names else "No villages assigned"

        st.markdown(f"**🗺️ Optimized Route:**")
        st.markdown(route_str)
        st.markdown(f"**📏 Total Distance:** `{r['total_distance']:.1f} km`")

        # ── Resources ───────────────────────────────────────────
        st.markdown("**💊 Allocated Resources:**")
        res_cols = st.columns(len(r["resources"]))
        icons = {"doctors": "👨‍⚕️", "nurses": "👩‍⚕️", "medicines": "💊", "test_kits": "🧪", "vaccines": "💉"}
        for i, (res_name, qty) in enumerate(r["resources"].items()):
            with res_cols[i]:
                label = res_name.replace("_", " ").title()
                icon = icons.get(res_name, "📦")
                st.metric(f"{icon} {label}", qty)

        # ── Village table ───────────────────────────────────────
        st.markdown("**🏘️ Assigned Villages:**")
        if r["village_indices"]:
            v_data = village_df.loc[r["village_indices"], [
                "village_id", "village_name", "population",
                "active_cases", "disease_severity", "road_condition",
                "risk_score", "risk_category",
            ]].sort_values("risk_score", ascending=False)
            st.dataframe(
                v_data.reset_index(drop=True),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "risk_score": st.column_config.NumberColumn("Risk Score", format="%.3f"),
                },
            )


# ═══════════════════════════════════════════════════════════════════
#  DOWNLOADABLE REPORT
# ═══════════════════════════════════════════════════════════════════

st.markdown("## 📄 Logistics Report")

report_md = generate_report(results, village_df)

with st.expander("📄 View Full Report", expanded=False):
    st.markdown(report_md)

st.download_button(
    label="📥 Download Report (.md)",
    data=report_md,
    file_name="logistics_report.md",
    mime="text/markdown",
    use_container_width=True,
)


# ═══════════════════════════════════════════════════════════════════
#  LIVE CLINIC TRACKING SIMULATION
# # ═══════════════════════════════════════════════════════════════════

# st.markdown("---")
# st.markdown("## 🚑 Live Clinic Tracking")
# st.markdown("> *Simulated GPS movement of mobile clinics along optimized routes*")

# # Build tracking data from results
# tracking_data = []
# for r in results:
#     hub = r["hub"]
#     route_villages = []
#     for v_idx in r["route"]:
#         row = village_df.loc[v_idx]
#         route_villages.append({
#             "village_id": str(row["village_id"]),
#             "village_name": str(row["village_name"]),
#             "lat": float(row["latitude"]),
#             "lon": float(row["longitude"]),
#             "road_condition": str(row.get("road_condition", "average")),
#             "risk_score": float(row.get("risk_score", 0.5)),
#             "population": int(row.get("population", 0)),
#             "active_cases": int(row.get("active_cases", 0)),
#         })

#     # Compute ETA for this clinic's route
#     from backend.tracking_simulator import RoutePoint
#     eta_route = [RoutePoint("HUB", f"Hub #{r['clinic_id']}", hub["lat"], hub["lon"], "good", 0)]
#     for v in route_villages:
#         eta_route.append(RoutePoint(v["village_id"], v["village_name"], v["lat"], v["lon"], v["road_condition"], v["risk_score"]))
#     eta_route.append(RoutePoint("HUB_RET", f"Hub #{r['clinic_id']} (Return)", hub["lat"], hub["lon"], "good", 0))

#     etas = compute_route_etas(eta_route, DEFAULT_CLINIC_SPEED)

#     # Compute resource consumption per village
#     resource_usage = []
#     cumulative_consumed = {k: 0.0 for k in r["resources"]}
#     for v in route_villages:
#         consumption = estimate_village_consumption(v["population"], v["active_cases"], v["risk_score"])
#         cumulative_consumed = update_consumed(cumulative_consumed, consumption)
#         remaining = get_remaining(r["resources"], cumulative_consumed)
#         resource_usage.append({
#             "village": v["village_name"],
#             "consumed": dict(consumption),
#             "remaining": dict(remaining),
#         })

#     tracking_data.append({
#         "clinic_id": r["clinic_id"],
#         "hub": hub,
#         "route_villages": route_villages,
#         "total_distance": r["total_distance"],
#         "resources": r["resources"],
#         "etas": etas,
#         "resource_usage": resource_usage,
#     })

# # ── Per-Clinic Tracking Cards ────────────────────────────────────
# for td in tracking_data:
#     cid = td["clinic_id"]
#     color = CLINIC_COLORS[(cid - 1) % len(CLINIC_COLORS)]
#     villages = td["route_villages"]
#     etas = td["etas"]
#     total_eta = etas[-1]["cumulative_eta_min"] if etas else 0
#     total_base = etas[-1]["baseline_eta_min"] if etas else 0
#     delay_emoji, delay_label = get_delay_status(total_eta, total_base)

#     with st.expander(f"🚑 Clinic {cid} Tracking  •  {delay_emoji} {delay_label}  •  ETA: {format_eta(total_eta)}", expanded=(cid == 1)):

#         # Status cards
#         tc1, tc2, tc3, tc4 = st.columns(4)
#         with tc1:
#             st.metric("📍 Stops", len(villages))
#         with tc2:
#             st.metric("📏 Distance", f"{td['total_distance']:.1f} km")
#         with tc3:
#             st.metric("⏱️ Est. Time", format_eta(total_eta))
#         with tc4:
#             st.metric(f"{delay_emoji} Status", delay_label)

#         # ETA per stop
#         if etas:
#             st.markdown("**📅 ETA Breakdown:**")
#             eta_rows = []
#             for e in etas:
#                 seg_delay_emoji, seg_delay_label = get_delay_status(e["cumulative_eta_min"], e["baseline_eta_min"])
#                 eta_rows.append({
#                     "Stop": e["village_name"],
#                     "Segment (km)": e["segment_distance_km"],
#                     "Segment ETA": format_eta(e["segment_eta_min"]),
#                     "Cumulative ETA": format_eta(e["cumulative_eta_min"]),
#                     "Status": f"{seg_delay_emoji} {seg_delay_label}",
#                 })
#             import pandas as pd_display
#             st.dataframe(
#                 pd_display.DataFrame(eta_rows),
#                 use_container_width=True,
#                 hide_index=True,
#             )

#         # Resource consumption per village
#         if td["resource_usage"]:
#             st.markdown("**💊 Resource Consumption per Village:**")
#             res_rows = []
#             for ru in td["resource_usage"]:
#                 row_data = {"Village": ru["village"]}
#                 for rk in td["resources"]:
#                     label = rk.replace("_", " ").title()
#                     used = ru["consumed"].get(rk, 0)
#                     rem = ru["remaining"].get(rk, 0)
#                     row_data[f"{label} Used"] = round(used, 1)
#                     row_data[f"{label} Left"] = round(rem, 1)
#                 res_rows.append(row_data)
#             st.dataframe(
#                 pd_display.DataFrame(res_rows),
#                 use_container_width=True,
#                 hide_index=True,
#             )

#             # Resource alerts
#             final_consumed = {}
#             for ru in td["resource_usage"]:
#                 for k, v in ru["consumed"].items():
#                     final_consumed[k] = final_consumed.get(k, 0) + v
#             alerts = check_alerts(td["resources"], final_consumed)
#             if alerts:
#                 for alert in alerts:
#                     if "CRITICAL" in alert["level"]:
#                         st.error(f"{alert['level']}: {alert['message']}")
#                     else:
#                         st.warning(f"{alert['level']}: {alert['message']}")


# ═══════════════════════════════════════════════════════════════════
#  DYNAMIC EVENTS SIMULATION
# ═══════════════════════════════════════════════════════════════════

# st.markdown("---")
# st.markdown("## ⚡ Dynamic Events & Re-routing")
# st.markdown("> *Simulate real-world disruptions: outbreak spikes, road degradation*")

# evt_col1, evt_col2 = st.columns(2)

# with evt_col1:
#     if st.button("🦠 Simulate Outbreak Spike", use_container_width=True, key="sim_outbreak"):
#         updated_df, affected = simulate_outbreak_spike(village_df, num_villages=2)
#         st.session_state["village_df"] = updated_df
#         st.session_state["event_log"] = st.session_state.get("event_log", []) + [
#             f"🦠 **Outbreak spike** detected in: {', '.join(affected)}"
#         ]
#         st.success(f"⚠️ Outbreak spike in: **{', '.join(affected)}** — Risk scores updated! Re-run optimization to see new routes.")
#         st.rerun()

# with evt_col2:
#     if st.button("🚧 Simulate Road Degradation", use_container_width=True, key="sim_road"):
#         updated_df, affected = simulate_road_change(village_df, num_villages=2)
#         st.session_state["village_df"] = updated_df
#         st.session_state["event_log"] = st.session_state.get("event_log", []) + [
#             f"🚧 **Road degradation** detected near: {', '.join(affected)}"
#         ]
#         st.success(f"⚠️ Road degradation near: **{', '.join(affected)}** — Re-run optimization for updated routes!")
#         st.rerun()

# Show event log
event_log = st.session_state.get("event_log", [])
if event_log:
    with st.expander(f"📋 Event Log ({len(event_log)} events)", expanded=False):
        for i, evt in enumerate(reversed(event_log), 1):
            st.markdown(f"{i}. {evt}")
    if st.button("🗑️ Clear Event Log", key="clear_events"):
        st.session_state["event_log"] = []
        st.rerun()


# ═══════════════════════════════════════════════════════════════════
#  BUILD TRACKING DATA FOR ANALYTICS
# ═══════════════════════════════════════════════════════════════════

tracking_data = []
for r in results:
    hub = r["hub"]
    route_villages = []
    for v_idx in r["route"]:
        row = village_df.loc[v_idx]
        route_villages.append({
            "village_id": str(row["village_id"]),
            "village_name": str(row["village_name"]),
            "lat": float(row["latitude"]),
            "lon": float(row["longitude"]),
            "road_condition": str(row.get("road_condition", "average")),
            "risk_score": float(row.get("risk_score", 0.5)),
            "population": int(row.get("population", 0)),
            "active_cases": int(row.get("active_cases", 0)),
        })

    from backend.tracking_simulator import RoutePoint
    eta_route = [RoutePoint("HUB", f"Hub #{r['clinic_id']}", hub["lat"], hub["lon"], "good", 0)]
    for v in route_villages:
        eta_route.append(RoutePoint(v["village_id"], v["village_name"], v["lat"], v["lon"], v["road_condition"], v["risk_score"]))
    eta_route.append(RoutePoint("HUB_RET", f"Hub #{r['clinic_id']} (Return)", hub["lat"], hub["lon"], "good", 0))

    etas = compute_route_etas(eta_route, DEFAULT_CLINIC_SPEED)

    resource_usage = []
    cumulative_consumed = {k: 0.0 for k in r["resources"]}
    for v in route_villages:
        consumption = estimate_village_consumption(v["population"], v["active_cases"], v["risk_score"])
        cumulative_consumed = update_consumed(cumulative_consumed, consumption)
        remaining = get_remaining(r["resources"], cumulative_consumed)
        resource_usage.append({
            "village": v["village_name"],
            "consumed": dict(consumption),
            "remaining": dict(remaining),
        })

    tracking_data.append({
        "clinic_id": r["clinic_id"],
        "hub": hub,
        "route_villages": route_villages,
        "total_distance": r["total_distance"],
        "resources": r["resources"],
        "etas": etas,
        "resource_usage": resource_usage,
    })

# ═══════════════════════════════════════════════════════════════════
#  ANALYTICS & IMPACT DASHBOARD
# ═══════════════════════════════════════════════════════════════════

st.markdown("---")
st.markdown("## 📈 Analytics & Impact Dashboard")

# ── Coverage Metrics ─────────────────────────────────────────────
st.markdown("### 🎯 Coverage")
an1, an2, an3, an4 = st.columns(4)

total_villages = len(village_df)
total_covered = sum(len(r["route"]) for r in results)
high_risk_villages = village_df[village_df["risk_category"] == "High"]

# Check how many high-risk villages are in the first half of each route
high_risk_first_half = 0
total_high_risk = len(high_risk_villages)
for r in results:
    route = r["route"]
    first_half = route[:max(1, len(route) // 2)]
    for v_idx in first_half:
        if village_df.loc[v_idx, "risk_category"] == "High":
            high_risk_first_half += 1

pct_high_first = (high_risk_first_half / total_high_risk * 100) if total_high_risk > 0 else 0

with an1:
    st.metric("🏘️ Total Villages", total_villages)
with an2:
    st.metric("✅ Villages Covered", total_covered)
with an3:
    st.metric("🔴 High-Risk Served First", f"{pct_high_first:.0f}%")
with an4:
    coverage_pct = (total_covered / total_villages * 100) if total_villages > 0 else 0
    st.metric("📊 Coverage Rate", f"{coverage_pct:.0f}%")

# ── Response Time Analysis ───────────────────────────────────────
st.markdown("### ⏱️ Response Time Analysis")
rt1, rt2, rt3 = st.columns(3)

all_etas = []
for td in tracking_data:
    for e in td["etas"]:
        if "Return" not in e["village_name"] and "Hub" not in e["village_name"]:
            all_etas.append(e["cumulative_eta_min"])

avg_response = sum(all_etas) / len(all_etas) if all_etas else 0
max_response = max(all_etas) if all_etas else 0
min_response = min(all_etas) if all_etas else 0

with rt1:
    st.metric("⏱️ Avg Response Time", format_eta(avg_response))
with rt2:
    st.metric("🏃 Fastest Reach", format_eta(min_response))
with rt3:
    st.metric("🐌 Slowest Reach", format_eta(max_response))

# ── Distance Savings ─────────────────────────────────────────────
st.markdown("### 🛣️ Distance Optimization")
ds1, ds2, ds3 = st.columns(3)

optimized_total = sum(r["total_distance"] for r in results)

# Compute naive distance (sequential visit in village_id order)
naive_total = 0
for r in results:
    hub = r["hub"]
    v_indices = r["village_indices"]
    if v_indices:
        prev_lat, prev_lon = hub["lat"], hub["lon"]
        for v_idx in v_indices:  # unoptimized order
            v = village_df.loc[v_idx]
            naive_total += haversine_km(prev_lat, prev_lon, v["latitude"], v["longitude"])
            prev_lat, prev_lon = v["latitude"], v["longitude"]
        naive_total += haversine_km(prev_lat, prev_lon, hub["lat"], hub["lon"])

savings = naive_total - optimized_total
savings_pct = (savings / naive_total * 100) if naive_total > 0 else 0

with ds1:
    st.metric("🚗 Optimized Distance", f"{optimized_total:.1f} km")
with ds2:
    st.metric("📐 Naive Distance", f"{naive_total:.1f} km")
with ds3:
    st.metric("💰 Distance Saved", f"{savings:.1f} km ({savings_pct:.0f}%)", delta=f"-{savings_pct:.0f}%")

# ── Resource Utilization ─────────────────────────────────────────
st.markdown("### 💊 Resource Utilization")

utilization_rows = []
for td in tracking_data:
    total_consumed = {}
    for ru in td["resource_usage"]:
        for k, v in ru["consumed"].items():
            total_consumed[k] = total_consumed.get(k, 0) + v

    util = compute_utilization(td["resources"], total_consumed)
    row = {"Clinic": f"Clinic {td['clinic_id']}"}
    for rk, pct in util.items():
        label = rk.replace("_", " ").title()
        row[f"{label} (%)"] = pct
    utilization_rows.append(row)

if utilization_rows:
    import pandas as pd_util
    util_df = pd_util.DataFrame(utilization_rows)
    st.dataframe(util_df, use_container_width=True, hide_index=True)

# ── Bar Chart: Risk Distribution ─────────────────────────────────
st.markdown("### 📊 Risk Score Distribution")
chart_data = village_df[["village_name", "risk_score"]].sort_values("risk_score", ascending=False).set_index("village_name")
st.bar_chart(chart_data, color="#2ecc71")


# ═══════════════════════════════════════════════════════════════════
#  FUTURE SCOPE
# ═══════════════════════════════════════════════════════════════════

st.markdown("---")
st.markdown("## 🌟 Future Scope")
future_cols = st.columns(3)
with future_cols[0]:
    st.markdown("""
    **🤖 ML-Based Predictions**
    - Outbreak prediction using LSTM
    - Demand forecasting
    - Anomaly detection
    """)
with future_cols[1]:
    st.markdown("""
    **📡 IoT GPS Integration**
    - Real GPS hardware
    - Live fleet tracking
    - Geofencing alerts
    """)
with future_cols[2]:
    st.markdown("""
    **🏛️ Government APIs**
    - Health system integration
    - National disease registry
    - Supply chain feeds
    """)

