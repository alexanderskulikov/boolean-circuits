"""Bounded-word decoder induction cases and complete sorting outputs."""

import unittest

from exact import check_rows
from spec import spec
from uniform_sort import build_decoder,decoder_bound,build_sort,sort_bound
from verify import check_bdd


class UniformSortTests(unittest.TestCase):
    def test_every_valid_word_in_full_and_truncated_ranges(self):
        for n in list(range(1,129))+[255,256,257,511,512]:
            c=build_decoder(n)
            rows=[(tuple((v>>j)&1 for j in range(c.n)),tuple(int(v>=k) for k in range(1,n+1)))
                  for v in range(n+1)]
            self.assertTrue(check_rows(c,rows),n)
            self.assertTrue(c.is_aig())
            self.assertLessEqual(c.size(),decoder_bound(n),n)

    def test_complete_sorting_with_both_summation_constructions(self):
        for basis in ('b2','u2'):
            for n in list(range(1,65))+[127,128]:
                c=build_sort(n,basis)
                self.assertEqual(len(c.outputs),n)
                self.assertTrue(check_bdd(c,spec('sort',n))[0],(basis,n))
                self.assertLessEqual(c.size(),sort_bound(n,basis),(basis,n))
                self.assertTrue(basis!='u2' or c.is_aig())


if __name__=='__main__':unittest.main()
