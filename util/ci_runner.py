"""Run circuit_improvement's SAT-based local improvement on one .bench file.
Executed with circuit_improvement's own Python (see tools.circuit_improvement).
Usage: ci_runner.py in.bench out.bench xaig|aig speed seconds"""
import os
import sys

CI = os.path.expanduser('~/github/circuit_improvement')
sys.path.insert(0, CI)
os.chdir(CI)
from core.circuit import Circuit  # noqa: E402
from core.circuit_improvement import improve_circuit_iteratively  # noqa: E402

inp, out, basis, speed, T = sys.argv[1:6]
c = Circuit()
c.load_from_file(path=inp)
c = improve_circuit_iteratively(circuit=c, basis=basis, file_name='x', save_circuits=False,
                                speed=speed, global_time_limit=int(T))
c.save_to_file(path=out)
