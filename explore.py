import pandas as pd
from pathlib import Path

for file in Path("data").glob("*.csv"):
    df = pd.read_csv(file)
    print("\n=====", file.name, "=====")
    print("Rows and columns:", df.shape)
    print(df.head(3).to_string())
    print("Missing values:")
    print(df.isna().sum())
    print("Fully duplicated rows:", df.duplicated().sum())