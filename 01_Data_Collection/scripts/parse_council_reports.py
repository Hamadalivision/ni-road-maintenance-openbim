"""
Parse completed structural maintenance works from DfI Roads annual reports to councils.

Standard layout (reports from about 2023):
  TABLE n: RESURFACING - Trunk Road Network completed       -> "X Km £Y"
  TABLE n: RESURFACING - Remaining Road Network completed   -> "X Km £Y"
  TABLE n: SURFACE DRESSING completed                       -> "X Km £Y"
  TABLE n: SURFACE DRESSING (micro surfacing) completed     -> "X Km £Y"
  followed by "... locations" tables listing road numbers (A2, B90, C56, U2026 ...).
Older layouts: summary sentences such as "During 2019-20 192 kms of road were surface dressed".

Outputs (../outputs):
  council_works_totals.csv   council, works year, treatment, km, cost
  council_works_roads.csv    council, works year, treatment, road number, class
  council_works_parse_log.md what was and was not found per report
Run: uv run --with pypdf --with pandas --with tabulate python parse_council_reports.py
"""
from pathlib import Path
import re
import pandas as pd
import pypdf

BASE = Path(__file__).resolve().parents[1]
IN = BASE / "inputs" / "dfi_council_reports"
OUT = BASE / "outputs"
COUNCIL_FROM_FILE = {
    "Newry_Mourne_and_Down": "Newry, Mourne and Down", "Mid_Ulster": "Mid Ulster",
    "Mid_and_East_Antrim": "Mid and East Antrim", "Lisburn_and_Castlereagh": "Lisburn and Castlereagh",
    "Fermanagh_and_Omagh": "Fermanagh and Omagh", "Derry_City_and_Strabane": "Derry City and Strabane",
    "Causeway_Coast_and_Glens": "Causeway Coast and Glens", "Belfast": "Belfast",
    "Armagh_City_Banbridge_and_Craigavon": "Armagh City, Banbridge and Craigavon",
    "Ards_and_North_Down": "Ards and North Down", "Antrim_and_Newtownabbey": "Antrim and Newtownabbey",
}
TABLES = [
    ("resurfacing_trunk", r"RESURFACING\s*\W\s*Trunk Road Network completed"),
    ("resurfacing_other", r"RESURFACING\s*\W\s*Remaining Road Network completed"),
    ("surface_dressing", r"SURFACE DRESSING completed"),
    ("micro_surfacing", r"SURFACE DRESSING \(micro surfacing\) completed"),
]
LOCS = {
    "resurfacing_trunk": r"RESURFACING\s*\W\s*Trunk Road Network locations",
    "resurfacing_other": r"RESURFACING\s*\W\s*Remaining Road Network locations",
    "surface_dressing": r"SURFACE DRESSING locations",
    "micro_surfacing": r"SURFACE DRESSING \(micro surfacing\) locations",
}
NUM = r"([\d,]+(?:\.\d+)?)"


def works_year(text):
    """Financial year of the COMPLETED works reported."""
    m = re.search(r"(?i)Completed Works\s*(20\d\d)\s*\W\s*(20\d\d|\d\d)", text)
    if m:
        y = int(m.group(1))
        return f"{y}/{(y + 1) % 100:02d}"
    m = re.search(r"(?i)works completed across the Council area during the year\s*(20\d\d)", text)
    if m:
        y = int(m.group(1))
        return f"{y}/{(y + 1) % 100:02d}"
    return None


def road_class(rn):
    rn = rn.upper()
    if rn.startswith("M"):
        return "M"
    if rn[:1] in "ABCU" and rn[1:2].isdigit():
        return rn[0]
    return "other"


totals, roads, log = [], [], []
seen = set()
for pdf in sorted({q.resolve() for q in IN.iterdir() if q.suffix.lower() == ".pdf"}):
    key = pdf.name.split("__")[0]
    council = COUNCIL_FROM_FILE.get(key)
    if council is None:
        log.append(f"| {pdf.name} | skipped (no council prefix; duplicate of an archive copy) | | |")
        continue
    try:
        text = "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(pdf).pages)
    except Exception as e:  # noqa: BLE001
        log.append(f"| {pdf.name} | unreadable: {e} | | |")
        continue
    text = text.replace("–", "-").replace("—", "-").replace("�", "-")
    wy = works_year(text)
    found = []
    # the completed tables appear twice (contents list and body); take the last occurrence
    for name, pat in TABLES:
        hits = list(re.finditer(pat, text, flags=re.I))
        if not hits:
            continue
        seg = text[hits[-1].end(): hits[-1].end() + 300]
        m = re.search(NUM + r"\s*(?:Km|kms?)\s*\W?\s*£?\s*" + NUM, seg, flags=re.I)
        if m:
            km = float(m.group(1).replace(",", ""))
            cost = float(m.group(2).replace(",", ""))
            if (council, wy, name) not in seen:
                totals.append({"council": council, "works_year": wy, "treatment": name, "km": km, "cost_gbp": cost,
                               "source_file": pdf.name, "method": "standard table"})
                seen.add((council, wy, name))
                found.append(name)
            # road list
            lp = LOCS[name]
            lh = list(re.finditer(lp, text, flags=re.I))
            if lh:
                start = lh[-1].end()
                nxt = re.search(r"TABLE \d+", text[start:])
                block = text[start: start + (nxt.start() if nxt else 3000)]
                for rn in re.findall(r"\b([MABCU]\d{1,4})\b", block):
                    roads.append({"council": council, "works_year": wy, "treatment": name, "road": rn,
                                  "road_class": road_class(rn)})
    if not found:
        # older layout: summary sentence for surface dressing
        m = re.search(r"(?i)during\s*(20\d\d)\s*-\s*(\d\d)\s*" + NUM + r"\s*kms?\s*of road were surface dressed", text)
        if m and (council, wy, "surface_dressing") not in seen:
            totals.append({"council": council, "works_year": wy, "treatment": "surface_dressing",
                           "km": float(m.group(3).replace(",", "")), "cost_gbp": None,
                           "source_file": pdf.name, "method": "summary sentence"})
            seen.add((council, wy, "surface_dressing"))
            found.append("surface_dressing (sentence)")
    log.append(f"| {pdf.name} | {council} | {wy} | {', '.join(found) if found else 'nothing parsed'} |")

tot = pd.DataFrame(totals)
rd = pd.DataFrame(roads)
tot.to_csv(OUT / "council_works_totals.csv", index=False)
rd.to_csv(OUT / "council_works_roads.csv", index=False)

md = ["# Parse log: DfI annual reports to councils", "", "| File | Council | Works year | Tables parsed |", "|---|---|---|---|"] + log
if len(tot):
    piv = tot.pivot_table(index=["works_year", "treatment"], values=["km", "cost_gbp"], aggfunc="sum")
    cnt = tot.groupby(["works_year", "treatment"])["council"].nunique().rename("councils")
    md += ["", "## Totals by works year (sum over councils parsed)", "", piv.join(cnt).round(1).to_markdown()]
    std = tot[tot["method"] == "standard table"].copy()
    std["gbp_per_km"] = std["cost_gbp"] / std["km"].where(std["km"] > 0)
    md += ["", "## Unit cost per km (standard tables)", "",
           std.groupby("treatment")["gbp_per_km"].describe().round(0).to_markdown()]
if len(rd):
    md += ["", "## Schemes by road class (count of listed roads)", "",
           pd.crosstab([rd["works_year"], rd["treatment"]], rd["road_class"]).to_markdown()]
(OUT / "council_works_parse_log.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
