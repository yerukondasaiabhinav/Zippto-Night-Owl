
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
path = os.path.join(
    BASE, "data", "cleaned", "orders_cleaned_all_status.csv"
)

df = pd.read_csv(path, low_memory=False)

# Separate original orders and refunds
refunds = df[df["status"] == "REFUNDED"].copy()
orders = df[df["status"] != "REFUNDED"].copy()

# Remove -R suffix to find the original order
refunds["parent_order_id"] = refunds["order_id"].str.replace(
    "-R", "", regex=False
)

# Match refund records with original orders
parent_data = orders[
    ["order_id", "status", "city", "created_at_ist", "gmv"]
].copy()

matched = refunds.merge(
    parent_data,
    left_on="parent_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_parent"),
    indicator=True
)

print("\n========== REFUND VALIDATION ==========")

print("Total refund records:", len(refunds))

print("\nParent order matching:")
print(matched["_merge"].value_counts())

print("\nOriginal parent order status:")
print(matched["status_parent"].value_counts(dropna=False))

print("\nRefund city vs parent city:")
print(
    (matched["city_refund"] == matched["city_parent"])
    .value_counts(dropna=False)
)

print("\nRefund timestamp vs parent timestamp:")
print(
    (
        matched["created_at_ist_refund"]
        == matched["created_at_ist_parent"]
    ).value_counts(dropna=False)
)

print("\nRefund amount checks:")
print("Negative refund GMV rows:", (refunds["gmv"] < 0).sum())
print("Non-negative refund GMV rows:", (refunds["gmv"] >= 0).sum())

print("\nRefunds with missing parent:")
print(matched["_merge"].eq("left_only").sum())

print("\n========== VALIDATION COMPLETE ==========")
