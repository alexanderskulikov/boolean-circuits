"""Try eSLIM, local SAT improvement and ABC on the MDFA baseline."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "util"))
from tools import WORK, abc_b2, circuit_improvement, eslim
from xaig import read_bench, write_bench

OUT = Path(WORK) / "sum127_piecewise/b2"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    circuit = read_bench(str(ROOT / "sum/sum_b2_n127_size543.bench"))
    records = []
    for name, optimize in (
        ("eslim", lambda c: eslim(c, "b2", T=120, seed=127, timeout=160)),
        ("ci", lambda c: circuit_improvement(c, "b2", T=120, timeout=160)),
        ("abc", lambda c: abc_b2(c, "dc2", timeout=40)),
    ):
        result = optimize(circuit)
        size = result.size() if result is not None else None
        record = dict(tool=name, before=circuit.size(), after=size)
        records.append(record)
        print(record, flush=True)
        if result is not None:
            write_bench(result, str(OUT / f"polish_{name}_{size}.bench"))
            if size < circuit.size():
                circuit = result
        (OUT / "polish_results.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
