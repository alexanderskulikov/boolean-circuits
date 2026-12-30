"""Reproduce the selected piecewise-residual SUM_127 circuits in both bases.

Run from the repository root with .venv/bin/python. See report.md for the
domain partition, accounting, alternatives searched, and exact validation.
"""

import argparse
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
UTIL = HERE.parent
REPO = UTIL.parent
sys.path.insert(0, str(UTIL))

from mdfa_bounds import build_sum as build_b2  # noqa: E402
from partial_sum import full_adder  # noqa: E402
from xaig import XAIG, write_bench  # noqa: E402
from validate import binary_depth  # noqa: E402


def build_u2(n=127):
    """Split 2^k-1 inputs into two equal odd blocks and one residual bit.

    A shared ripple reconstructor adds both block counts and the residual.
    Each full adder partitions its local weight T as T=2q+p, with p the
    parity selector/residual and q the pivot carried to the next position.
    """
    assert n > 0 and n & (n + 1) == 0
    circuit = XAIG(n)

    def recurse(inputs):
        if len(inputs) == 1:
            return inputs
        half = (len(inputs) - 1) // 2
        left = recurse(inputs[:half])
        right = recurse(inputs[half:2 * half])
        carry = inputs[-1]
        outputs = []
        for a, b in zip(left, right):
            low, carry = full_adder(circuit, a, b, carry)
            outputs.append(low)
        return outputs + [carry]

    circuit.outputs = recurse(circuit.inputs())
    return circuit.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=REPO / "sum")
    parser.add_argument("--skill-copies", type=Path,
                        default=REPO / "work/piecewise-residual-circuit-synthesis")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    args.skill_copies.mkdir(parents=True, exist_ok=True)
    for basis, circuit in (("b2", build_b2(127)), ("u2", build_u2())):
        size = circuit.size()
        depth = binary_depth(circuit)
        construction = ("Encoded MDFA/Stockmeyer columns" if basis == "b2"
                        else "Recursive 63+63+1 split and shared full-adder reconstructor")
        comments = [
            "SUM_127, basis %s, %d binary gates; NOT/BUFF are free" % (basis.upper(), size),
            "piecewise-residual-circuit-synthesis; " + construction,
            "local partition T = 2*q + p; pivot q, parity residual p; shared reconstruction",
            "outputs s0,...,s6 are the exact sum, least significant bit first",
            "binary depth %d; validation: util/sum127_piecewise/validate.py" % depth,
            "smallest found in the documented search; global optimality is not claimed",
        ]
        path = args.out / ("sum_%s_n127_size%d.bench" % (basis, size))
        write_bench(circuit, str(path), comments=comments,
                    output_names=["s%d" % bit for bit in range(7)])
        unique_id = basis + "_sum127_" + hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        skill_path = args.skill_copies / (
            "piecewise-residual-circuit-synthesis_%s_%d_%d.bench" % (unique_id, depth, size))
        skill_path.write_bytes(path.read_bytes())
        print("%s: %d gates, depth %d" % (path, size, depth))
        print("skill artifact: %s" % skill_path)


if __name__ == "__main__":
    main()
