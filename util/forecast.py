"""Forecast stored upper bounds, not unknown minimum circuit complexities.

Select a finite-size model by expanding-window validation: train through
23,31,... and predict the following eight sizes.  Include the original AICc
models and slopes suggested by constructions.  Evaluate the whole selection
procedure on outer held-out blocks 24..31, 32..47 and 48..63.  The first
block uses AICc because it has no sufficiently long inner validation block.
No held-out value participates in model selection or fitting for its fold.

Alternative predictions are a sensitivity range, not a confidence interval.
Even an exact fit to stored upper bounds does not establish optimality.
"""

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
import math

import numpy as np

import asymptotics as legacy


# Candidate slopes for finite fits.  These are not assertions about C(f).
# 3 for EXACT2 and 4 for EXACT3/U2 are now constructive upper coefficients
# (uniform_bounds.md); none of these candidates asserts an optimal coefficient.
SLOPES = {
    'majority': {'b2': [4.5], 'u2': [7]},
    'sum': {'b2': [4.5], 'u2': [7]},
    'sort': {'b2': [6.5], 'u2': [9]},
    'mod3': {'b2': [3], 'u2': [5.5]},
    'mod4': {'b2': [2.5], 'u2': [5]},
    'threshold2': {'b2': [2], 'u2': [2]},
    'threshold3': {'b2': [3], 'u2': [3]},
    'threshold4': {'b2': [3.5], 'u2': [4, 4.5]},
    'exact2': {'b2': [3, 3.5], 'u2': [3, 4.5]},
    'exact3': {'b2': [3.5], 'u2': [4, 4.5]},
    'aox': {'b2': [2.5], 'u2': [4]},
}
INNER_CUTS = (23, 31, 39, 47, 55)
OUTER_FOLDS = ((23, 31), (31, 47), (47, 63))
SENSITIVITY_DELTA = 0.25  # gates of validation MAE, not a significance cutoff


@dataclass(frozen=True)
class Model:
    slope: object = None
    terms: tuple = ()
    pop: bool = False
    periods: tuple = ()

    def features(self, n):
        row = [] if self.slope is not None else [float(n)]
        row.append(1.)
        values = {'m': n.bit_length(), 'log2(n)': math.log2(n),
                  'sqrt(n)': math.sqrt(n), 'cbrt(n)': n ** (1 / 3)}
        row += [values[t] for t in self.terms]
        if self.pop:
            row.append(n.bit_count())
        for q in self.periods:
            row += [float(n % q == r) for r in range(1, q)]
        return row

    def name(self):
        terms = ['n', '1'] + list(self.terms)
        if self.pop:
            terms.append('popcount(n)')
        terms += ['n mod %d' % q for q in self.periods]
        name = ', '.join(terms)
        return name if self.slope is None else name + ' (a fixed at %g)' % self.slope

    def coefficient_terms(self, coefficients):
        """Explicit coefficients in the same order as features(), for labels."""
        values = iter(coefficients)
        terms = [{'feature': 'n', 'coefficient': float(
            next(values) if self.slope is None else self.slope)},
                 {'feature': '1', 'coefficient': float(next(values))}]
        for feature in self.terms + (('popcount(n)',) if self.pop else ()):
            terms.append({'feature': feature, 'coefficient': float(next(values))})
        for q in self.periods:
            for r in range(1, q):
                terms.append({'feature': 'residue', 'modulus': q, 'remainder': r,
                              'coefficient': float(next(values))})
        return terms


def candidates(fname, basis):
    terms = [(), ('m',), ('log2(n)',), ('sqrt(n)',), ('sqrt(n)', 'cbrt(n)')]
    return [Model(s, t, p, per) for s in [None] + SLOPES[fname][basis]
            for t in terms for p in (False, True) for per in legacy.PERIODS]


def fit(points, model):
    x = np.array([model.features(n) for n, _ in points])
    if len(points) < x.shape[1] + 2:
        return None
    y = np.array([y - (model.slope or 0) * n for n, y in points])
    c, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    # A model containing m and an intercept cannot identify their separate
    # effects on a training range contained in a single dyadic interval.
    return c if rank == x.shape[1] else None


def predict(model, coefficients, n):
    return float(np.dot(coefficients, model.features(n)) + (model.slope or 0) * n)


