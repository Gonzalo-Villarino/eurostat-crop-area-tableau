"""Download a bounded Eurostat slice and create auditable Tableau-ready CSVs.

Python standard library only. No credentials or proprietary data.
Run from any directory: python3 scripts/build_dataset.py [--refresh]
Without --refresh, reuse the saved raw response for reproducibility.
"""
import csv
import datetime as dt
import hashlib
import itertools
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
for sub in ("data/raw", "data/processed", "outputs", "tableau"):
    (ROOT / sub).mkdir(parents=True, exist_ok=True)
COUNTRIES = ["CH", "DE", "FR", "IT", "ES", "NL", "PL"]
CROPS = ["F1110", "F1120", "S0000", "V4100", "I4000"]
YEARS = list(range(2014, 2024))
params = [("lang", "EN"), ("freq", "A"), ("strucpro", "AR_THS_HA"),
          ("sinceTimePeriod", "2014"), ("untilTimePeriod", "2023")]
params += [("geo", g) for g in COUNTRIES] + [("crops", c) for c in CROPS]
URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/apro_cpsh1?" + urllib.parse.urlencode(params)
raw = ROOT / "data/raw/eurostat_apro_cpsh1.json"
if "--refresh" in sys.argv or not raw.exists():
    content = urllib.request.urlopen(URL, timeout=60).read()
    assert json.loads(content).get("class") == "dataset", "Expected Eurostat dataset before replacing snapshot"
    raw.write_bytes(content)
    (ROOT / "data/raw/provenance.json").write_text(json.dumps({
        "source_url": URL, "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sha256": hashlib.sha256(content).hexdigest(),
        "dataset": "apro_cpsh1", "indicator": "AR_THS_HA",
        "scope": "Seven countries, five selected crops, 2014–2023; independent work sample."
    }, indent=2))
d = json.loads(raw.read_text())
assert d.get("class") == "dataset", "Expected JSON-stat dataset"
ids, sizes = d["id"], d["size"]
indices = {}
for name in ids:
    ix = d["dimension"][name]["category"]["index"]
    indices[name] = ix if isinstance(ix, dict) else {v: i for i, v in enumerate(ix)}
def lookup(crop, geo, year, key="value"):
    codes = {"freq": "A", "crops": crop, "strucpro": "AR_THS_HA", "geo": geo, "time": str(year)}
    pos = 0
    for name, size in zip(ids, sizes):
        if codes[name] not in indices[name]:
            return None
        pos = pos * size + indices[name][codes[name]]
    values = d.get(key, {})
    return values.get(str(pos)) if isinstance(values, dict) else values[pos] if pos < len(values) else None
labels = {name: d["dimension"][name]["category"]["label"] for name in ids}
rows = []
for country, crop, year in itertools.product(COUNTRIES, CROPS, YEARS):
    value = lookup(crop, country, year)
    flag = lookup(crop, country, year, "status") or ""
    reason = "" if value is not None else "Confidential" if "C" in flag else "No value supplied"
    rows.append({"Country": labels["geo"][country], "Country_code": country,
                 "Crop": labels["crops"][crop], "Crop_code": crop, "Year": year,
                 "Area_thousand_ha": value, "Area_ha": None if value is None else value * 1000,
                 "Reported": int(value is not None), "Source_flag": flag,
                 "Dataset": "apro_cpsh1", "Indicator": "AR_THS_HA",
                 "Missing_reason": reason, "Qualified": int(bool(flag)),
                 "Flag_label": d.get("extension", {}).get("status", {}).get("label", {}).get(flag, flag)})
