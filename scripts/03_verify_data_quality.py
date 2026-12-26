
import pandas as pd

path = r"D:\Zippto_Night_Owl\data\raw\orders.csv"
df = pd.read_csv(path, low_memory=False)

print("\n========== DATA QUALITY VERIFICATION ==========")

# 1. Duplicate order IDs: identical vs conflicting records
duplicate_ids = df[df.duplicated("order_id", keep=False)].copy()

print("\nDuplicate order ID groups:")
print(duplicate_ids["order_id"].nunique())

print("\nRows with repeated order IDs:")
print(len(duplicate_ids))

# Count duplicate-ID groups containing different records
unique_rows_per_id = duplicate_ids.groupby("order_id").apply(
    lambda group: len(group.drop_duplicates()),
    include_groups=False
)

print("\nGroups with identical records only:")
print((unique_rows_per_id == 1).sum())

print("\nGroups with conflicting records:")
print((unique_rows_per_id > 1).sum())

print("\nSample repeated order IDs:")
print(duplicate_ids.groupby("order_id").size().head(10))

# 2. Timestamp format by source system
df["has_utc_marker"] = df["created_at"].str.endswith("Z", na=False)

print("\nTimestamp format by source system:")
print(pd.crosstab(df["source_system"], df["has_utc_marker"]))

print("\nUTC marker total:")
print(df["has_utc_marker"].sum())

# 3. Missing delivery time by status
print("\nMissing delivered_minutes by status:")
print(df.groupby("status")["delivered_minutes"].apply(
    lambda x: x.isna().sum()
))

# 4. Negative GMV by status
print("\nNegative GMV rows by status:")
print(df[df["gmv"] < 0]["status"].value_counts())

print("\nNegative GMV summary:")
print(df.loc[df["gmv"] < 0, ["status", "gmv"]].describe())

# 5. Refund records and parent order matching
refunds = df[df["status"] == "REFUNDED"].copy()
refunds["parent_order_id"] = refunds["order_id"].str.replace(
    "-R", "", regex=False
)

all_order_ids = set(df["order_id"].dropna())

refunds["parent_exists"] = refunds["parent_order_id"].isin(all_order_ids)

print("\nRefund parent matching:")
print(refunds["parent_exists"].value_counts())

print("\nRefund GMV summary:")
print(refunds["gmv"].describe())

# 6. Check delivered order counts before cleaning
print("\nDelivered order counts:")
print("All delivered rows:", (df["status"] == "DELIVERED").sum())
print("Delivered test rows:", (
    (df["status"] == "DELIVERED") & df["is_test"]
).sum())

print("\n========== VERIFICATION COMPLETE ==========")
