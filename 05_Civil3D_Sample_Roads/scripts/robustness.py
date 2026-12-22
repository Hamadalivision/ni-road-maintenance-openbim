"""
Step 05 (Day 7): robustness of the regulating estimate to centreline position.

OpenStreetMap centrelines can sit 2-3 m from the true road centre. If cross-sections run onto
the verge, the fitted shape would show false cross-fall error and inflate regulating.
Test on the overlay samples (A and M):
  - shift the centreline sideways by -1.5 m and +1.5 m
  - analyse a narrower central strip (60% of the mid width)
Regulating is reported net of each case's own null-road floor, in mm of average extra thickness (m3 per m / width),
so the strips can be compared.
If verges drove the result, the shifted and narrow cases would differ strongly from the base.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
import geometry as G   # reuses functions; geometry.py's main block runs on import, so guard below

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "05_Civil3D_Sample_Roads" / "outputs"


def shifted(line, d):
    return line.parallel_offset(d, side="left", join_style=2) if d > 0 else \
        (line.parallel_offset(-d, side="right", join_style=2) if d < 0 else line)


s = pd.read_csv(OUT / "samples.csv")
qa = pd.read_csv(OUT / "centreline_qa.csv").set_index("sample_id")
cl = gpd.read_file(OUT / "centrelines.gpkg", layer="centrelines").to_crs(29902).set_index("sample_id")
rows = []
for _, r in s[s["CLASS"].isin(["A", "M"])].iterrows():
    sid = r["sample_id"]
    if qa.loc[sid, "use"].startswith("excluded") or r["type_group"] == "roundabout_slip":
        continue
    crowned = r["type_group"] == "single"
    with rasterio.open(G.C3D / sid / f"{sid}_dtm.tif") as ds:
        arr = ds.read(1).astype(float)
        for case, dshift, wfac in [("base", 0, 1.0), ("shift -1.5 m", -1.5, 1.0), ("shift +1.5 m", 1.5, 1.0),
                                   ("central 60% strip", 0, 0.6)]:
            line = shifted(cl.loc[sid, "geometry"], dshift)
            if line.geom_type != "LineString" or line.length < 50:
                continue
            w = r["width_mid"] * wfac
            res = G.run_one(line, w, crowned, ds, arr, type_group=r["type_group"], seed=int(sid[1:]))
            rows.append({"sample_id": sid, "type_group": r["type_group"], "case": case,
                         "regulating_mm": 1000 * max(0.0, res["regulating_m3_per_m"] - res["floor_m3_per_m"]) / w,
                         "crossfall_median_pct": res["crossfall_median_pct"], "resid_rms_cm": 100 * res["resid_rms_m"]})
d = pd.DataFrame(rows)
d.to_csv(OUT / "robustness_centreline.csv", index=False)
piv = d.pivot_table(index="sample_id", columns="case", values="regulating_mm")
summ = d.groupby("case")[["regulating_mm", "crossfall_median_pct", "resid_rms_cm"]].median()
rel = (piv.drop(columns="base").div(piv["base"], axis=0)).median()
md = ["# Robustness of regulating to centreline position (overlay samples, A and M)", "",
      "Regulating as average extra thickness (mm), net of the null-road floor. Base = OSM centreline, mid width.", "",
      summ.round(2).to_markdown(), "",
      "Median ratio to base, per sample:", "", rel.round(2).to_frame("ratio_to_base").to_markdown(), "",
      piv.round(1).to_markdown()]
(OUT / "robustness_summary.md").write_text("\n".join(md), encoding="utf8")
print("\n".join(md[:12]))
