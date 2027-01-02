"""Reproducible witnesses for the Blum--Seysen AOX investigation.

These checks do not claim a general 2.5n lower bound.  The proofs and their
scope are in aox_lower_bound_attempt.md, Sections 8--12.
"""

import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import subprocess

from aox_lower_bound_attempt import evaluate, rank
from xaig import XAIG


def counts(c):
    result = Counter(kind for kind, _, _ in c.nodes[c.n + 1:])
    return {"AND": result["AND"], "XOR": result["XOR"]}


def check_aox(c):
    for xs in itertools.product((0, 1), repeat=c.n):
        assert evaluate(c, xs) == (int(all(xs)), int(any(xs)), sum(xs) % 2)
    return 1 << c.n


def minimum_and_construction(n):
    c = XAIG(n)
    xs = c.inputs()
    qs = [c.XOR(xs[i], xs[i + 1]) for i in range(n - 1)]
    equality = qs[0] ^ 1
    for q in qs[1:]:
        equality = c.AND(equality, q ^ 1)
    pieces = qs[::2] + ([xs[-1]] if n % 2 else [])
    parity = pieces[0]
    for piece in pieces[1:]:
        parity = c.XOR(parity, piece)
    conjunction = c.AND(equality, xs[0])
    nor = c.XOR(equality, conjunction)
    c.outputs = [conjunction, nor ^ 1, parity]
    return c


def formal_projection(c):
    """Set formal AND outputs to zero; retain all AND operands as outputs.

    This is a symbolic projection, not a restriction of the Boolean inputs.
    Keeping the operands avoids losing designated affine outputs in cleanup.
    """
    projected = XAIG(c.n)
    literals = [0] + projected.inputs()
    coefficients = [0] + [1 << i for i in range(c.n)]
    operands = []
    prefix_even = []
    and_count = sum(kind == "AND" for kind, _, _ in c.nodes[c.n + 1:])
    seen_and = 0
    for kind, a, b in c.nodes[c.n + 1:]:
        pa, pb = literals[a >> 1] ^ (a & 1), literals[b >> 1] ^ (b & 1)
        va, vb = coefficients[a >> 1], coefficients[b >> 1]
        if kind == "AND":
            seen_and += 1
            operands.extend((pa, pb))
            if seen_and < and_count:
                prefix_even.extend((va, vb))
            literals.append(0)
            coefficients.append(0)
        else:
            literals.append(projected.XOR(pa, pb))
            coefficients.append(va ^ vb)
    parity = c.outputs[2]
    projected.outputs = operands + [literals[parity >> 1] ^ (parity & 1)]
    return projected.cleanup(), prefix_even, coefficients[parity >> 1]


def surplus_one(n):
    c = XAIG(n)
    xs = c.inputs()
    qs = [c.XOR(xs[i], xs[i + 1]) for i in range(n - 1)]
    equality = qs[0] ^ 1
    for q in qs[1:]:
        equality = c.AND(equality, q ^ 1)
    c.outputs = [c.AND(equality, xs[0]), c.AND(equality, xs[-1] ^ 1)]
    return c


def hard_split():
    c = XAIG(4)
    a, b, d, t = c.inputs()
    u = c.AND(b, d)
    v = c.AND(b ^ 1, d ^ 1)
    g = c.XOR(a, u)
    h = c.XOR(t, v)
    parity = c.XOR(g, h) ^ 1
    e = c.AND(g ^ 1, h)
    c.outputs = [c.AND(u, e), c.AND(t ^ 1, e) ^ 1, parity]
    return c


def second_hard_split():
    c = XAIG(4)
    a, b, d, t = c.inputs()
    u = c.AND(b, d)
    g = c.XOR(a, u)
    h = c.XOR(b, t)
    r = c.XOR(d, h)
    s = c.XOR(u, r)
    e = c.AND(g ^ 1, s ^ 1)
    nor = c.AND(t ^ 1, e)
    parity = c.XOR(g, s)
    c.outputs = [c.AND(r, e), nor ^ 1, parity]
    return c


def triple_identification(c):
    reduced = XAIG(2)
    z, t = reduced.inputs()
    reduced.outputs = reduced.compose(c, [z, z, z, t])
    # Also cancel an XOR diamond such as z XOR (z XOR t).  Only reuse
    # already available affine expressions; never synthesize extra gates.
    normalized = XAIG(2)
    literals = [0] + normalized.inputs()
    forms = {0: 0, 1: 2, 2: 4}
    known = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5}
    for kind, a, b in reduced.nodes[3:]:
        pa, pb = literals[a >> 1] ^ (a & 1), literals[b >> 1] ^ (b & 1)
        if kind == "XOR":
            form = forms[pa >> 1] ^ (pa & 1) ^ forms[pb >> 1] ^ (pb & 1)
            value = known.get(form)
            if value is None:
                value = normalized.XOR(pa, pb)
                forms[value >> 1] = form ^ (value & 1)
                known[form] = value
                known[form ^ 1] = value ^ 1
        else:
            value = normalized.AND(pa, pb)
            if value >> 1 not in forms:
                forms[value >> 1] = 1 << (value >> 1)
                known[forms[value >> 1]] = value & ~1
                known[forms[value >> 1] ^ 1] = value | 1
        literals.append(value)
    normalized.outputs = [literals[v >> 1] ^ (v & 1) for v in reduced.outputs]
    return normalized.cleanup()


