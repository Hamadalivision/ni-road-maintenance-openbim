"""
Step 05, part B4: was a sample road resurfaced after its LiDAR survey?

The LiDAR DTMs date from 2009 (Ballymena), 2012 (Lurgan) and 2017 (Lough Neagh SW). If DfI resurfaced
a sample road later, today's surface may differ from the one measured. DfI's annual reports to councils
(2019/20-2025/26, inputs/dfi_council_reports) list resurfacing and surface dressing locations by road
number and name. Each sample is searched for: a list row starting with its road number AND containing a token of its name,
in a resurfacing or surface dressing section.

Limits: reports before 2019/20 are not in the archive set, so works between the survey year and 2019 are
unknown; listed locations may cover only part of a section.

Output: ../outputs/lidar_age_check.csv and lidar_age_check.md
"""
from pathlib import Path
import re
import logging
import pandas as pd
from pypdf import PdfReader

logging.disable(logging.WARNING)
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"
REP = ROOT / "01_Data_Collection" / "inputs" / "dfi_council_reports"

s = pd.read_csv(OUT / "samples.csv")
qa = pd.read_csv(OUT / "centreline_qa.csv").set_index("sample_id")


def report_year(fname, text):
    m = re.search(r"Completed Works\s*(20\d\d)\s*[-–]\s*(20\d\d)", text)
    if m:
        return f"{m.group(1)}/{m.group(2)[2:]}"
    m = re.search(r"(20\d\d)[-/](\d\d)", fname)
    return f"{m.group(1)}/{m.group(2)}" if m else None


lines = []
for f in sorted(REP.glob("*")):
    if f.suffix.lower() != ".pdf":
        continue
    try:
        text = "\n".join((p.extract_text() or "") for p in PdfReader(f).pages)
    except Exception:
        continue
    yr = report_year(f.name, text)
    section = ""
    for ln in text.splitlines():
        u = ln.upper()
        if "RESURFACING" in u or "SURFACE DRESSING" in u or "MICRO" in u:
            section = "surface dressing" if "DRESSING" in u or "MICRO" in u else "resurfacing"
            if "PLANNED" in u or "PROGRAMME" in u:
                section += " (planned)"
        if "COMPLETED" in u and section:
            section = section.replace(" (planned)", "")
        lines.append({"file": f.name, "works_year": yr, "section": section, "line": u})
L = pd.DataFrame(lines)
L = L[L["section"] != ""]


def tokens(section_name):
    nm = section_name.split(" ", 1)[1].split(":")[0]
    nm = re.sub(r"\d+$", "", nm.strip())
    return [t for t in re.findall(r"[A-Z]{4,}", nm) if t not in {"ROAD", "STREET", "LINK", "DUAL", "BYPASS", "ROUNDABOUT", "SLIP", "JUNCTION"}]


rows = []
for _, r in s.iterrows():
    rn = re.match(r"([MABC])0*(\d+)", str(r["road_number"]))
    if not rn:
        continue
    ref = f"{rn.group(1)}{rn.group(2)}"
    toks = tokens(r["SECTION_NAME"])
    pat = re.compile(rf"^\s*(BR\d+,\s*)?{ref}\b")        # list rows start with the road number
    hit = L[L["line"].str.contains(pat) & L["line"].apply(lambda x: any(t in x for t in toks))]   # no tokens -> no match
    done = hit[~hit["section"].str.contains("planned")]
    after = done[done["works_year"].fillna("0000").str[:4].astype(int) >= int(r["survey_year"])]
    rows.append({"sample_id": r["sample_id"], "road": ref, "name_tokens": " ".join(toks), "lidar_year": int(r["survey_year"]),
                 "use": qa.loc[r["sample_id"], "use"] if r["sample_id"] in qa.index else "",
                 "listed_works_after_lidar": len(after.drop_duplicates(["works_year", "section"])),
                 "works": "; ".join(sorted(set(after["works_year"].fillna("?") + " " + after["section"]))),
                 "example_line": after["line"].iloc[0][:90] if len(after) else ""})
res = pd.DataFrame(rows)
res.to_csv(OUT / "lidar_age_check.csv", index=False)
n = (res["listed_works_after_lidar"] > 0).sum()
md = ["# LiDAR age check (part B4)", "",
      f"Samples whose road and name appear in a DfI completed resurfacing or surface dressing list from "
      f"{L['works_year'].dropna().min()} to {L['works_year'].dropna().max()}: {n} of {len(res)}.", "",
      "A match means works on the same road and name, which may cover only part of the section. Works between the LiDAR "
      "survey and 2019/20 cannot be checked (older reports not available).", "",
      res[res["listed_works_after_lidar"] > 0].to_markdown(index=False)]
(OUT / "lidar_age_check.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md))
