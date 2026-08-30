import pandas as pd
from pathlib import Path
import json

all_games= {}

files = sorted(Path("data/raw").glob("spy_page_*.json"))

for f in files:
    with open(f, encoding="utf-8") as fh:
        all_games.update(json.load(fh))

df = pd.DataFrame.from_dict(all_games, orient="index")
print(f"Toplam oyun: {len(df)}")


df["total_reviews"] = df["positive"] + df["negative"]
print(f"50+ yorumu olan: {(df['total_reviews'] >= 50).sum()}")

df["ratio"] = df["positive"] / df["total_reviews"]
mask = df["total_reviews"] >= 50
print(f"0.80 üstü oranı: {(df.loc[mask, 'ratio'] >= 0.80).mean():.2%}")

print(df.head())
print(df.isnull().sum())