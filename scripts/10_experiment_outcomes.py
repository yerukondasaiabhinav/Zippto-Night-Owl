
import pandas as pd
import numpy as np
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
CLEAN = os.path.join(BASE, "data", "cleaned")

# Display settings: prevent output truncation
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", None)
pd.set_option("display.float_format", "{:.4f}".format)

# Load data
assignment = pd.read_csv(
    os.path.join(RAW, "experiment_assignment.csv")
)

orders = pd.read_csv(
    os.path.join(CLEAN, "delivered_orders.csv")
)

# Parse timestamps
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Launch date
launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

# Identify night orders: 00:00 to 03:59 IST
orders["hour"] = orders["created_at_ist"].dt.hour

orders["is_night"] = orders["hour"].between(0, 3)

night_orders = orders[
    orders["is_night"]
].copy()

# Attach experiment group
night_orders = night_orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Check missing assignments
print("\nMissing experiment assignments:",
      night_orders["experiment_group"].isna().sum())

# Customer-level night-order metrics
customer_orders = (
    night_orders.groupby(
        ["customer_id", "experiment_group"]
    )
    .agg(
        night_order_count=("order_id", "nunique"),
        total_night_gmv=("gmv", "sum"),
        total_delivery_fee=("delivery_fee", "sum")
    )
    .reset_index()
)

# Include every assigned customer, including zero-order users
customer_summary = assignment.merge(
    customer_orders,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

customer_summary[
    ["night_order_count", "total_night_gmv", "total_delivery_fee"]
] = customer_summary[
    ["night_order_count", "total_night_gmv", "total_delivery_fee"]
].fillna(0)

customer_summary["has_night_order"] = (
    customer_summary["night_order_count"] > 0
)

# Group-level results
summary = customer_summary.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "nunique"),
    customers_with_night_orders=("has_night_order", "sum"),
    total_night_orders=("night_order_count", "sum"),
    total_night_gmv=("total_night_gmv", "sum"),
    total_delivery_fee=("total_delivery_fee", "sum")
)

summary["night_conversion_pct"] = (
    summary["customers_with_night_orders"]
    / summary["assigned_users"] * 100
)

summary["night_orders_per_assigned_user"] = (
    summary["total_night_orders"]
    / summary["assigned_users"]
)

summary["average_gmv_per_night_order"] = (
    summary["total_night_gmv"]
    / summary["total_night_orders"]
)

summary["average_delivery_fee_per_night_order"] = (
    summary["total_delivery_fee"]
    / summary["total_night_orders"]
)

print("\n========== EXPERIMENT OUTCOME ANALYSIS ==========")

print("\n1. COMPLETE CUSTOMER-LEVEL RESULTS:")
print(summary.to_string())

# Calculate lift
control_rate = summary.loc[
    "control", "night_orders_per_assigned_user"
]

free_rate = summary.loc[
    "free_delivery", "night_orders_per_assigned_user"
]

lift_pct = (free_rate - control_rate) / control_rate * 100

print("\n2. NIGHT ORDERS PER ASSIGNED USER:")
print(f"Control: {control_rate:.4f}")
print(f"Free delivery: {free_rate:.4f}")
print(f"Relative lift: {lift_pct:.2f}%")

# Average order value
print("\n3. AVERAGE ORDER VALUE AMONG NIGHT ORDERS:")

aov = night_orders.groupby("experiment_group").agg(
    average_gmv=("gmv", "mean"),
    average_delivery_fee=("delivery_fee", "mean"),
    order_count=("order_id", "nunique")
)

print(aov.to_string())

# Weekly trend
print("\n4. WEEKLY NIGHT ORDERS BY EXPERIMENT GROUP:")

night_orders["week"] = (
    night_orders["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W")
    .astype(str)
)

weekly = night_orders.groupby(
    ["week", "experiment_group"]
).agg(
    night_orders=("order_id", "nunique"),
    customers=("customer_id", "nunique"),
    average_gmv=("gmv", "mean"),
    average_delivery_fee=("delivery_fee", "mean")
).reset_index()

print(weekly.to_string(index=False))

# Delivery fee verification
print("\n5. DELIVERY FEE CHECK:")

fee_check = night_orders.groupby(
    "experiment_group"
)["delivery_fee"].agg(
    ["count", "mean", "sum", "min", "max"]
)

print(fee_check.to_string())

# Zero-order customers
print("\n6. ZERO-NIGHT-ORDER CUSTOMERS:")

zero_orders = customer_summary[
    customer_summary["night_order_count"] == 0
].groupby("experiment_group").size()

print(zero_orders.to_string())

print("\n========== ANALYSIS COMPLETE ==========")
