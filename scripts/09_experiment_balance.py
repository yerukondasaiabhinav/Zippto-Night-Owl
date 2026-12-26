
import pandas as pd
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")

assignment = pd.read_csv(
    os.path.join(RAW, "experiment_assignment.csv")
)

customers = pd.read_csv(
    os.path.join(RAW, "customers.csv")
)

df = assignment.merge(
    customers[["customer_id", "city", "signup_date"]],
    on="customer_id",
    how="left"
)

df["signup_month"] = pd.to_datetime(
    df["signup_date"], errors="coerce"
).dt.to_period("M").astype(str)

print("\n========== EXPERIMENT BALANCE CHECK ==========")

print("\n1. Group sizes:")
print(df["experiment_group"].value_counts())

print("\n2. City distribution (counts):")
print(pd.crosstab(df["city"], df["experiment_group"]))

print("\nCity distribution (percentages within each group):")
print(pd.crosstab(
    df["city"],
    df["experiment_group"],
    normalize="columns"
).round(4) * 100)

print("\n3. Signup month distribution (counts):")
print(pd.crosstab(df["signup_month"], df["experiment_group"]))

print("\nSignup month distribution (percentages within each group):")
print(pd.crosstab(
    df["signup_month"],
    df["experiment_group"],
    normalize="columns"
).round(4) * 100)

print("\n4. Assignment timestamp range:")
df["assigned_at"] = pd.to_datetime(
    df["assigned_at"], errors="coerce", utc=True
)

print("Earliest:", df["assigned_at"].min())
print("Latest:", df["assigned_at"].max())
print("Missing assignment timestamps:", df["assigned_at"].isna().sum())

print("\n========== BALANCE CHECK COMPLETE ==========")
