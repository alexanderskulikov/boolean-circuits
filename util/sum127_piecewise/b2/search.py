"""Search zero-padded input arrangements for the SUM_127 MDFA construction."""

import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mdfa_bounds import high_sum
from tools import WORK
from xaig import XAIG, write_bench

OUT = Path(WORK) / "sum127_piecewise/b2"


def candidates():
    rng = random.Random(127)
    circuit = XAIG(127)
    circuit.outputs = high_sum(circuit, circuit.inputs())
    yield "mdfa", circuit.cleanup()
    for n in (128, 129, 130, 131, 135, 143, 159, 191, 255):
        for iteration in range(300):
            if iteration == 0:
                positions = set(range(127))
            elif iteration == 1:
                positions = set(range(n - 127, n))
            else:
                positions = set(rng.sample(range(n), 127))
            circuit = XAIG(127)
            inputs = iter(circuit.inputs())
            wires = [next(inputs) if i in positions else 0 for i in range(n)]
            circuit.outputs = high_sum(circuit, wires)[:7]
            yield f"pad{n}_{iteration}", circuit.cleanup()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    best = float("inf")
    for name, circuit in candidates():
        size = circuit.size()
        records.append(dict(name=name, size=size))
        if size < best:
            best = size
            write_bench(circuit, str(OUT / f"candidate_{name}_{size}.bench"))
            print("BEST", name, best, flush=True)
    (OUT / "search_results.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
