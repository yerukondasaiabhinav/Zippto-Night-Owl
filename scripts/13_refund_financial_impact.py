
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
CLEAN = os.path.join(BASE, "data", "cleaned")
OUTPUT = os.path.join(BASE, "outputs")

os.makedirs(OUTPUT, exist_ok=True)

delivered = pd.read_csv(os.path.join(CLEAN, "delivered_orders.csv"))
refunds = pd.read_csv(os.path.join(CLEAN, "refunds.csv"))

# Parse timestamps into IST
for df in [delivered, refunds]:
    df["created_at_ist"] = pd.to_datetime(
        df["created_at_ist"], errors="coerce", utc=True
    ).dt.tz_convert("Asia/Kolkata")

# Keep original delivered orders since launch
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

delivered = delivered[
    delivered["created_at_ist"] >= launch_date
].copy()

# Identify original order for each refund
refunds["original_order_id"] = refunds["order_id"].str.replace(
    r"-R$", "", regex=True
)

delivered["time_band"] = (
    delivered["created_at_ist"].dt.hour
    .between(0, 3)
    .map({True: "Night", False: "Day"})
)

# Match refund records to their original orders
matched = refunds.merge(
    delivered[
        ["order_id", "city", "created_at_ist", "time_band"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_original"),
    validate="many_to_one"
)

print("\n========== REFUND FINANCIAL IMPACT AUDIT ==========")

print("\n1. Refund matching")
print(f"Refund records in cleaned dataset: {len(refunds):,}")
print(f"Refunds matched to launch-period orders: {len(matched):,}")

# Refunds belonging to orders before launch are excluded from this analysis
print(
    f"Refunds outside launch-period orders: "
    f"{len(refunds) - len(matched):,}"
)

# Refund GMV is negative. Show the actual financial fields first.
print("\n2. Refund financial fields")
print("Total refund GMV:", round(matched["gmv"].sum(), 2))
print("Total refund discount:", round(matched["discount"].sum(), 2))
print("Total refund delivery fee:", round(matched["delivery_fee"].sum(), 2))

print("\n3. Refund impact by original order time band")

band_summary = matched.groupby("time_band").agg(
    refund_records=("order_id_refund", "count"),
    refunded_gmv=("gmv", "sum"),
    refunded_discount=("discount", "sum"),
    refund_delivery_fee=("delivery_fee", "sum")
).reset_index()

print(band_summary.to_string(index=False))

print("\n4. Refund impact by city")

city_summary = matched.groupby("city_original").agg(
    refund_records=("order_id_refund", "count"),
    refunded_gmv=("gmv", "sum")
).reset_index()

print(city_summary.to_string(index=False))

# Save detailed audit for later analysis
matched.to_csv(
    os.path.join(OUTPUT, "matched_refunds_launch_period.csv"),
    index=False
)

band_summary.to_csv(
    os.path.join(OUTPUT, "refund_impact_by_time_band.csv"),
    index=False
)

city_summary.to_csv(
    os.path.join(OUTPUT, "refund_impact_by_city.csv"),
    index=False
)

print("\n5. Files saved in outputs/")
print("- matched_refunds_launch_period.csv")
print("- refund_impact_by_time_band.csv")
print("- refund_impact_by_city.csv")

print("\nRefund audit completed.")
