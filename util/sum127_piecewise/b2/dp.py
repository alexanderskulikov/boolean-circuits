"""Try fixed SUM_127 partitions and recompress columns with stored SUM blocks."""

from fractions import Fraction
import json
from math import ceil
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mdfa_bounds import sum_bound
from store import best_circuit
from tools import WORK
from xaig import XAIG, write_bench

OUT = Path(WORK) / "sum127_piecewise/b2"
PARTITIONS = ((27, 27, 27, 27, 19), (30, 30, 30, 30, 7), (31, 31, 31, 31, 3),
              (63, 63, 1), (27, 27, 27, 23, 23))


def construct(parts, blocks, rng):
    circuit = XAIG(127)
    inputs = circuit.inputs()
    columns = [[] for _ in range(7)]
    offset = 0
    for n in parts:
        group = inputs[offset:offset + n]
        bits = circuit.compose(blocks[n], group) if n > 1 else group
        offset += n
        for column, bit in zip(columns, bits):
            column.append(bit)
    for j in range(7):
        while len(columns[j]) > 1:
            allowed = [k for k in blocks if k <= len(columns[j])]
            if rng is None:
                k = min(allowed, key=lambda x: blocks[x].size() / max(1, x - x.bit_length()))
            else:
                k = rng.choice(allowed)
            out = circuit.compose(blocks[k], columns[j][:k])
            columns[j] = columns[j][k:] + [out[0]]
            for column, bit in zip(columns[j + 1:], out[1:]):
                column.append(bit)
    circuit.outputs = [column[0] if column else 0 for column in columns]
    return circuit.cleanup()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    blocks = {k: best_circuit("sum", "b2", k) for k in range(2, 64)}
    rng = random.Random(127)
    best = sum_bound(127)
    records = []
    for parts in PARTITIONS:
        for iteration in range(50):
            circuit = construct(parts, blocks, rng if iteration else None)
            name = "parts%s_i%d" % ("_".join(map(str, parts)), iteration)
            size = circuit.size()
            records.append(dict(name=name, size=size))
            if size < best:
                best = size
                write_bench(circuit, str(OUT / f"candidate_{name}_{best}.bench"))
                print("BEST", name, best, flush=True)
    # This applies only when each block is charged in full, with no sharing.
    ratio = min(Fraction(block.size(), k - k.bit_length())
                for k, block in blocks.items() if k >= 3)
    result = dict(attempts=records, min_cost_per_eliminated_wire=str(ratio),
                  additive_block_cost_lower_bound=ceil((127 - 7) * ratio))
    (OUT / "dp_results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
