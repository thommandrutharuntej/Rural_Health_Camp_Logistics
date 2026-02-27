"""Quick sanity check for all backend modules."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.data_loader import load_village_data, preprocess
from backend.risk_engine import calculate_risk_scores
from backend.clinic_assignment import assign_villages
from backend.route_optimizer import optimize_route, build_clinic_distance_matrix
from backend.resource_allocator import allocate_resources
from backend.report_generator import generate_report

# 1. Load & preprocess
df = load_village_data("data/sample_villages.csv")
df = preprocess(df)
print(f"[1] Loaded {len(df)} villages  ✅")

# 2. Risk scores
df = calculate_risk_scores(df)
high = (df["risk_category"] == "High").sum()
med = (df["risk_category"] == "Medium").sum()
low = (df["risk_category"] == "Low").sum()
print(f"[2] Risk: High={high}, Medium={med}, Low={low}  ✅")

# 3. Clinic assignment
hubs = [{"lat": 17.385, "lon": 78.4867}] * 3
assignments = assign_villages(df, 3, hubs)
for cid, info in assignments.items():
    print(f"[3] Clinic {cid}: {len(info['village_indices'])} villages")
print("    ✅ Assignment OK")

# 4. Route optimization
for cid, info in assignments.items():
    matrix, idx_map = build_clinic_distance_matrix(info["hub"], df, info["village_indices"])
    route, dist = optimize_route(df, info["village_indices"], info["hub"], matrix, idx_map)
    names = [df.loc[i, "village_name"] for i in route]
    print(f"[4] Clinic {cid} route: Hub → {' → '.join(names)} → Hub  ({dist} km)")
print("    ✅ Routing OK")

# 5. Resource allocation
total_res = {"doctors": 10, "nurses": 15, "medicines": 500, "test_kits": 200, "vaccines": 300}
alloc = allocate_resources(assignments, total_res, df)
for cid, res in alloc.items():
    print(f"[5] Clinic {cid}: {res}")
print("    ✅ Allocation OK")

# 6. Report generation
results = []
for cid, info in assignments.items():
    matrix, idx_map = build_clinic_distance_matrix(info["hub"], df, info["village_indices"])
    route, dist = optimize_route(df, info["village_indices"], info["hub"], matrix, idx_map)
    results.append({
        "clinic_id": cid, "hub": info["hub"], "route": route,
        "total_distance": dist, "resources": alloc[cid],
        "village_indices": info["village_indices"],
    })
report = generate_report(results, df)
print(f"[6] Report: {len(report)} chars  ✅")

print("\n🎉 ALL MODULES VERIFIED SUCCESSFULLY!")
