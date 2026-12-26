
import pandas as pd
import numpy as np
import os

# ==========================================
# 1. PATHS AND SETTINGS
# ==========================================

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
CLEAN = os.path.join(BASE, "data", "cleaned")
OUTPUT = os.path.join(BASE, "outputs")

os.makedirs(OUTPUT, exist_ok=True)

LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0
GROSS_MARGIN_RATE = 0.22

# ==========================================
# 2. LOAD DATA
# ==========================================

orders = pd.read_csv(
    os.path.join(CLEAN, "delivered_orders.csv")
)

stores = pd.read_csv(
    os.path.join(RAW, "stores.csv")
)

rider_costs = pd.read_csv(
    os.path.join(RAW, "cost_rider_by_hour.csv")
)

cost_sheet = pd.read_json(
    os.path.join(RAW, "cost_sheet.json"),
    typ="series"
)

# ==========================================
# 3. PREPARE TIMESTAMPS
# ==========================================

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

orders = orders.dropna(
    subset=["created_at_ist"]
).copy()

# Only orders since launch
orders = orders[
    orders["created_at_ist"] >= LAUNCH_DATE
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour

orders["order_date"] = (
    orders["created_at_ist"].dt.date
)

orders["time_band"] = np.where(
    orders["hour"].between(0, 3),
    "Night",
    "Day"
)

# ==========================================
# 4. VALIDATE COST INPUTS
# ==========================================

gross_margin_rate = float(
    cost_sheet["gross_margin_on_goods"]
)

packaging_cost = float(
    cost_sheet["packaging_cost_per_order"]
)

night_store_cost = float(
    cost_sheet[
        "night_store_cost_per_store_per_night_inr"
    ]
)

if not np.isclose(gross_margin_rate, GROSS_MARGIN_RATE):
    print("Using gross margin from cost_sheet.json")

PACKAGING_COST = packaging_cost
NIGHT_STORE_COST = night_store_cost
GROSS_MARGIN_RATE = gross_margin_rate

rider_costs["hour"] = pd.to_numeric(
    rider_costs["hour"]
)

orders = orders.merge(
    rider_costs[["hour", "rider_cost_per_order"]],
    on="hour",
    how="left",
    validate="many_to_one"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for one or more order hours.")

# ==========================================
# 5. CALCULATE ORDER-LEVEL CONTRIBUTION
# ==========================================

orders["net_revenue"] = (
    GROSS_MARGIN_RATE
    * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
)

orders["rider_cost"] = orders[
    "rider_cost_per_order"
]

orders["variable_contribution"] = (
    orders["net_revenue"]
    - orders["rider_cost"]
    - PACKAGING_COST
)

# Fixed store cost is calculated separately
# to include store-nights with zero orders.

# ==========================================
# 6. PREPARE NIGHT-ENABLED STORES
# ==========================================

stores["night_enabled"] = (
    stores["night_enabled"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({
        "true": True,
        "1": True,
        "yes": True,
        "false": False,
        "0": False,
        "no": False
    })
)

if stores["night_enabled"].isna().any():
    raise ValueError("Unrecognized night_enabled values in stores.csv")

night_stores = stores[
    stores["night_enabled"]
].copy()

if night_stores.empty:
    raise ValueError("No night-enabled stores found.")

# ==========================================
# 7. CALCULATE ALL STORE-NIGHTS
# ==========================================

last_date = orders["created_at_ist"].max().date()

eligible_dates = pd.date_range(
    start=LAUNCH_DATE.date(),
    end=last_date,
    freq="D"
).date

store_nights = pd.MultiIndex.from_product(
    [
        night_stores["store_id"].unique(),
        eligible_dates
    ],
    names=["store_id", "order_date"]
).to_frame(index=False)

# Count delivered night orders by store and date
night_orders = orders[
    orders["time_band"] == "Night"
].copy()

night_counts = (
    night_orders.groupby(
        ["store_id", "order_date"]
    )
    .size()
    .reset_index(name="night_order_count")
)

store_nights = store_nights.merge(
    night_stores[
        ["store_id", "city"]
    ],
    on="store_id",
    how="left",
    validate="many_to_one"
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "order_date"],
    how="left",
    validate="one_to_one"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

store_nights["fixed_night_cost"] = NIGHT_STORE_COST

# Total fixed cost includes zero-order store-nights
store_nights["zero_order_night"] = (
    store_nights["night_order_count"] == 0
)

# Allocate cost across orders where orders exist.
# Zero-order store-nights remain in total fixed cost.
store_nights["fixed_cost_per_order"] = np.where(
    store_nights["night_order_count"] > 0,
    NIGHT_STORE_COST / store_nights["night_order_count"],
    0
)

# ==========================================
# 8. CALCULATE TOTAL NIGHT FIXED COST
# ==========================================

total_fixed_night_cost = (
    store_nights["fixed_night_cost"].sum()
)

zero_order_store_nights = (
    store_nights["zero_order_night"].sum()
)

print("\n========== UNIT ECONOMICS ANALYSIS ==========")

print("\n1. STORE-NIGHT COST AUDIT")
print("Night-enabled stores:", len(night_stores))
print("Eligible calendar nights:", len(eligible_dates))
print("Total store-nights:", len(store_nights))
print("Zero-order store-nights:", zero_order_store_nights)
print(
    "Total fixed night-store cost: Rs.",
    round(total_fixed_night_cost, 2)
)

# ==========================================
# 9. NIGHT VS DAY CONTRIBUTION MARGIN
# ==========================================

day_orders = orders[
    orders["time_band"] == "Day"
].copy()

night_variable_total = (
    night_orders["variable_contribution"].sum()
)

day_total = (
    day_orders["variable_contribution"].sum()
)

night_total = (
    night_variable_total - total_fixed_night_cost
)

night_count = len(night_orders)
day_count = len(day_orders)

summary = pd.DataFrame({
    "time_band": ["Day", "Night"],
    "delivered_orders": [day_count, night_count],
    "net_revenue": [
        day_orders["net_revenue"].sum(),
        night_orders["net_revenue"].sum()
    ],
    "rider_cost": [
        day_orders["rider_cost"].sum(),
        night_orders["rider_cost"].sum()
    ],
    "packaging_cost": [
        day_count * PACKAGING_COST,
        night_count * PACKAGING_COST
    ],
    "fixed_night_store_cost": [
        0,
        total_fixed_night_cost
    ],
    "total_contribution_margin": [
        day_total,
        night_total
    ]
})

summary["contribution_margin_per_order"] = (
    summary["total_contribution_margin"]
    / summary["delivered_orders"]
)

print("\n2. NIGHT VS DAY CONTRIBUTION MARGIN")
print(summary.to_string(index=False))

# ==========================================
# 10. CITY-WISE NIGHT CONTRIBUTION MARGIN
# ==========================================

city_variable = (
    night_orders.groupby("city")
    .agg(
        night_orders=("order_id", "nunique"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("order_id", "size"),
        variable_contribution=("variable_contribution", "sum")
    )
)

city_variable["packaging_cost"] *= PACKAGING_COST

city_fixed = (
    store_nights.groupby("city")
    .agg(
        fixed_night_store_cost=("fixed_night_cost", "sum"),
        store_nights=("store_id", "size"),
        zero_order_store_nights=("zero_order_night", "sum")
    )
)

city_summary = city_variable.join(
    city_fixed,
    how="outer"
).fillna(0)

city_summary["total_contribution_margin"] = (
    city_summary["variable_contribution"]
    - city_summary["fixed_night_store_cost"]
)

city_summary["contribution_margin_per_order"] = (
    city_summary["total_contribution_margin"]
    / city_summary["night_orders"].replace(0, np.nan)
)

city_summary = city_summary.sort_values(
    "contribution_margin_per_order"
)

print("\n3. CITY-WISE NIGHT ECONOMICS")
print(city_summary.to_string())

# ==========================================
# 11. HOURLY CONTRIBUTION MARGIN
# ==========================================

hourly = (
    orders.groupby("hour")
    .agg(
        delivered_orders=("order_id", "nunique"),
        average_gmv=("gmv", "mean"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
)

hourly["packaging_cost"] = (
    hourly["delivered_orders"] * PACKAGING_COST
)

hourly["variable_cm_per_order"] = (
    hourly["variable_contribution"]
    / hourly["delivered_orders"]
)

print("\n4. HOURLY ECONOMICS")
print(hourly.to_string())

print(
    "\nNote: Hourly contribution margin is before fixed "
    "night-store costs. Fixed costs are included in the "
    "night and city-level totals above."
)

# ==========================================
# 12. CITY WITH LOWEST NIGHT MARGIN
# ==========================================

valid_cities = city_summary.dropna(
    subset=["contribution_margin_per_order"]
)

if not valid_cities.empty:
    worst_city = valid_cities[
        "contribution_margin_per_order"
    ].idxmin()

    print("\n5. CITY WITH LOWEST NIGHT CM PER ORDER")
    print("City:", worst_city)
    print(
        "Contribution margin per order: Rs.",
        round(
            city_summary.loc[
                worst_city,
                "contribution_margin_per_order"
            ],
            2
        )
    )

# ==========================================
# 13. SAVE RESULTS
# ==========================================

summary.to_csv(
    os.path.join(OUTPUT, "night_vs_day_economics.csv"),
    index=False
)

city_summary.to_csv(
    os.path.join(OUTPUT, "city_night_economics.csv")
)

hourly.to_csv(
    os.path.join(OUTPUT, "hourly_economics.csv")
)

store_nights.to_csv(
    os.path.join(OUTPUT, "store_night_cost_audit.csv"),
    index=False
)

print("\n6. OUTPUT FILES SAVED")
print("outputs/night_vs_day_economics.csv")
print("outputs/city_night_economics.csv")
print("outputs/hourly_economics.csv")
print("outputs/store_night_cost_audit.csv")

print("\n========== ANALYSIS COMPLETE ==========")
