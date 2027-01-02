"""Run eSLIM and SAT improvement independently from the balanced SUM_127 U2 seed."""

from search import OUT, construct, save
from tools import circuit_improvement, eslim
from xaig import read_bench


def main():
    seed = save(construct("balanced"), "balanced_0")
    circuit = read_bench(str(OUT / seed))
    for method, optimize in (
        ("eslim", lambda c: eslim(c, "u2", T=90, seed=5, timeout=140)),
        ("ci", lambda c: circuit_improvement(c, "u2", T=60, timeout=100)),
    ):
        result = optimize(circuit)
        print(method, save(result, method) if result is not None else "no result", flush=True)


if __name__ == "__main__":
    main()
