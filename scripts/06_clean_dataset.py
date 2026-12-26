
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
OUT = os.path.join(BASE, "data", "cleaned")

os.makedirs(OUT, exist_ok=True)

print("Loading raw dataset...")
df = pd.read_csv(
    os.path.join(RAW, "orders.csv"),
    low_memory=False
)

raw_count = len(df)

# 1. Standardize city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df["city"] = df["city"].str.strip().str.lower().map(city_map)

# 2. Convert timestamps to IST
app_mask = df["source_system"] == "app"
legacy_mask = df["source_system"] == "legacy_pos"

app_times = pd.to_datetime(
    df.loc[app_mask, "created_at"],
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")

legacy_times = pd.to_datetime(
    df.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
).dt.tz_convert("Asia/Kolkata")

df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

df.loc[app_mask, "created_at_ist"] = app_times
df.loc[legacy_mask, "created_at_ist"] = legacy_times

# 3. Verify no missing normalized values
assert df["city"].notna().all(), "Unmapped city values found"
assert df["created_at_ist"].notna().all(), "Invalid timestamps found"

# 4. Verify duplicate groups are identical after normalization
duplicate_rows = df[df.duplicated("order_id", keep=False)]

compare_columns = [
    col for col in df.columns
    if col not in ["created_at", "source_system"]
]

for order_id, group in duplicate_rows.groupby("order_id"):
    if len(group[compare_columns].drop_duplicates()) != 1:
        raise ValueError(
            f"Unresolved conflicting records: {order_id}"
        )

duplicate_rows_removed = df.duplicated("order_id").sum()

# 5. Keep one canonical record per order ID.
# Prefer app records when both sources exist.
df["source_priority"] = df["source_system"].map({
    "app": 0,
    "legacy_pos": 1
})

df = df.sort_values(
    ["source_priority"],
    kind="stable"
)

df = df.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

df = df.drop(columns=["source_priority"])

# 6. Save normalized and deduplicated records
normalized_path = os.path.join(
    OUT, "orders_normalized_deduplicated.csv"
)
df.to_csv(normalized_path, index=False)

# 7. Exclude test orders, retaining all statuses and refunds
non_test = df[df["is_test"] == False].copy()

all_status_path = os.path.join(
    OUT, "orders_cleaned_all_status.csv"
)
non_test.to_csv(all_status_path, index=False)

# 8. Create delivered orders dataset
delivered = non_test[
    non_test["status"] == "DELIVERED"
].copy()

delivered_path = os.path.join(
    OUT, "delivered_orders.csv"
)
delivered.to_csv(delivered_path, index=False)

# 9. Keep refund records separately
refunds = non_test[
    non_test["status"] == "REFUNDED"
].copy()

refund_path = os.path.join(OUT, "refunds.csv")
refunds.to_csv(refund_path, index=False)

# 10. Print audit summary
print("\n========== CLEANING AUDIT ==========")

print("Raw rows:", raw_count)
print("Duplicate rows removed:", duplicate_rows_removed)
print("Unique order records:", len(df))
print("Test orders excluded:", int(df["is_test"].sum()))
print("Non-test records:", len(non_test))

print("\nRemaining statuses:")
print(non_test["status"].value_counts())

print("\nDelivered orders after cleaning:", len(delivered))
print("Refund records preserved:", len(refunds))

print("\nUnique cities:")
print(sorted(delivered["city"].unique()))

print("\nRemaining duplicate order IDs:", df["order_id"].duplicated().sum())
print("Missing timestamps:", df["created_at_ist"].isna().sum())
print("Missing cities:", df["city"].isna().sum())

print("\nSaved files:")
print(normalized_path)
print(all_status_path)
print(delivered_path)
print(refund_path)

print("\n========== CLEANING COMPLETE ==========")
