"""Joint uncertainty of the geometry effect for S2 (GBP115.8m a year) at recorded planing practice.

Drawn together in every draw:
  samples    the 70 LiDAR samples, bootstrap within road type (no-planing and 40 mm factors of a sample stay together)
  practice   DfI's six yearly area shares, bootstrap of years weighted by area
  full depth share of the shape error left after full-depth planing: uniform from 0 to half (the cut = fill factor)
  kappa      share of the overlay cost that scales with asphalt: uniform 0.6-1
Costing gap: 5,000 draws (kappa applied). Extra Poor km: the section model (50 realisations) is run on N_RUN of these draws.
Not included: calibration of the section model, unit prices, budget share (tested one at a time in robustness.py), and LiDAR bias.
Outputs: outputs/joint_uncertainty.csv/.md. Run: uv run --with pandas --with numpy --with tabulate python joint_uncertainty.py
"""
from pathlib import Path
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import gap50
ROOT = Path(__file__).resolve().parents[2]
O = ROOT / "08_Comparison_Results" / "outputs"; ALLOC = ROOT / "04_Treatment_Allocation" / "scripts" / "allocate.py"
sys.path.insert(0, str(ROOT / "05_Civil3D_Sample_Roads" / "scripts"))
import practice_factor as PF
BAL = "factor | cut = fill (balanced)"; T = gap50.TYPES; S2 = "S2 Historical 115.8"; N, N_RUN = 5000, 60
rng = np.random.default_rng(20261222)
y = pd.read_csv(ROOT / "01_Data_Collection" / "dfi_schemes" / "dfi_planing_practice.csv"); y = y[~y["fy"].astype(str).str.contains("-")]
ar = y[[c for c in y.columns if c.endswith("(%)")][:3]].values / 100 * y[["area_1000m2"]].values
assert len(ar) == 6
k = ar[rng.integers(0, 6, (N, 6))].sum(1); sh = k / k.sum(1, keepdims=True)
u, kap = rng.uniform(0, 1, N), rng.uniform(.6, 1, N); f = {}
for t in T:
    x = PF.samples[PF.samples.type_group == t][[PF.NONE, PF.PART, BAL]].values
    m = np.median(x[rng.integers(0, len(x), (N, len(x)))], axis=1)
    f[t] = sh[:, 0] * m[:, 0] + sh[:, 1] * m[:, 1] + sh[:, 2] * (1 + u * (m[:, 2] - 1))
f = pd.DataFrame(f); c, tot = gap50.plan_costs(O / "simple")
gap = kap * 100 * ((f - 1) * c.loc[S2]).sum(axis=1) / tot[S2]
s0 = pd.read_csv(O / "simple" / "realisations.csv"); s0 = s0[s0.scenario == S2].set_index("realisation")["poor_km_2039_40"]


def run(i):
    with tempfile.TemporaryDirectory() as d:
        e = dict(os.environ, NIRM_PARAMS="1.0,0.1,0.7", NIRM_SCEN="S2", NIRM_GEOM_K=str(kap[i]), NIRM_OUT=d, PYTHONIOENCODING="utf8", MPLBACKEND="Agg",
                 NIRM_GEOM_FACTORS=",".join(f"{t}={f[t][i]:.8f}" for t in T))
        r = subprocess.run([sys.executable, str(ALLOC)], env=e, cwd=ALLOC.parent, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-1500:]
        g = pd.read_csv(Path(d) / "realisations.csv").set_index("realisation")["poor_km_2039_40"]
    return (g - s0).mean(), (g - s0).std() / np.sqrt(len(g))


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as ex: res = np.array(list(ex.map(run, range(N_RUN))))
    pd.DataFrame({**{t: f[t][:N_RUN] for t in T}, "kappa": kap[:N_RUN], "gap_pct": gap[:N_RUN], "extra_km": res[:, 0], "se": res[:, 1]}).round(4).to_csv(O / "joint_uncertainty.csv", index=False)
    q = lambda v: f"{np.mean(v):.2f} ({np.percentile(v, 5):.2f} to {np.percentile(v, 95):.2f})"
    m = (f"# Joint uncertainty, S2 at recorded planing practice\n\nMean (5th to 95th percentile).\n\n- Costing gap, {N} draws: {q(gap)} %, GBP {q(gap * tot[S2] / 1e8 / 15)}m a year\n"
         f"- Extra Poor km in 2039/40, {N_RUN} draws x 50 realisations: {q(res[:, 0])}; share of draws above zero {np.mean(res[:, 0] > 0):.0%}; mean simulation standard error {res[:, 1].mean():.2f} km\n")
    (O / "joint_uncertainty.md").write_text(m, encoding="utf8"); print(m)
