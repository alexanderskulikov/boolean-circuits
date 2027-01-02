"""Exact flow certificates and complete, differently encoded SUM columns."""

from copy import deepcopy
from fractions import Fraction
import unittest

from encoded_flow import (solve_exact,components,propose_policy,exact_flows,
                          make_certificate,validate,build_sum)
from encoded_layers import fallback_macro
from encoded_mixed import mixed_fallback
from test_encoded_mixed import preparation
from spec import spec
from verify import check_bdd


class StationaryFlowTests(unittest.TestCase):
    def test_exact_stationarity_of_a_nontrivial_closed_class(self):
        a,b,c=(0,),(1,),(2,)
        pc={a:0,b:0,c:0}
        policy={a:(b,b,a),b:(a,b,b),c:(c,c,c)}
        costs={policy[a]:4,policy[b]:1,policy[c]:8}
        flows=exact_flows(pc,costs,policy,2)
        self.assertEqual(flows[0],(Fraction(1),{policy[a]:Fraction(1,3),policy[b]:Fraction(2,3)}))
        self.assertEqual(flows[1],(Fraction(4),{policy[c]:Fraction(1)}))
        self.assertEqual(components({a:{b},b:{a,b},c:{c}}),[{a,b},{c}])
        self.assertEqual(solve_exact([[2,1],[1,-1]],[1,0]),[Fraction(1,3)]*2)

    def test_policy_is_a_proposal_whose_result_has_exact_balance(self):
        a,b=(0,),(1,);pc={a:0,b:1}
        costs={(a,a,a):8,(b,b,a):2,(a,b,b):2,(b,b,b):8}
        policy,_,metadata=propose_policy(pc,costs)
        flows=exact_flows(pc,costs,policy,2)
        self.assertEqual(flows[0][0],Fraction(4,3))
        self.assertFalse(metadata['numerical_optimality_claim'])

    def test_mixed_flows_with_padding_in_both_bases_and_token_ranges(self):
        for basis in ('b2','u2'):
            for a,b in [((0,1,1,2),(0,1,2,1)),((0,1,2,3),(0,2,3,1))]:
                q=max(a);preps={s:preparation(s,basis) for s in (a,b)}
                macros={(b,b,a):mixed_fallback(b,b,a,basis),
                        (a,b,b):mixed_fallback(a,b,b,basis)}
                rates={(b,b,a):Fraction(1,3),(a,b,b):Fraction(2,3)}
                cert=make_certificate(basis,q,preps,macros,rates)
                self.assertEqual(validate(cert)[-2],3)
                # The denominator and residues force intermediate zero
                # padding, both equal-input and unequal-input macros,
                # and a decoded terminal, including very small n.
                for n in list(range(1,25))+[31,47,63,64,127]:
                    c=build_sum(n,cert,force_flow=True)
                    self.assertTrue(check_bdd(c,spec('sum',n))[0],(basis,q,n))
                    self.assertTrue(basis!='u2' or c.is_aig())

    def test_invalid_frequencies_and_local_circuits_are_rejected(self):
        a=(0,1,2,1);preps={a:preparation(a,'b2')}
        cert=make_certificate('b2',2,preps,{(a,a,a):fallback_macro(a,'b2')},
                              {(a,a,a):Fraction(1)})
        self.assertEqual(validate(cert)[-1],Fraction(9,2))
        for mutation in ('rate','outputs','maximum','basis'):
            bad=deepcopy(cert)
            if mutation=='rate':bad['flows'][0]['rate']='2/3'
            elif mutation=='outputs':bad['flows'][0]['circuit']['outputs']=[0,0,0]
            elif mutation=='maximum':bad['maximum']=3
            else:bad['basis']='unknown'
            with self.assertRaises((AssertionError,KeyError)):validate(bad)


if __name__=='__main__':unittest.main()
