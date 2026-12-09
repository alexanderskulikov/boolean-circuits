"""Legacy descriptive AICc fits to stored upper bounds.

These coefficients do not estimate the unknown optimal complexity reliably.
The current finite-size forecaster is in forecast.py, with nested backtests.

A straight least-squares line can be biased by logarithmic corrections in
constructions. A richer fit still describes stored upper bounds rather
than proving anything about optimal complexities. Here we fit every model

    size(n) = a*n + d + [log term] + [c*popcount(n)] + [residue terms]

with log term in {none, m = ceil(log2(n+1)), log2(n), sqrt(n)} and residue
terms in {none, n mod 2, n mod 3, n mod 4, n mod 2 and 3} (indicator
variables), on n >= NMIN, and pick the model with the smallest AICc.

The estimate is marked uncertain when the data cannot tell which lower-order
term is right: for each log term take its best model; if one whose AICc is
within DELTA of the best gives a coefficient that differs by more than TOL,
the estimate is uncertain, and `low`, `high` give the range of these
coefficients.  (Comparing with the slope of a line through large n only does
not work: that slope has the same log bias, e.g. 6.73 for SUM over U2,
whose sizes are exactly 7n - 4m - 3 popcount(n).)
"""

import math

import numpy as np

NMIN = 8
DELTA = 10.0
TOL = 0.1

LOGS = {
    None: None,
    'm': lambda n: math.ceil(math.log2(n + 1)),
    'log2(n)': lambda n: math.log2(n),
    'sqrt(n)': lambda n: math.sqrt(n),
}
PERIODS = [(), (2,), (3,), (4,), (2, 3)]
MODELS = [(lg, pop, per) for lg in LOGS for pop in (False, True) for per in PERIODS]


def popcount(n):
    return bin(n).count('1')


def features(n, model):
    lg, pop, per = model
    row = [n, 1.0]
    if lg:
        row.append(LOGS[lg](n))
    if pop:
        row.append(popcount(n))
    for q in per:
        row += [1.0 if n % q == r else 0.0 for r in range(1, q)]
    return row


def model_name(model):
    lg, pop, per = model
    terms = ['n', '1']
    if lg:
        terms.append(lg)
    if pop:
        terms.append('popcount(n)')
    terms += ['n mod %d' % q for q in per]
    return ', '.join(terms)


def fit(ns, ys, model):
    X = np.array([features(n, model) for n in ns], dtype=float)
    c, *_ = np.linalg.lstsq(X, np.array(ys, dtype=float), rcond=None)
    return c


def aicc(ns, ys, model):
    c = fit(ns, ys, model)
    r = np.array(ys, dtype=float) - np.array([np.dot(c, features(n, model)) for n in ns])
    N, k = len(ns), len(c) + 1
    rss = max(float(r @ r), 1e-9)
    return N * math.log(rss / N) + 2 * k + 2 * k * (k + 1) / (N - k - 1), c


def estimate(points):
    """points: list of (n, size).  Returns a dict with the estimate, or None."""
    pts = sorted((n, s) for n, s in points if n >= NMIN)
    if len(pts) < 12:
        return None
    ns, ys = [p[0] for p in pts], [p[1] for p in pts]
    scored = [(aicc(ns, ys, m), m) for m in MODELS]
    (best_aic, c), model = min(scored, key=lambda t: t[0][0])
    a = float(c[0])
    per_log = {}
    for (score, cc), m in sorted(scored, key=lambda t: t[0][0]):
        per_log.setdefault(m[0], (score, float(cc[0])))
    alts = [x for score, x in per_log.values() if score - best_aic < DELTA]
    return {
        'a': a,
        'model': model_name(model),
        'low': min(alts),
        'high': max(alts),
        'uncertain': max(abs(x - a) for x in alts) > TOL,
        'fitted': [(n, float(np.dot(c, features(n, model)))) for n in ns],
    }
