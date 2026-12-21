#Log the results in a csv file
import csv
from pathlib import Path

FIELDS=["night","zp","sb","sb_err","pixel_scale"]

def log(path, row):
    path = Path(path)

    rows, extra=[],[]
    if path.exists():
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            extra =[c for c in (reader.fieldnames or []) if c not in FIELDS]

    #Keep manually added extra columns for older night while replacing values in FEILDS columns
    old = next((r for r in rows if r["night"]==row["night"]),{})
    rows = [r for r in rows if r["night"]!=row["night"]]
    rows.append({**old,**row})
    rows.sort(key=lambda r:r["night"])

    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS + extra)
        writer.writeheader()
        writer.writerows(rows)