
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
CLEAN = os.path.join(BASE, "data", "cleaned")

assignment = pd.read_csv(
    os.path.join(RAW, "experiment_assignment.csv")
)

customers = pd.read_csv(
    os.path.join(RAW, "customers.csv")
)

orders = pd.read_csv(
    os.path.join(CLEAN, "delivered_orders.csv"),
    low_memory=False
)

# Convert order timestamps to IST-aware datetime
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Since launch: 28 September 2026, 00:00 IST
launch = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

launch_orders = orders[
    orders["created_at_ist"] >= launch
].copy()

print("\n========== EXPERIMENT VALIDATION ==========")

print("Assignment rows:", len(assignment))
print("Unique assigned customers:", assignment["customer_id"].nunique())

print("\nExperiment groups:")
print(assignment["experiment_group"].value_counts())

print("\nDuplicate assignment customer IDs:",
      assignment["customer_id"].duplicated().sum())

print("\nCustomer table rows:", len(customers))
print("Unique customers:", customers["customer_id"].nunique())

print("\nAssignment customers missing from customer table:",
      (~assignment["customer_id"].isin(customers["customer_id"])).sum())

print("\nLaunch-period delivered orders:", len(launch_orders))

print("Launch-period orders with no assignment:",
      (~launch_orders["customer_id"].isin(assignment["customer_id"])).sum())

# Count orders per assigned customer, retaining zero-order users
user_orders = (
    launch_orders.groupby("customer_id")
    .size()
    .rename("night_or_day_orders")
)

experiment_users = assignment.merge(
    user_orders,
    on="customer_id",
    how="left"
)

experiment_users["night_or_day_orders"] = (
    experiment_users["night_or_day_orders"].fillna(0).astype(int)
)

print("\nAssigned users including zero-order users:")
print(experiment_users.groupby("experiment_group")[
    "customer_id"
].count())

print("\nUsers with zero delivered orders:")
print(
    experiment_users.assign(
        zero_orders=experiment_users["night_or_day_orders"] == 0
    ).groupby("experiment_group")["zero_orders"].sum()
)

print("\n========== VALIDATION COMPLETE ==========")
