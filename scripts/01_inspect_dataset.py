
import pandas as pd
import os
import json

# Project data location
DATA_DIR = r"D:\Zippto_Night_Owl\data\raw"

print("=" * 60)
print("ZIPTTO NIGHT OWL - DATASET INSPECTION")
print("=" * 60)

# Inspect every CSV file
for file in os.listdir(DATA_DIR):

    if file.endswith(".csv"):
        path = os.path.join(DATA_DIR, file)

        print(f"\n\nFILE: {file}")
        print("-" * 50)

        df = pd.read_csv(path, low_memory=False)

        print("Rows:", len(df))
        print("Columns:", len(df.columns))

        print("\nColumn names:")
        print(df.columns.tolist())

        print("\nData types:")
        print(df.dtypes)

        print("\nMissing values:")
        print(df.isnull().sum())

        print("\nFirst 5 records:")
        print(df.head())

    elif file.endswith(".json"):
        path = os.path.join(DATA_DIR, file)

        print(f"\n\nFILE: {file}")
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            print(json.dumps(data, indent=4))

print("\n\nINSPECTION COMPLETED")