assert len(rows) == 350
assert len({(r["Country_code"], r["Crop_code"], r["Year"]) for r in rows}) == len(rows)
assert all(r["Area_ha"] is None or r["Area_ha"] >= 0 for r in rows)
def write_csv(path, records):
    with (ROOT / path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
write_csv("data/processed/crop_area_long.csv", rows)
# Reproduce the exact core-column CSV used by the Tableau workbook.
# Audit-only columns remain in the processed long file.
tableau_columns = ["Country", "Country_code", "Crop", "Crop_code", "Year",
                   "Area_thousand_ha", "Area_ha", "Reported", "Source_flag", "Dataset", "Indicator"]
tableau_rows = [{k: r[k] for k in tableau_columns} for r in rows]
import_path = ROOT / "tableau/input_dataset.csv"
if import_path.exists() and "--refresh" not in sys.argv:
    with import_path.open(newline="", encoding="utf-8") as f:
        imported = list(csv.DictReader(f))
    canonical = lambda rs: sorted(tuple("" if r[k] is None else str(r[k]) for k in tableau_columns) for r in rs)
    assert canonical(imported) == canonical(tableau_rows), "Tableau input differs from retained source snapshot"
write_csv("tableau/input_dataset.csv", tableau_rows)
summaries = []
for country, crop in itertools.product(COUNTRIES, CROPS):
    group = [r for r in rows if r["Country_code"] == country and r["Crop_code"] == crop]
    start, end = group[0]["Area_ha"], group[-1]["Area_ha"]
    # Conservative display rule, not a statistical threshold: avoid unstable
    # relative changes for very small baselines and retain absolute changes.
    change = None if start is None or end is None or start < 100 else round((end / start - 1) * 100, 1)
    early, late = group[:3], group[-3:]
    mean_start = sum(r['Area_ha'] for r in early) / 3 if all(r['Area_ha'] is not None for r in early) else None
    mean_end = sum(r['Area_ha'] for r in late) / 3 if all(r['Area_ha'] is not None for r in late) else None
    summaries.append({"Country": group[0]["Country"], "Country_code": country,
                      "Crop": group[0]["Crop"], "Crop_code": crop,
                      "Area_2014_ha": start, "Area_2023_ha": end,
                      "Change_2014_to_2023_pct": change,
                      "Absolute_change_ha": None if start is None or end is None else round(end - start, 1),
                      "Mean_2014_to_2016_ha": None if mean_start is None else round(mean_start, 1),
                      "Mean_2021_to_2023_ha": None if mean_end is None else round(mean_end, 1),
                      "Mean_endpoint_change_pct": None if mean_start is None or mean_end is None or mean_start < 100 else round((mean_end / mean_start - 1) * 100, 1),
                      "Reported_years": sum(r["Reported"] for r in group), "Expected_years": 10,
                      "Coverage_pct": 100 * sum(r["Reported"] for r in group) / 10,
                      "Unqualified_reported_years": sum(r['Reported'] and not r['Source_flag'] for r in group),
                      "Missing_reasons": "; ".join(f"{r['Year']}:{r['Missing_reason']}" for r in group if r['Missing_reason']),
                      "All_year_flags": "; ".join(f"{r['Year']}:{r['Source_flag']}" for r in group if r['Source_flag']),
                      "Endpoint_flags": "; ".join(f"{r['Year']}:{r['Source_flag']}" for r in (group[0], group[-1]) if r["Source_flag"]),
                      "Endpoint_change_note": "Unavailable endpoint" if start is None or end is None else "Baseline below 100 ha; percentage withheld" if start < 100 else "Qualified source endpoint; interpret cautiously" if group[0]['Source_flag'] or group[-1]['Source_flag'] else "Descriptive endpoint comparison"})
write_csv("data/processed/crop_area_summary.csv", summaries)
qa = {"expected_rows": len(rows), "reported_rows": sum(r["Reported"] for r in rows),
      "missing_rows": sum(not r["Reported"] for r in rows),
      "flagged_rows": sum(bool(r["Source_flag"]) for r in rows),
      "duplicate_keys": len(rows) - len({(r['Country_code'], r['Crop_code'], r['Year']) for r in rows}),
      "negative_areas": sum(r['Area_ha'] is not None and r['Area_ha'] < 0 for r in rows),
      "endpoint_changes_available": sum(r["Change_2014_to_2023_pct"] is not None for r in summaries),
      "missing_policy": "Empty CSV value = missing, never zero; no imputation.",
      "unit_conversion": "Area_ha = Area_thousand_ha * 1000",
      "limits": "Selected crop areas only; not official minor-crop classification, market value, pesticide need, causal effects or regulatory recommendations."}
(ROOT / "outputs/quality_checks.json").write_text(json.dumps(qa, indent=2))
print(json.dumps(qa, indent=2))
print("Country-level examples:")
for r in summaries:
    if r["Country_code"] == "CH":
        print(r)
