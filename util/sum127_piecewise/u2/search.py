"""Generate SUM_127 U2 topologies and try ABC optimizations on each."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import heapq
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from abc_recipes import depth
from partial_sum import full_adder, half_adder
from tools import WORK, abc_u2
from xaig import XAIG, write_bench

OUT = Path(WORK) / "sum127_piecewise/u2"


def add(circuit, a, b, d, style):
    if style == 0:
        return full_adder(circuit, a, b, d)
    if style == 1:
        # Dualize all three inputs, with complemented parity/carry outputs.
        low, high = full_adder(circuit, a ^ 1, b ^ 1, d ^ 1)
        return low ^ 1, high ^ 1
    if style == 2:
        # Use the first pair's OR instead of its AND to form the carry.
        parity, _ = half_adder(circuit, a, b)
        low, _ = half_adder(circuit, parity, d)
        high = circuit.AND(circuit.OR(a, b), circuit.OR(parity ^ 1, d))
        return low, high
    raise ValueError(style)


def construct(mode="balanced", seed=0, style=0, permutation=None):
    circuit = XAIG(127)
    rng = random.Random(seed)
    current = circuit.inputs()
    levels = [0] * len(circuit.nodes)
    outputs = []
    for _ in range(7):
        carries = []
        if mode == "balanced":
            heap = [(levels[x >> 1], i, x) for i, x in enumerate(current)]
            heapq.heapify(heap)
            uid = len(current)
            while len(heap) >= 3:
                args = [heapq.heappop(heap)[2] for _ in range(3)]
                if permutation is None:
                    rng.shuffle(args)
                else:
                    args = [args[i] for i in permutation]
                low, high = add(circuit, *args, style)
                for _, a, b in circuit.nodes[len(levels):]:
                    levels.append(1 + max(levels[a >> 1], levels[b >> 1]))
                heapq.heappush(heap, (levels[low >> 1], uid, low))
                uid += 1
                carries.append(high)
            current = [x[2] for x in heap]
        elif mode in ("random", "chain"):
            while len(current) >= 3:
                if mode == "random":
                    rng.shuffle(current)
                args = current[-3:]
                del current[-3:]
                rng.shuffle(args)
                low, high = add(circuit, *args, style)
                current.append(low)
                carries.append(high)
        else:
            raise ValueError(mode)
        assert len(current) == 1
        outputs.append(current[0])
        current = carries
    circuit.outputs = outputs
    circuit.output_names = [f"s{j}" for j in range(7)]
    return circuit.cleanup()


def save(circuit, label):
    OUT.mkdir(parents=True, exist_ok=True)
    name = f"sum_u2_n127_size{circuit.size()}_depth{depth(circuit)}_{label}.bench"
    write_bench(circuit, str(OUT / name), output_names=[f"s{j}" for j in range(7)])
    return name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-abc", action="store_true", help="Only generate the starting circuits")
    args = parser.parse_args()
    report = []
    starts = []
    for mode in ("balanced", "chain", "random"):
        for style in range(3):
            circuit = construct(mode, style=style)
            name = save(circuit, f"{mode}_{style}")
            starts.append((circuit, name))
            report.append(dict(label=name, size=circuit.size(), depth=depth(circuit),
                               stage="construction"))
    for index, order in enumerate(((0, 1, 2), (1, 2, 0), (0, 2, 1))):
        circuit = construct(permutation=order)
        name = save(circuit, f"arrival{index}")
        report.append(dict(label=name, size=circuit.size(), depth=depth(circuit), stage="arrival"))
    log = OUT / "attempts.json"
    log.write_text(json.dumps(report, indent=2) + "\n")
    best, _ = min(starts, key=lambda x: (x[0].size(), depth(x[0])))
    save(best, "best")
    if args.skip_abc:
        return

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {pool.submit(abc_u2, circuit, recipe, T=12, seed=i + 1, timeout=100):
                (name, recipe) for i, (circuit, name) in enumerate(starts)
                for recipe in ("resyn", "rs", "dch", "deepfast")}
        for future in as_completed(jobs):
            name, recipe = jobs[future]
            result = future.result()
            if result is None:
                continue
            result = result.cleanup()
            size, level = result.size(), depth(result)
            report.append(dict(label=name, recipe=recipe, size=size, depth=level, stage="abc"))
            if (size, level) < (best.size(), depth(best)):
                best = result
                save(best, "best")
            log.write_text(json.dumps(report, indent=2) + "\n")
    print("Best ABC search result", best.size(), depth(best))


if __name__ == "__main__":
    main()
