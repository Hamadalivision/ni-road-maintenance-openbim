"""
Paper Figures 6 and 8: Poor length by budget scenario, network Markov model (route km) and section model
(register carriageway km), in one consistent style. Bands (5-95%) only for the four budget levels;
the two allocation variants at GBP115.8m are dashed lines.
Run: uv run --with pandas --with matplotlib python fig_scenarios_paper.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

P = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
COL = {"S1b Stable 190": "#17becf", "S1 Stable 143": "#1f77b4", "S2 Historical 115.8": "#2ca02c",
       "S3 Constrained 87.3": "#d62728", "S4 Needs-based 115.8": "#ff7f0e", "S5 Optimised 115.8": "#9467bd"}
LAB = {"S1b Stable 190": "S1b £190m", "S1 Stable 143": "S1 £143m", "S2 Historical 115.8": "S2 £115.8m",
       "S3 Constrained 87.3": "S3 £87.3m", "S4 Needs-based 115.8": "S4 £115.8m needs-based",
       "S5 Optimised 115.8": "S5 £115.8m optimised"}
BANDS = ["S1b Stable 190", "S1 Stable 143", "S2 Historical 115.8", "S3 Constrained 87.3"]
YEARS = [f"{2025 + i}/{(26 + i) % 100:02d}" for i in range(15)]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False})


def draw(series, ylabel, title, out):
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    x = np.arange(15)
    for sc, (m, lo, hi) in series.items():
        dashed = sc not in BANDS
        if not dashed:
            ax.fill_between(x, lo, hi, color=COL[sc], alpha=0.10, lw=0)
        ax.plot(x, m, color=COL[sc], lw=1.6, ls="--" if dashed else "-", label=LAB[sc])
    ax.set_xticks(x[::2], [YEARS[i] for i in x[::2]], rotation=40, fontsize=7.5)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, None)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=9, loc="left")
    ax.legend(frameon=False, fontsize=7.5, loc="center left", bbox_to_anchor=(1.0, 0.5))
    fig.text(0.01, 0.01, "Lines: mean; bands: 5-95% for the four budget levels; dashed: allocation variants at £115.8m.",
             fontsize=6.5, color="#4a5568")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out, dpi=300)
    print("written", out)


# network Markov model: Poor share of A, B, C km -> route km
abc_km = pd.read_csv(P / "01_Data_Collection" / "outputs" / "network_length.csv").iloc[-1]["abc_km"]
s = pd.read_csv(P / "02_Markov_Model" / "outputs" / "scenario_results.csv")
s = s[(s.road_class == "network") & (s.state == "poor_share_pct")]
net = {sc: tuple(g.sort_values("year")[c].values / 100 * abc_km for c in ["mean", "p05", "p95"])
       for sc, g in s.groupby("scenario") if sc in COL}
draw({k: net[k] for k in COL}, "Poor length, A, B and C roads (route km)",
     "Network Markov model, 1,000 posterior draws", HERE / "fig_scenarios_network.png")

# section model: register carriageway km
t = pd.read_csv(P / "04_Treatment_Allocation" / "outputs" / "treatment_summary.csv")
sec = {sc: tuple(g.sort_values("year")[c].values for c in ["poor_km_classified_mean", "poor_km_p05", "poor_km_p95"])
       for sc, g in t.groupby("scenario")}
draw({k: sec[k] for k in COL}, "Poor length, A, B and C roads\n(register carriageway km)",
     "Section model, 50 realisations", HERE / "fig_scenarios_section.png")
