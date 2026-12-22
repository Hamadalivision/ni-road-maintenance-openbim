"""Review v2 (M1): where does the common pool come from, and where does it go?
Runs a copy of allocate.py, unchanged except for counters added inside simulate(), with the calibrated parameters
(m = 1, alpha = 0.1, tau = 0.7) and writes 04_Treatment_Allocation/outputs/pool_audit/pool_audit.csv and .md.
The counters record, per scenario, class and year (mean over the 50 realisations):
  nominal       class budget (treatment budget x class share)
  left_fit      money left in a pot because the next section in worst-first order does not fit
  left_exhaust  money left because the class has no eligible section left in that pot
  random_unspent  money left in the random ("other priorities") pot, which is NOT pooled in the model
  pool_spent    pooled money spent on sections of this class
Run from this folder: uv run --with pandas --with numpy --with scipy --with matplotlib --with tabulate python pool_audit.py
"""
import os, re, sys, json
from pathlib import Path
from collections import defaultdict

HERE = Path(__file__).parent
src = (HERE / "allocate.py").read_text(encoding="utf-8")

def sub(old, new):
    global src
    assert src.count(old) == 1, old[:60]
    src = src.replace(old, new)

sub("    plan = []\n    for r in range(n_real):",
    "    plan = []\n    _sc = globals().get('CUR', 'calibration')\n    for r in range(n_real):")
# Poor pot
sub("""                pot = budgets[k] * (1.0 - alpha) * tau
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()""",
"""                pot = budgets[k] * (1.0 - alpha) * tau
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()
                DIAG[(_sc, k, 'nominal')] += budgets[k]
                DIAG[(_sc, k, 'left_exhaust' if len(ok) == len(idx) else 'left_fit')] += pot - cand_cost[ok].sum()""")
# Average pot
sub("""                pot = budgets[k] * alpha
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()""",
"""                pot = budgets[k] * alpha
                ok = idx[np.cumsum(cand_cost[idx]) <= pot]
                treated[ok] = True
                left += pot - cand_cost[ok].sum()
                DIAG[(_sc, k, 'left_exhaust' if len(ok) == len(idx) else 'left_fit')] += pot - cand_cost[ok].sum()""")
# random pot
sub("""                    ok = idx[np.cumsum(cost_poor[idx]) <= pot]
                    treated[ok] = True
                    other[ok] = True""",
"""                    ok = idx[np.cumsum(cost_poor[idx]) <= pot]
                    treated[ok] = True
                    other[ok] = True
                    DIAG[(_sc, k, 'random_unspent')] += pot - cost_poor[ok].sum()""")
# pool
sub("""            ok = idx[np.cumsum(cand_cost[idx]) <= left]
            treated[ok] = True
            rs = treated""",
"""            ok = idx[np.cumsum(cand_cost[idx]) <= left]
            treated[ok] = True
            for _k in range(len(CLASSES)):
                _o = ok[cls_idx[ok] == _k]
                DIAG[(_sc, _k, 'pool_spent')] += cand_cost[_o].sum()
                DIAG[(_sc, _k, 'pool_spent_poor')] += cand_cost[_o[s[_o] == 2]].sum()
            DIAG[(_sc, -1, 'pool_unspent')] += left - cand_cost[ok].sum()
            DIAG[(_sc, -1, 'runs')] += 1
            rs = treated""")
sub("for name, (b, alloc) in SCEN.items():\n", "for name, (b, alloc) in SCEN.items():\n    CUR = name\n")
src = "from collections import defaultdict\nDIAG = defaultdict(float)\n" + src
src += """
import json as _json
_rows = {}
for (sc, k, key), v in DIAG.items():
    if sc == 'calibration':
        continue
    _rows.setdefault(sc, {}).setdefault(k, {})[key] = v
_out = {sc: {str(k): d for k, d in v.items()} for sc, v in _rows.items()}
(OUT / 'pool_audit_raw.json').write_text(_json.dumps(_out, indent=1))
"""
out = HERE.parent / "outputs" / "pool_audit"
out.mkdir(parents=True, exist_ok=True)
os.environ.update(NIRM_OUT=str(out), NIRM_PARAMS="1.0,0.1,0.7", PYTHONIOENCODING="utf8", MPLBACKEND="Agg")
sys.argv = [str(HERE / "allocate.py")]
g = {"__name__": "__main__", "__file__": str(HERE / "allocate.py")}
try:
    exec(compile(src, str(HERE / "allocate_pool_audit"), "exec"), g)
except SystemExit:
    pass   # allocate.py exits after the projections in forced-parameter mode
_rows = {}
for (sc, k, key), v in g["DIAG"].items():
    if sc != "calibration":
        _rows.setdefault(sc, {}).setdefault(str(k), {})[key] = v
(out / "pool_audit_raw.json").write_text(json.dumps(_rows, indent=1))

import pandas as pd
raw = json.loads((out / "pool_audit_raw.json").read_text())
rows = []
for sc, d in raw.items():
    runs = d["-1"]["runs"]  # realisation-years
    for k, c in enumerate(["A", "B", "C"]):
        e = d.get(str(k), {})
        rows.append({"scenario": sc, "class": c, **{key: e.get(key, 0.0) / runs / 1e6 for key in
                     ["nominal", "left_fit", "left_exhaust", "random_unspent", "pool_spent", "pool_spent_poor"]}})
    rows.append({"scenario": sc, "class": "all (pool unspent)", "nominal": None, "pool_spent": d["-1"].get("pool_unspent", 0) / runs / 1e6})
t = pd.DataFrame(rows)
t.round(2).to_csv(out / "pool_audit.csv", index=False)
with open(out / "pool_audit.md", "w", encoding="utf-8") as f:
    f.write("# Common pool audit (GBP m per year, mean over 50 realisations and 15 years; calibrated m = 1, alpha = 0.1, tau = 0.7)\n\n")
    f.write(t.round(2).to_markdown(index=False))
print(t.round(2).to_string(index=False))