def weighted_counterexample(n):
    assert n % 2 == 0
    c = XAIG(n)
    xs = c.inputs()
    blocks = []
    for i in range(0, n, 2):
        conjunction = c.AND(xs[i], xs[i + 1])
        disjunction = c.OR(xs[i], xs[i + 1])
        parity = c.AND(disjunction, conjunction ^ 1)
        blocks.append((conjunction, disjunction, parity))
    a, o, p = blocks[0]
    for aa, oo, pp in blocks[1:]:
        a, o, p = c.AND(a, aa), c.OR(o, oo), c.XOR(p, pp)
    c.outputs = [a, o, p]
    return c


def checks():
    assignments = 0
    for n in range(2, 257):
        c = minimum_and_construction(n)
        kinds = counts(c)
        assert kinds == {"AND": n - 1, "XOR": (3 * n + 1) // 2 - 1}
        assert c.size() == (5 * n + 1) // 2 - 2
        projected, forms, parity = formal_projection(c)
        assert parity == (1 << n) - 1
        assert projected.size() == (3 * n + 1) // 2 - 2
        assert counts(projected)["AND"] == 0
        if n >= 3:
            assert all(v.bit_count() % 2 == 0 for v in forms)
            assert rank(forms) == n - 1
        if n <= 10:
            assignments += check_aox(c)

    for n in range(2, 65):
        c = surplus_one(n)
        assert c.size() == 2 * n - 1
        fanout = Counter(v >> 1 for _, a, b in c.nodes[n + 1:] for v in (a, b))
        assert all(fanout[i] == 2 for i in range(1, n + 1))
        assert sum(fanout[i] >= 2 for i in range(n + 1, len(c.nodes))) == 1
        if n <= 10:
            for xs in itertools.product((0, 1), repeat=n):
                assert evaluate(c, xs) == (int(all(xs)), int(not any(xs)))
                assignments += 1

    witnesses = []
    for build, size in ((hard_split, 8), (second_hard_split, 9)):
        c = build()
        assert c.size() == size
        assignments += check_aox(c)
        reduced = triple_identification(c)
        assert reduced.size() == 3
        assignments += check_aox(reduced)
        witnesses.append({"size": size, "types": counts(c),
                          "after_triple": reduced.size(), "removed": size - reduced.size()})

    for n in range(2, 65, 2):
        c = weighted_counterexample(n)
        assert counts(c) == {"AND": 5 * n // 2 - 2, "XOR": n // 2 - 1}
        assert c.size() == 3 * n - 3
        assert counts(c)["AND"] + 2 * counts(c)["XOR"] == 7 * n // 2 - 4
        if n <= 10:
            assignments += check_aox(c)

    return {"general_conjecture": "open", "minimum_AND_class": "proved in accompanying note",
            "construction_and_projection_range": [2, 256], "surplus_one_range": [2, 64],
            "weighted_counterexample_even_range": [2, 64],
            "truth_table_assignments": assignments, "hard_split_witnesses": witnesses}


def certify_small_optima(work, timeout):
    """Independently check the two finite optima used by the examples."""
    import exact
    from b2_lower_bounds import sha256, trim_rup
    from check_lrat import check as check_lrat

    work.mkdir(parents=True, exist_ok=True)
    results = []
    for n, size in ((3, 5), (4, 7)):
        stem = work / f"aox_n{n}_size{size}"
        cnf = stem.with_suffix(".cnf")
        proof = stem.with_suffix(".lrat")
        trimmed = stem.with_suffix(".checked.lrat.gz")
        rows = [(xs, (int(all(xs)), int(any(xs)), sum(xs) % 2))
                for xs in itertools.product((0, 1), repeat=n)]

        def capture(clauses, nvars, timeout, solver):
            cnf.write_text(f"p cnf {nvars} {len(clauses)}\n" + "".join(
                " ".join(map(str, clause)) + " 0\n" for clause in clauses))

        original_solve = exact._solve
        exact._solve = capture
        try:
            exact.synth(n, 3, rows, size, first_gate_pair=(0, 1), selection_onehot=True)
        finally:
            exact._solve = original_solve
        with stem.with_suffix(".log").open("w") as log:
            result = subprocess.run([exact.CADICAL, "--lrat", "--no-binary", "-t", str(timeout),
                                     str(cnf), str(proof)], stdout=log, stderr=log)
        assert result.returncode == 20, (n, "no UNSAT certificate", result.returncode)
        trim_rup(cnf, proof, trimmed)
        checked = check_lrat(cnf, trimmed)
        witness = minimum_and_construction(n)
        assert witness.size() == size + 1
        check_aox(witness)
        checked.update(n=n, lower_bound=size + 1, cnf_sha256=sha256(cnf),
                       certificate_sha256=sha256(trimmed), certificate=str(trimmed))
        results.append(checked)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--certify", action="store_true")
    parser.add_argument("--certificate-dir", type=Path, default=Path("work/aox_lower_bound/certificates"))
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    report = checks()
    if args.certify:
        report["certified_small_optima"] = certify_small_optima(args.certificate_dir, args.timeout)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