def legacy_selection(points):
    ns, ys = zip(*points)
    scores = []
    for lg, pop, per in legacy.MODELS:
        m = Model(None, (lg,) if lg else (), pop, per)
        c = fit(points, m)
        if c is None or len(points) <= len(c) + 2:
            continue
        score, _ = legacy.aicc(ns, ys, (lg, pop, per))
        scores.append((score, m, c))
    _, model, c = min(scores, key=lambda a: a[0])
    return model, c


@lru_cache(maxsize=256)
def select(points, fname, basis):
    folds = []
    for cut in INNER_CUTS:
        train = tuple(p for p in points if p[0] <= cut)
        test = tuple(p for p in points if cut < p[0] <= cut + 8)
        if len(train) >= 16 and len(test) == 8:
            folds.append((train, test))
    if not folds:
        model, c = legacy_selection(points)
        return [(None, model, c)]
    scored = []
    for model in candidates(fname, basis):
        c = fit(points, model)
        if c is None:
            continue
        errors = []
        for train, test in folds:
            cc = fit(train, model)
            if cc is None:
                break
            errors.extend(abs(predict(model, cc, n) - y) for n, y in test)
        else:
            scored.append((float(np.mean(errors)), model, c))
    scored.sort(key=lambda t: (round(t[0], 8), len(t[2]), t[1].name()))
    return scored


def backtest(points, fname, basis):
    folds = []
    for cut, end in OUTER_FOLDS:
        train = tuple(p for p in points if p[0] <= cut)
        test = tuple(p for p in points if cut < p[0] <= end)
        if len(test) != end - cut or len(train) < 16:
            continue
        _, model, c = select(train, fname, basis)[0]
        baseline, bc = legacy_selection(train)
        folds.append({'train_through': cut, 'test_through': end,
                      'model': model.name(),
                      'predictions': [{'n': n, 'actual': y,
                                       'prediction': predict(model, c, n),
                                       'aicc_prediction': predict(baseline, bc, n)}
                                      for n, y in test]})
    return folds


def estimate(points, fname, basis):
    points = tuple(sorted((n, y) for n, y in points if n >= legacy.NMIN))
    if len(points) < 16:
        return None
    scored = select(points, fname, basis)
    score, model, c = scored[0]
    # Keep every competitive model, rather than only one per log-term type.
    # Exact fits get a tighter tolerance to distinguish exact formulas.
    delta = 1e-8 if score is not None and score < 1e-8 else SENSITIVITY_DELTA
    alts = [(m, cc) for s, m, cc in scored
            if score is None or s <= score + delta]
    forecasts = {}
    for n in (64, 80, 96):
        values = [predict(m, cc, n) for m, cc in alts]
        forecasts[str(n)] = {'size': predict(model, c, n),
                             'low': min(values), 'high': max(values)}
    a = float(model.slope if model.slope is not None else c[0])
    slopes = [float(m.slope if m.slope is not None else cc[0]) for m, cc in alts]
    fitted = [(n, predict(model, c, n)) for n, _ in points]
    exact = max(abs(y - yy) for (_, y), (_, yy) in zip(points, fitted)) < 1e-7
    rational = None
    if exact:
        rounded = [float(Fraction(float(x)).limit_denominator(48)) for x in c]
        if all(abs(predict(model, rounded, n) - y) < 1e-7 for n, y in points):
            rational = {'slope': str(Fraction(a).limit_denominator(48)),
                        'coefficients': [str(Fraction(float(x)).limit_denominator(48)) for x in c],
                        'model': model.name(), 'valid_on_observed_range': [points[0][0], points[-1][0]],
                        'claim': 'exact identity for stored sizes on the observed range; not optimality'}
    folds = backtest(points, fname, basis)
    rows = [r for f in folds for r in f['predictions']]
    err = [abs(r['prediction'] - r['actual']) for r in rows]
    old_err = [abs(r['aicc_prediction'] - r['actual']) for r in rows]
    return {'a': a, 'model': model.name(), 'formula_terms': model.coefficient_terms(c),
            'low': min(slopes), 'high': max(slopes),
            'uncertain': max(slopes) - min(slopes) > legacy.TOL,
            'coefficient_meaning': 'descriptive trend of stored upper bounds; not a complexity prediction',
            'fitted': fitted, 'forecasts': forecasts, 'validation_mae': score,
            'backtest_mae': float(np.mean(err)) if err else None,
            'aicc_backtest_mae': float(np.mean(old_err)) if old_err else None,
            'backtest_count': len(rows), 'backtest_folds': folds,
            'observed_exact_formula': rational}
