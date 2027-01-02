"""Check SUM_127 by exact BDD comparison and confirm size and depth with ABC."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

UTIL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(UTIL))

from tools import ABC  # noqa: E402
from verify import verify_file  # noqa: E402
from xaig import read_bench, write_blif  # noqa: E402


def binary_depth(circuit):
    levels = [0] * len(circuit.nodes)
    for node in range(circuit.n + 1, len(circuit.nodes)):
        _, a, b = circuit.nodes[node]
        levels[node] = 1 + max(levels[a >> 1], levels[b >> 1])
    return max(levels[lit >> 1] for lit in circuit.outputs)


def validate(path):
    path = path.resolve()
    if not re.fullmatch(r"sum_[bu]2_n127_size\d+\.bench", path.name):
        raise ValueError(f"Expected a SUM_127 BENCH file, got {path.name}")
    circuit = read_bench(str(path))
    # Check the literal BENCH grammar as well as the normalized graph: a
    # multi-input gate must not silently count as one binary gate.
    unary = {"NOT", "BUFF", "BUF"}
    gate_count = 0
    for line in path.read_text().splitlines():
        line = line.partition("#")[0].strip()
        if "=" not in line:
            continue
        match = re.fullmatch(r"\w+\s*=\s*(\w+)\(([^()]*)\)", line)
        if not match:
            raise ValueError(line)
        kind, arguments = match.groups()
        if len(arguments.split(",")) != (1 if kind in unary else 2):
            raise ValueError(line)
        gate_count += kind not in unary
    if circuit.n != 127 or circuit.output_names != [f"s{bit}" for bit in range(7)]:
        raise ValueError("Expected 127 inputs and outputs s0 through s6")
    if not circuit.topo_ok() or gate_count != circuit.size():
        raise ValueError("Invalid circuit order or binary gate count")
    ok, message = verify_file(str(path))
    if not ok:
        raise ValueError(message)

    # BLIF folds free complemented edges into each binary truth table. ABC
    # sweep removes only buffer/inverter nodes before reporting area/depth.
    abc = shutil.which(ABC)
    if abc is None:
        raise FileNotFoundError("Set ABC to the path of the ABC executable")
    with tempfile.TemporaryDirectory(prefix="sum127_validate_") as folder:
        blif = Path(folder) / "circuit.blif"
        write_blif(circuit, str(blif))
        process = subprocess.run(
            [str(Path(abc).resolve()), "-c", "read_blif circuit.blif; sweep; print_stats"],
            cwd=folder, capture_output=True, text=True, timeout=60, check=True,
        )
    abc_log = re.sub(r"\x1b\[[0-9;]*m", "", process.stdout + process.stderr)
    measured = re.search(r"nd\s*=\s*(\d+).*lev\s*=\s*(\d+)", abc_log)
    if not measured:
        raise RuntimeError(abc_log)
    abc_area, abc_depth = map(int, measured.groups())
    if (abc_area, abc_depth) != (circuit.size(), binary_depth(circuit)):
        raise ValueError(f"ABC disagrees on size or depth\n{abc_log}")
    return {
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "inputs": circuit.n,
        "outputs_lsb_first": circuit.output_names,
        "binary_gates": circuit.size(),
        "xor_gates": circuit.num_xor(),
        "and_type_gates": circuit.size() - circuit.num_xor(),
        "u2_compatible": circuit.is_aig(),
        "binary_depth": abc_depth,
        "free_inversions": True,
        "exact_bdd_passed": True,
        "abc_size_and_depth_passed": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuits", nargs="+", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = []
    for path in args.circuits:
        entry = validate(path)
        result.append(entry)
        print("PASS %s: area=%d, depth=%d, exact BDD" % (
            path, entry["binary_gates"], entry["binary_depth"]), flush=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
