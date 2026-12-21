"""Generate synthetic records for local software demonstrations only.
Never describe this file's output as real property transactions or market evidence.
"""
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
rng = np.random.default_rng(42)
localities = {
    "Guduvanchery": 3600, "Tambaram": 5200, "Medavakkam": 6100,
    "Pallavaram": 5900, "Porur": 6500, "OMR": 7200,
}
rows = []
for _ in range(2400):
    locality = rng.choice(list(localities))
    property_type = rng.choice(["Apartment", "Independent House", "Villa"], p=[0.48, 0.42, 0.10])
    land_area = float(rng.integers(600, 3601))
    building_area = float(rng.integers(550, 3001))
    bedrooms = int(rng.integers(1, 6))
    age = int(rng.integers(0, 31))
    road_width = float(rng.choice([12, 18, 24, 30, 40]))
    distance_station = float(rng.uniform(0.3, 9.0))
    distance_hospital = float(rng.uniform(0.2, 7.0))
    distance_school = float(rng.uniform(0.1, 5.0))
    demand_index = float(rng.uniform(1, 10))
    rate = localities[locality]
    type_factor = {"Apartment": 1.00, "Independent House": 1.12, "Villa": 1.28}[property_type]
    location_factor = max(0.72, 1.15 - distance_station * 0.025 - distance_hospital * 0.012 - distance_school * 0.008)
    condition_factor = max(0.68, 1.0 - age * 0.009)
    connectivity_factor = 0.92 + min(road_width, 40) * 0.003
    price = (building_area * rate * type_factor * location_factor + land_area * rate * 0.18) * condition_factor * connectivity_factor * (0.88 + demand_index * 0.025)
    price *= rng.normal(1.0, 0.085)
    rows.append({
        "locality": locality, "property_type": property_type,
        "land_area_sqft": land_area, "building_area_sqft": building_area,
        "bedrooms": bedrooms, "age_years": age, "road_width_ft": road_width,
        "distance_station_km": distance_station, "distance_hospital_km": distance_hospital,
        "distance_school_km": distance_school, "demand_index": demand_index,
        "sale_price_inr": round(max(price, 100000), 0),
    })

output = BASE_DIR / "properties_demo.csv"
pd.DataFrame(rows).to_csv(output, index=False)
print(f"Created {output.name}: {len(rows):,} SYNTHETIC demonstration records.")
print("Not real transactions. Do not claim these prices or metrics represent the Indian property market.")
