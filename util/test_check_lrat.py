"""Reject invalid certificates as well as accepting a small RUP proof."""

from pathlib import Path
import tempfile
import unittest

from check_lrat import check


CNF = 'p cnf 2 3\n1 0\n-1 2 0\n-2 0\n'
PROOF = '4 2 0 1 2 0\n5 0 4 3 0\n'


class CertificateTests(unittest.TestCase):
    def run_check(self, cnf=CNF, proof=PROOF):
        with tempfile.TemporaryDirectory() as directory:
            source, certificate = (Path(directory) / n for n in ('in.cnf', 'in.lrat'))
            source.write_text(cnf)
            certificate.write_text(proof)
            return check(source, certificate)

    def test_valid(self):
        result = self.run_check()
        self.assertTrue(result['empty_clause_verified'])
        self.assertEqual(result['rup_additions_checked'], 2)

    def test_wrong_input(self):
        with self.assertRaises(AssertionError):
            self.run_check(cnf=CNF.replace('-2 0', '2 0'))

    def test_missing_empty_clause(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof=PROOF.splitlines()[0] + '\n')

    def test_nonunit_hint(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof='4 0 2 0\n')

    def test_satisfied_hint(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof='4 1 0 2 3 0\n')

    def test_missing_hint(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof=PROOF.replace('1 2 0', '99 2 0'))

    def test_deleted_hint(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof='3 d 1 0\n' + PROOF)

    def test_rat_is_rejected(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof=PROOF.replace('1 2 0', '-1 2 0'))

    def test_tautology_does_not_establish_unsat(self):
        with self.assertRaises(AssertionError):
            self.run_check(proof='4 1 -1 0 0\n')


if __name__ == '__main__':
    unittest.main()
