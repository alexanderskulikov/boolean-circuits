"""Exact local decoder controls and all-n block insertion cases."""

import json
from pathlib import Path
import tempfile
import unittest

from exact import check_rows
from uniform_decoder_search import rows,seeded_decoder,seeded_bound,build_sort
from uniform_research import work
from uniform_sort import build_decoder,decoder_bound
from spec import spec
from verify import check_bdd
from xaig import XAIG


class DecoderBlockTests(unittest.TestCase):
    def test_seed_insertion_in_full_and_truncated_ranges(self):
        for width in (2,3):
            seed=build_decoder(2**width-1)
            self.assertTrue(check_rows(seed,rows(width)))
            for n in list(range(1,65))+[127,128]:
                c=XAIG(n.bit_length());c.outputs=seeded_decoder(c,c.inputs(),n,seed);c=c.cleanup()
                self.assertEqual(seeded_bound(n,width,seed.size()),decoder_bound(n))
                # Conditional arithmetic only; this does not assert that
                # a smaller seed circuit exists.
                self.assertEqual(seeded_bound(n,width,seed.size()-1),
                                 decoder_bound(n)-(n+1)//2**width)
                self.assertLessEqual(c.size(),seeded_bound(n,width,seed.size()))
                specification=[(tuple((v>>j)&1 for j in range(c.n)),tuple(int(v>=k) for k in range(1,n+1)))
                               for v in range(n+1)]
                self.assertTrue(check_rows(c,specification),n)
            for basis in ('b2','u2'):
                for n in (7,8,15,16,31,32):
                    self.assertTrue(check_bdd(build_sort(n,basis,seed),spec('sort',n))[0])

    def test_real_sat_worker_charges_full_block(self):
        task=dict(kind='sum_opt',decoder_search=True,width=2,basis='u2',gates=2,budget=5,
                  first_gate_pair=(0,1))
        with tempfile.TemporaryDirectory() as folder:
            work(task,Path(folder));result=json.loads((Path(folder)/'result.json').read_text())
        self.assertEqual(result['status'],'decoder_verified')
        self.assertEqual(result['saving'],0)
        self.assertEqual(result['decoder_coefficient'],'2')
        self.assertFalse(result['uniform_bound_beaten'])


if __name__=='__main__':unittest.main()
