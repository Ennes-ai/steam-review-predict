import pandas as pd
from pathlib import Path
import json
from collections import Counter
import re

files = list(Path("data/Store").glob("*.json"))
print(len(files))

formats = Counter()
for f in files:
    d = json.loads(f.read_text(encoding="utf-8"))
    if not d.get("success"):
        continue
    if d.get("release_date").get("coming_soon") is True:
        formats["coming_soon"] += 1
        
    elif d.get("release_date").get("date") is None:
        formats["None"] += 1
        
    elif d.get("release_date") is None:
        formats["Relase_None"] += 1
        
    result = re.sub(r"\d","#" , d["release_date"].get("date",""))
    formats[str(result)] += 1

for k, v in formats.most_common(50):
    print(v, k)