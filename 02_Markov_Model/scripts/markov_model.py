"""
Funding-dependent three-state Markov chain for road condition (Step 02).

States per road class j: Good (G), Average (A), Poor (P), as shares of class length.

Each year the share vector x_t = [G, A, P] moves by a transition matrix T(f_t):

            to G          to A              to P
  from G  [ 1 - d1        d1                0     ]
  from A  [ rA(f)         1 - d2 - rA(f)    d2    ]
  from P  [ rP(f)         0                 1 - rP(f) ]

  d1      = annual probability Good deteriorates to Average   (no treatment)
  d2      = annual probability Average deteriorates to Poor   (no treatment)
  rA(f)   = a * f   probability an Average section is treated back to Good
  rP(f)   = b * f   probability a Poor section is treated back to Good
  f       = funding ratio = structural maintenance spend / reference spend

So deterioration is fixed by the asset, and renewal scales with money. This is a
non-homogeneous Markov chain: the matrix changes every year with the budget.

x_{t+1} = x_t @ T(f_{t+1})   (spend during year t+1 drives the change to year t+1)
"""
import numpy as np

# A, B, C only: DfI publishes no Good/Average/Poor condition for motorways (residual life only)
CLASSES = ["A", "B", "C"]
PARAMS = ["d1", "d2", "a", "b"]


def transition_matrix(theta, f):
    d1, d2, a, b = theta
    rA = min(max(a * f, 0.0), max(1.0 - d2, 0.0))
    rP = min(max(b * f, 0.0), 1.0)
    return np.array([
        [1.0 - d1, d1, 0.0],
        [rA, 1.0 - d2 - rA, d2],
        [rP, 0.0, 1.0 - rP],
    ])


def step(x, theta, f):
    return x @ transition_matrix(theta, f)


def simulate(x0, theta, f_path):
    """Return array (len(f_path)+1, 3): x0 then one row per year."""
    out = [np.asarray(x0, float)]
    for f in f_path:
        out.append(step(out[-1], theta, f))
    return np.vstack(out)


def stationary(theta, f):
    """Long-run condition shares if funding ratio f were held forever."""
    T = transition_matrix(theta, f)
    w, v = np.linalg.eig(T.T)
    s = np.real(v[:, np.argmin(np.abs(w - 1.0))])
    return s / s.sum()


def funding_to_hold(theta, x_now, target="P", lo=0.0, hi=5.0, tol=1e-6):
    """Funding ratio whose long-run Poor (or Good) share equals today's share."""
    idx = {"G": 0, "P": 2}[target]
    goal = x_now[idx]

    def gap(f):
        s = stationary(theta, f)[idx]
        return (s - goal) if target == "P" else (goal - s)

    if gap(hi) > 0:
        return np.nan  # cannot hold even at hi
    if gap(lo) < 0:
        return lo
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)
