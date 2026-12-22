"""Overlay cost and total cost of a simple-quantity run, averaged over its 50 realisations (not one representative run)."""
import pandas as pd
TYPES = ["dual", "motorway", "roundabout_slip", "single"]


def plan_costs(d):
    """-> (15-year overlay cost at simple quantities, scenario x road type; 15-year total cost by scenario), GBP."""
    s = pd.read_csv(d / "treatment_summary.csv").groupby("scenario")
    c = s[[f"overlay_gbp_{t}_mean" for t in TYPES]].sum(); c.columns = TYPES
    return c, s["cost_mean"].sum()


def gap(d, f):
    """Costing gap in %: extra money needed to deliver the simple plan when overlays need f times the simple quantity."""
    c, tot = plan_costs(d)
    return 100 * ((pd.Series(f).reindex(TYPES) - 1) * c).sum(axis=1) / tot
