
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
CLEAN = os.path.join(BASE, "data", "cleaned")
OUTPUT = os.path.join(BASE, "outputs")

delivered = pd.read_csv(os.path.join(CLEAN, "delivered_orders.csv"))
refunds = pd.read_csv(os.path.join(CLEAN, "refunds.csv"))

# Parse timestamps into IST
for df in [delivered, refunds]:
    df["created_at_ist"] = pd.to_datetime(
        df["created_at_ist"], errors="coerce", utc=True
    ).dt.tz_convert("Asia/Kolkata")

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Original delivered orders since launch
delivered = delivered[
    delivered["created_at_ist"] >= launch
].copy()

delivered["time_band"] = (
    delivered["created_at_ist"].dt.hour
    .between(0, 3)
    .map({True: "Night", False: "Day"})
)

# Match refunds to their original delivered orders
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

matched = refunds.merge(
    delivered[
        ["order_id", "city", "time_band"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original"),
    validate="many_to_one"
)

# Refund revenue impact using the supplied revenue formula
matched["refund_revenue_impact"] = (
    0.22 * (matched["gmv"] - matched["discount"])
    + matched["delivery_fee"]
)

# Aggregate original GMV and refund impact by time band
original_band = delivered.groupby("time_band").agg(
    original_gmv=("gmv", "sum"),
    delivered_orders=("order_id", "nunique")
).reset_index()

refund_band = matched.groupby("time_band").agg(
    refunded_gmv=("gmv", "sum"),
    refund_revenue_impact=("refund_revenue_impact", "sum")
).reset_index()

band = original_band.merge(
    refund_band, on="time_band", how="left"
).fillna({
    "refunded_gmv": 0,
    "refund_revenue_impact": 0
})

# Bring in the existing unit economics
base_band = pd.read_csv(
    os.path.join(OUTPUT, "night_vs_day_economics.csv")
)

band = band.merge(
    base_band[
        ["time_band", "total_contribution_margin"]
    ],
    on="time_band",
    how="left",
    validate="one_to_one"
)

band["refund_rate_pct"] = (
    band["refunded_gmv"].abs() / band["original_gmv"] * 100
)

band["adjusted_contribution_margin"] = (
    band["total_contribution_margin"]
    + band["refund_revenue_impact"]
)

band["adjusted_cm_per_order"] = (
    band["adjusted_contribution_margin"]
    / band["delivered_orders"]
)

print("\n========== REFUND-ADJUSTED NIGHT VS DAY ==========")
print(
    band[
        [
            "time_band",
            "delivered_orders",
            "original_gmv",
            "refunded_gmv",
            "refund_rate_pct",
            "refund_revenue_impact",
            "total_contribution_margin",
            "adjusted_contribution_margin",
            "adjusted_cm_per_order"
        ]
    ].round(2).to_string(index=False)
)

# City-level night refund impact
night_refunds = matched[
    matched["time_band"] == "Night"
].groupby("city_original").agg(
    refunded_gmv=("gmv", "sum"),
    refund_revenue_impact=("refund_revenue_impact", "sum")
).reset_index()

night_orders = delivered[
    delivered["time_band"] == "Night"
].groupby("city").agg(
    original_gmv=("gmv", "sum"),
    night_orders=("order_id", "nunique")
).reset_index()

city_base = pd.read_csv(
    os.path.join(OUTPUT, "city_night_economics.csv")
)

city_refund = night_orders.merge(
    night_refunds,
    left_on="city",
    right_on="city_original",
    how="left"
).fillna({
    "refunded_gmv": 0,
    "refund_revenue_impact": 0
})

city_refund = city_refund.merge(
    city_base[["city", "total_contribution_margin"]],
    on="city",
    how="left",
    validate="one_to_one"
)

city_refund["night_refund_rate_pct"] = (
    city_refund["refunded_gmv"].abs()
    / city_refund["original_gmv"] * 100
)

city_refund["adjusted_contribution_margin"] = (
    city_refund["total_contribution_margin"]
    + city_refund["refund_revenue_impact"]
)

city_refund["adjusted_cm_per_order"] = (
    city_refund["adjusted_contribution_margin"]
    / city_refund["night_orders"]
)

print("\n========== REFUND-ADJUSTED CITY NIGHT ECONOMICS ==========")
print(
    city_refund[
        [
            "city",
            "night_orders",
            "refunded_gmv",
            "night_refund_rate_pct",
            "adjusted_contribution_margin",
            "adjusted_cm_per_order"
        ]
    ].round(2).to_string(index=False)
)

band.to_csv(
    os.path.join(OUTPUT, "refund_adjusted_night_day_economics.csv"),
    index=False
)

city_refund.to_csv(
    os.path.join(OUTPUT, "refund_adjusted_city_night_economics.csv"),
    index=False
)

print("\nSaved:")
print("- refund_adjusted_night_day_economics.csv")
print("- refund_adjusted_city_night_economics.csv")
