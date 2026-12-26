
import pandas as pd

path = r"D:\Zippto_Night_Owl\data\raw\orders.csv"
df = pd.read_csv(path, low_memory=False)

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

df["city_clean"] = (
    df["city"].str.strip().str.lower().map(city_map)
)

# 2. Parse timestamps into IST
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

# Use a timezone-aware column from the beginning
df["created_at_ist"] = pd.Series(
    pd.NaT,
    index=df.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

df.loc[app_mask, "created_at_ist"] = app_times
df.loc[legacy_mask, "created_at_ist"] = legacy_times

# 3. Identify repeated order IDs
duplicates = df[df.duplicated("order_id", keep=False)].copy()

compare_columns = [
    col for col in df.columns
    if col not in ["created_at", "source_system", "city"]
]

# 4. Check remaining conflicts after normalization
remaining_conflicts = (
    duplicates.groupby("order_id")
    .filter(
        lambda group: len(
            group[compare_columns].drop_duplicates()
        ) > 1
    )
)

total_groups = duplicates["order_id"].nunique()
unresolved_groups = remaining_conflicts["order_id"].nunique()

print("\n========== DUPLICATE RESOLUTION VALIDATION ==========")
print("Repeated order ID groups:", total_groups)
print("Groups with remaining conflicts:", unresolved_groups)
print(
    "Groups resolved by normalization:",
    total_groups - unresolved_groups
)

print("\nUnresolved conflict samples:")

for order_id in remaining_conflicts["order_id"].unique()[:5]:
    print("\nOrder ID:", order_id)
    print(
        remaining_conflicts[
            remaining_conflicts["order_id"] == order_id
        ][compare_columns].to_string(index=False)
    )

print("\nMissing normalized timestamps:",
      df["created_at_ist"].isna().sum())

print("Unmapped city values:",
      df["city_clean"].isna().sum())

print("\n========== VALIDATION COMPLETE ==========")
