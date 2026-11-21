"""
Shared functions for Step 03 and later steps: widths, defect scores, and
assigning condition states to sections so that class km totals match a target.
"""
import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata

# ------------------------------------------------------------------ widths (m)
# Paved width per section record, (low, mid, high). Dual and motorway records are
# one carriageway each (the register lists each direction separately).
# Basis: DMRB CD 127 lane width 3.65 m, S2 single carriageway 7.3 m, hard shoulder 3.3 m.
# B and C single-carriageway widths are assumptions, tested over the low-high range.
WIDTH_BY_TYPE = {
    "MOTORWAY SECTION": (9.0, 10.6, 14.3),            # one direction: 2 lanes + HS (mid), 3 lanes + HS (high)
    "DUAL 2-LANE": (7.3, 7.3, 8.3),
    "DUAL 1-LANE": (3.65, 4.5, 5.5),
    "SLIP 1-LANE CARRIAGEWAY": (3.7, 4.5, 6.0),
    "SLIP 1-LANE CARRIAGEWAY WITH HARD SHOULDER": (6.5, 7.0, 8.0),
    "SLIP 2-LANE CARRIAGEWAY": (6.5, 7.3, 8.0),
    "SLIP 2-LANE CARRIAGEWAY WITH HARD SHOULDER": (9.8, 10.6, 11.5),
    "ROUNDABOUT (1-LANE)": (5.0, 6.0, 7.0),
    "ROUNDABOUT (2-LANE)": (7.3, 8.0, 9.0),
    "ROUNDABOUT (3-LANE)": (10.0, 11.0, 12.0),
    "SINGLE 1-LANE CARRIAGEWAY": (3.5, 4.0, 5.0),
    "SINGLE 2-LANE CARRIAGEWAY": (6.5, 7.3, 8.0),
    "WIDE SINGLE 2-LANE CARRIAGEWAY": (9.0, 10.0, 11.0),
    "WIDE SINGLE 3-LANE CARRIAGEWAY": (10.0, 11.0, 12.0),
    "ONEWAY 1-LANE CARRIAGEWAY": (3.65, 4.0, 5.0),
    "ONEWAY 2-LANE CARRIAGEWAY": (6.5, 7.3, 8.0),
}
WIDTH_SINGLE_BY_CLASS = {   # generic "Single Carriageway" records
    "A": (6.5, 7.3, 8.0),
    "B": (5.5, 6.5, 7.3),
    "C": (4.5, 5.5, 6.5),
    "M": (7.3, 7.3, 7.3),
}


def widths(df):
    """Return DataFrame with width_lo, width_mid, width_hi and width_rule."""
    out = []
    for cls, typ in zip(df["CLASS"], df["SECTION_TYPE_NAME"]):
        if typ in WIDTH_BY_TYPE:
            out.append((*WIDTH_BY_TYPE[typ], f"type:{typ}"))
        else:
            out.append((*WIDTH_SINGLE_BY_CLASS[cls], f"class single:{cls}"))
    return pd.DataFrame(out, columns=["width_lo", "width_mid", "width_hi", "width_rule"], index=df.index)


# --------------------------------------------------------- defect score (EB)
def eb_rate(counts, exposure, cls):
    """
    Empirical-Bayes (gamma-Poisson) defect rate per km-year, shrunk to the class mean.
    Short sections with few km-years borrow strength from their class.
    """
    counts, exposure = np.asarray(counts, float), np.asarray(exposure, float)
    out = np.zeros_like(counts)
    for c in np.unique(cls):
        m = cls == c
        n, e = counts[m], exposure[m]
        mu = n.sum() / e.sum()
        raw = n / e
        # method of moments for gamma prior variance (between-section variance of true rates)
        var_between = max(np.average((raw - mu) ** 2, weights=e) - mu * len(n) / e.sum(), 1e-9)
        k = mu ** 2 / var_between                     # prior shape
        beta = mu / var_between                       # prior rate (in km-years)
        out[m] = (n + k) / (e + beta)
    return out


# ------------------------------------------------------- condition assignment
def assign_states(length_km, score, shares, rho, rng, n_real=1):
    """
    Assign Good/Average/Poor (0/1/2) to sections of ONE class so that the km in each
    state matches `shares` (G, A, P), worst-first by a noisy latent condition.

    latent = rho * z(score) + sqrt(1 - rho^2) * noise   (Gaussian copula)
    rho = 1  -> pure defect-score ranking; rho = 0 -> random.
    Returns int array (n_real, n_sections).
    """
    L = np.asarray(length_km, float)
    z = norm.ppf((rankdata(score) - 0.5) / len(score))
    total = L.sum()
    cut_p = shares[2] * total
    cut_a = (shares[2] + shares[1]) * total
    out = np.zeros((n_real, len(L)), dtype=np.int8)
    for r in range(n_real):
        lat = rho * z + np.sqrt(max(1 - rho ** 2, 0)) * rng.standard_normal(len(L))
        order = np.argsort(-lat)                       # worst first
        cum = np.cumsum(L[order])
        mid = cum - L[order] / 2                       # section midpoint decides the band
        st = np.where(mid <= cut_p, 2, np.where(mid <= cut_a, 1, 0))
        out[r, order] = st
    return out
