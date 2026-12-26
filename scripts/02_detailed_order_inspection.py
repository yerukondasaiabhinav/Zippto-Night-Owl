
import pandas as pd

path = r"D:\Zippto_Night_Owl\data\raw\orders.csv"

df = pd.read_csv(path, low_memory=False)

print("\n========== ORDER INSPECTION ==========")

# 1. Exact duplicate rows
print("\nExact duplicate rows:")
print(df.duplicated().sum())

# 2. Repeated order IDs
print("\nRepeated order ID rows:")
print(df.duplicated(subset=["order_id"]).sum())

print("\nOrder ID duplicate groups:")
print(df.loc[df.duplicated("order_id", keep=False)]
        .groupby("order_id").size().value_counts().sort_index())

# 3. Order statuses
print("\nOrder statuses:")
print(df["status"].value_counts(dropna=False))

# 4. City variations
print("\nCity values:")
print(df["city"].value_counts(dropna=False))

# 5. Test orders
print("\nTest order counts:")
print(df["is_test"].value_counts(dropna=False))

# 6. Timestamp formats
print("\nSource systems:")
print(df["source_system"].value_counts(dropna=False))

print("\nTimestamp samples:")
print(df["created_at"].head(20).to_string(index=False))

# 7. Refund records
print("\nRefund-related records:")
print(df[df["status"].str.contains(
    "refund", case=False, na=False
)]["status"].value_counts())

print("\nOrder IDs ending in -R:")
print(df["order_id"].str.endswith("-R", na=False).sum())

# 8. Numeric summaries
print("\nFinancial columns:")
print(df[["gmv", "discount", "delivery_fee"]].describe())

# 9. Date range
print("\nRaw timestamp range:")
print("Earliest:", df["created_at"].min())
print("Latest:", df["created_at"].max())

print("\n========== INSPECTION COMPLETE ==========")
