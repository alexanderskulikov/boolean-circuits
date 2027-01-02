"""Reproduce a finite U2 encoded-column search for SUM_127.

Run from the repository root:
    .venv/bin/python util/sum127_piecewise/residual/encoded_layer_dp.py

This minimizes the sum of charged component costs in the stated finite
library, not unrestricted circuit size. UNKNOWN synthesis results are not
treated as lower bounds. Cached terminal witnesses are checked every run.
"""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'util'))

from chain import deser, ser
from encoded_adders import code_bits, encodings, macro_rows, preparation_rows, prepare
from encoded_layers import binary_decode, fallback_graph
from exact import SAT, check_rows, synth
from partial_sum import half_adder
from xaig import XAIG, xor_to_and

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'terminal_witnesses.json'


def rows_for(encoding):
    return [((z,) + code_bits(code), ((z + value) % 2, (z + value) // 2))
            for code, value in enumerate(encoding) if value != 9 for z in (0, 1)]


def terminal(encoding, cached):
    key = ','.join(map(str, encoding))
    if key in cached:
        circuit = deser(cached[key])
    else:
        circuit = XAIG(3)
        z, a, b = circuit.inputs()
        low, high = binary_decode(circuit, [a, b], encoding)
        parity, carry = half_adder(circuit, z, low)
        circuit.outputs = [parity, circuit.OR(carry, high)]
        circuit = xor_to_and(circuit).cleanup()
        rows = [(xs + (0,), ys) for xs, ys in rows_for(encoding)]
        for size in range(3, min(7, circuit.size()) + 1):
            status, candidate = synth(4, 2, rows, size, 'u2', timeout=1)
            if status == SAT:
                circuit = XAIG(3)
                circuit.outputs = circuit.compose(candidate, circuit.inputs() + [0])
                circuit = circuit.cleanup()
                break
        cached[key] = ser(circuit)
    assert circuit.is_aig() and check_rows(circuit, rows_for(encoding))
    return circuit


def main():
    states = encodings(2)
    edges = fallback_graph('u2', 2)
    saved = json.loads((ROOT / 'util/data/encoded_layer_blocks.json').read_text())
    improvements = []
    for item in saved['macros']:
        source, target = tuple(item['source']), tuple(item['target'])
        circuit = deser(item['circuit'])
        assert circuit.is_aig() and check_rows(circuit, list(macro_rows(source, target)))
        old = edges[source, target].size()
        if circuit.size() < old:
            edges[source, target] = circuit
        improvements.append(dict(source=source, target=target,
                                 fallback_size=old, saved_size=circuit.size()))
    preparations = {e: prepare(e, 'u2') for e in states}
    for e, circuit in preparations.items():
        assert circuit.is_aig() and check_rows(circuit, preparation_rows(e))
    cached = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    terminals = {e: terminal(e, cached) for e in states}
    CACHE.write_text(json.dumps(cached, indent=2) + '\n')

    # 63 prepared tokens and one ordinary bit enter the first column.
    # Token counts 63,31,15,7,3,1 produce 31,15,7,3,1,0 macros.
    # Every column has one leftover token, decoded by a two-output terminal.
    values = {e: (terminals[e].size(), []) for e in states}
    for macro_count in (1, 3, 7, 15, 31):
        values = {e: min((terminals[e].size()
                          + macro_count * edges[e, target].size()
                          + values[target][0], [target] + values[target][1])
                         for target in states) for e in states}
    choices = [(63 * preparations[e].size() + values[e][0], e, values[e][1])
               for e in states]
    total, initial, path = min(choices)
    current = initial
    components = [dict(kind='preparation', encoding=initial, count=63,
                       unit_size=preparations[initial].size())]
    for count, target in zip((31, 15, 7, 3, 1), path):
        components += [dict(kind='macro', source=current, target=target,
                            count=count, unit_size=edges[current, target].size()),
                       dict(kind='terminal', encoding=current, count=1,
                            unit_size=terminals[current].size())]
        current = target
    components.append(dict(kind='terminal', encoding=current, count=1,
                           unit_size=terminals[current].size()))
    assert sum(c['count'] * c['unit_size'] for c in components) == total
    report = dict(n=127, basis='u2', fallback_edge_count=81,
                  saved_edges=improvements,
                  source_results=[dict(encoding=e,
                      preparation_size=preparations[e].size(),
                      terminal_size=terminals[e].size(),
                      best_charged_size=63 * preparations[e].size() + values[e][0])
                      for e in states],
                  minimum_charged_size=total, initial_encoding=initial,
                  successor_encodings=path, components=components,
                  checks='All preparation, edge and terminal witnesses checked on every valid local input.',
                  scope='Finite homogeneous-column encoding library only; component costs before any cross-component simplification. No unrestricted lower bound or global optimality claim.')
    (HERE / 'encoded_layer_dp_results.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
