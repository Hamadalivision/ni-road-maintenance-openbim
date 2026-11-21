"""
Download DfI Roads annual reports to the 11 councils from the Northern Ireland
Official Publications Archive (NIOPA, DSpace 9 REST API). These reports list
completed structural maintenance works per council and year (km and cost of
resurfacing, surface dressing, micro surfacing) with road-level locations.

Output: ../inputs/dfi_council_reports/<council>__<filename>.pdf and index.csv
Run:    uv run --with requests python get_council_reports.py
"""
from pathlib import Path
import csv
import re
import requests

API = "https://niopa.qub.ac.uk/server/api"
OUT = Path(__file__).resolve().parents[1] / "inputs" / "dfi_council_reports"
OUT.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0 (research data download)"}
ITEMS = {
    "Newry Mourne and Down": "d20d9765-b196-4621-85b9-bce5ef9b43c0",
    "Mid Ulster": "dd560fd5-fec2-4230-8fb1-4d08d6a224b2",
    "Mid and East Antrim": "1f0b840d-fb80-4681-af0b-bc7973752bfc",
    "Lisburn and Castlereagh": "3d07c88e-31ee-4cc5-8330-033538e9cb84",
    "Fermanagh and Omagh": "7c4fd70d-9d5f-4841-b115-8b031eb6c819",
    "Derry City and Strabane": "813997c0-e102-4baf-9688-9a7c918c4389",
    "Causeway Coast and Glens": "2781917d-ca99-4fe8-b1eb-9f90b5830b70",
    "Belfast": "16c3da8f-08af-4f1d-98ee-cd5655540a51",
    "Armagh City Banbridge and Craigavon": "df0e7451-47eb-4e1f-bf1a-23de099d0a0e",
    "Ards and North Down": "c7c9e4a6-c225-4329-9ab6-3a3f4547d14b",
    "Antrim and Newtownabbey": "dfe5ff40-43f9-4827-8c46-ca15b1d24e5b",
}
rows = []
for council, uuid in ITEMS.items():
    b = requests.get(f"{API}/core/items/{uuid}/bundles", headers=H, timeout=60).json()
    for bundle in b["_embedded"]["bundles"]:
        if bundle["name"] != "ORIGINAL":
            continue
        url = bundle["_links"]["bitstreams"]["href"] + "?size=200"
        bs = requests.get(url, headers=H, timeout=60).json()["_embedded"]["bitstreams"]
        for x in bs:
            name = x["name"]
            yrs = [int(y) for y in re.findall(r"20\d\d", name)]
            year = max(yrs) if yrs else None
            keep = name.lower().endswith(".pdf") and year is not None and year >= 2020
            path = OUT / f"{council.replace(' ', '_')}__{name}"
            if keep and not path.exists():
                r = requests.get(x["_links"]["content"]["href"], headers=H, timeout=180)
                path.write_bytes(r.content)
            rows.append({"council": council, "file": name, "year_in_name": year, "downloaded": keep,
                         "bytes": x.get("sizeBytes"), "local": path.name if keep else ""})
            print(council, "|", name, "|", year, "|", "downloaded" if keep else "skipped")
with open(OUT / "index.csv", "w", newline="", encoding="utf8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(len([r for r in rows if r["downloaded"]]), "reports downloaded")
