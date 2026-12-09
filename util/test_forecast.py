"""Behavioral checks for extrapolation, leakage and identifiable models."""

import unittest

from forecast import Model, backtest, estimate, fit, legacy_selection, predict, select


class ForecastTests(unittest.TestCase):
    def test_exact_adder_cost_extrapolates_across_dyadic_boundary(self):
        def cost(n):
            return 7 * n - 4 * n.bit_length() - 3 * n.bit_count()
        e = estimate([(n, cost(n)) for n in range(8, 48)], 'sum', 'u2')
        for n in [64, 80, 96]:
            self.assertAlmostEqual(e['forecasts'][str(n)]['size'], cost(n))
        self.assertAlmostEqual(e['backtest_mae'], 0)
        self.assertIsNotNone(e['observed_exact_formula'])

    def test_outer_holdout_does_not_change_its_predictions(self):
        points = [(n, 3 * n - 5 - (n % 3 == 0)) for n in range(8, 64)]
        changed = [(n, y + (10000 if n >= 48 else 0)) for n, y in points]
        a = backtest(points, 'mod3', 'b2')[-1]
        b = backtest(changed, 'mod3', 'b2')[-1]
        self.assertEqual(a['train_through'], 47)
        self.assertEqual([r['prediction'] for r in a['predictions']],
                         [r['prediction'] for r in b['predictions']])
        self.assertNotEqual(a['predictions'][0]['actual'], b['predictions'][0]['actual'])

    def test_cold_start_uses_aicc(self):
        points = tuple((n, 5 * n - 8 - n % 2) for n in range(8, 24))
        score, m, c = select(points, 'mod4', 'u2')[0]
        bm, bc = legacy_selection(points)
        self.assertIsNone(score)
        self.assertEqual(m, bm)
        self.assertAlmostEqual(predict(m, c, 32), predict(bm, bc, 32))

    def test_does_not_fit_unidentifiable_log_step(self):
        points = [(n, 3 * n) for n in range(8, 16)]
        self.assertIsNone(fit(points, Model(None, ('m',))))
        self.assertIsNotNone(fit(points, Model()))


if __name__ == '__main__':
    unittest.main()
