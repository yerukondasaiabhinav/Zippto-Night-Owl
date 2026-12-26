
import pandas as pd
import numpy as np
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
CLEAN = os.path.join(BASE, "data", "cleaned")

LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# Business costs
GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0

print("\n========== WEEKLY CONTRIBUTION PER ASSIGNED USER ==========")

# 1. Load data
assignment = pd.read_csv(
    os.path.join(RAW, "experiment_assignment.csv")
)

orders = pd.read_csv(
    os.path.join(CLEAN, "delivered_orders.csv")
)

refunds = pd.read_csv(
    os.path.join(CLEAN, "refunds.csv")
)

rider_costs = pd.read_csv(
    os.path.join(RAW, "cost_rider_by_hour.csv")
)

# 2. Parse timestamps into IST
orders["created_at_ist"] = (
    pd.to_datetime(orders["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

refunds["created_at_ist"] = (
    pd.to_datetime(refunds["created_at_ist"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
)

# 3. Keep launch-period night orders
orders = orders[
    (orders["created_at_ist"] >= LAUNCH_DATE)
    & (orders["created_at_ist"].dt.hour < 4)
].copy()

orders["week_start"] = (
    orders["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W-SUN")
    .dt.start_time
)

# 4. Attach experiment group
orders = orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

if orders["experiment_group"].isna().any():
    raise ValueError("Some night orders have no experiment assignment.")

# 5. Calculate variable contribution from delivered orders
orders = orders.merge(
    rider_costs,
    left_on=orders["created_at_ist"].dt.hour,
    right_on="hour",
    how="left"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for an order hour.")

orders["order_contribution"] = (
    GROSS_MARGIN * (orders["gmv"] - orders["discount"])
    + orders["delivery_fee"]
    - orders["rider_cost_per_order"]
    - PACKAGING_COST
)

# 6. Calculate refund impact
# Refund IDs end in -R. Match each refund to its original delivered order.
refunds["parent_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

refunds = refunds.merge(
    orders[
        ["order_id", "customer_id", "experiment_group", "week_start"]
    ],
    left_on="parent_order_id",
    right_on="order_id",
    how="inner",
    suffixes=("_refund", "_parent")
)

# Refunds reduce merchandise margin.
refunds["refund_contribution_impact"] = (
    GROSS_MARGIN * refunds["gmv"]
)

# 7. Weekly delivered-order contribution
weekly_orders = (
    orders.groupby(["week_start", "experiment_group"])
    ["order_contribution"]
    .sum()
    .reset_index()
    .rename(columns={"order_contribution": "delivered_contribution"})
)

# 8. Weekly refund impact, attributed to original order week
weekly_refunds = (
    refunds.groupby(["week_start", "experiment_group"])
    ["refund_contribution_impact"]
    .sum()
    .reset_index()
)

# 9. Combine delivered contribution and refund impact
weekly = weekly_orders.merge(
    weekly_refunds,
    on=["week_start", "experiment_group"],
    how="left"
)

weekly["refund_contribution_impact"] = (
    weekly["refund_contribution_impact"].fillna(0)
)

weekly["total_contribution"] = (
    weekly["delivered_contribution"]
    + weekly["refund_contribution_impact"]
)

# 10. Include every week and both experiment groups
all_weeks = sorted(orders["week_start"].unique())
groups = ["control", "free_delivery"]

complete_index = pd.MultiIndex.from_product(
    [all_weeks, groups],
    names=["week_start", "experiment_group"]
)

weekly = (
    weekly.set_index(["week_start", "experiment_group"])
    .reindex(complete_index, fill_value=0)
    .reset_index()
)

# 11. Assigned-user denominators
group_sizes = (
    assignment.groupby("experiment_group")["customer_id"]
    .nunique()
    .to_dict()
)

weekly["assigned_users"] = weekly["experiment_group"].map(group_sizes)

weekly["contribution_per_assigned_user"] = (
    weekly["total_contribution"] / weekly["assigned_users"]
)

# 12. Display weekly financial performance
print("\nWeekly contribution per assigned user:")

print(
    weekly[
        [
            "week_start",
            "experiment_group",
            "delivered_contribution",
            "refund_contribution_impact",
            "total_contribution",
            "assigned_users",
            "contribution_per_assigned_user"
        ]
    ].to_string(
        index=False,
        formatters={
            "delivered_contribution": "Rs. {:.2f}".format,
            "refund_contribution_impact": "Rs. {:.2f}".format,
            "total_contribution": "Rs. {:.2f}".format,
            "contribution_per_assigned_user": "Rs. {:.2f}".format
        }
    )
)

# 13. Compare free delivery against control each week
pivot = weekly.pivot(
    index="week_start",
    columns="experiment_group",
    values="contribution_per_assigned_user"
)

pivot["absolute_difference"] = (
    pivot["free_delivery"] - pivot["control"]
)

pivot["relative_difference_percentage"] = (
    pivot["absolute_difference"] / pivot["control"] * 100
)

print("\n========== WEEKLY FINANCIAL EXPERIMENT EFFECT ==========")

print(
    pivot.to_string(
        formatters={
            "control": "Rs. {:.2f}".format,
            "free_delivery": "Rs. {:.2f}".format,
            "absolute_difference": "Rs. {:.2f}".format,
            "relative_difference_percentage": "{:.2f}%".format
        }
    )
)

print("\n========== WEEKLY CONTRIBUTION ANALYSIS COMPLETE ==========")
