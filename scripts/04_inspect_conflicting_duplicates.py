
import pandas as pd

path = r"D:\Zippto_Night_Owl\data\raw\orders.csv"
df = pd.read_csv(path, low_memory=False)

duplicate_ids = df[df.duplicated("order_id", keep=False)]

# Find order IDs with different records
conflicting_ids = (
    duplicate_ids.groupby("order_id")
    .filter(lambda group: len(group.drop_duplicates()) > 1)
    ["order_id"]
    .unique()
)

print("Total conflicting order IDs:", len(conflicting_ids))

# Inspect first 10 conflicting groups
for order_id in conflicting_ids[:10]:
    group = df[df["order_id"] == order_id]

    print("\n" + "=" * 70)
    print("ORDER ID:", order_id)
    print(group.to_string(index=False))

    # Show exactly which columns differ
    differing_columns = [
        col for col in group.columns
        if group[col].nunique(dropna=False) > 1
    ]

    print("\nColumns that differ:", differing_columns)

print("\n========== CONFLICT INSPECTION COMPLETE ==========")
