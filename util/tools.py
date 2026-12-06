"""Wrappers around external minimization tools.  Every function takes an XAIG
and returns an XAIG (or None on failure).  Results are NOT verified here."""

import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import write_bench, write_blif, write_aag, read_aiger, read_bench, read_blif, xor_to_and  # noqa: E402

HOME = os.path.expanduser('~')
ABC = os.environ.get('ABC', HOME + '/github/circuit-synthesis/third_party/abc/abc')
ABC_RC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'abc.rc')
ESLIM_PY = os.environ.get('ESLIM_PY', HOME + '/github/circuit-synthesis/venv2/bin/python')
ESLIM = os.environ.get('ESLIM', HOME + '/github/circuit-synthesis/codex/dac2027_followup_20261109/'
                       'piecewise_from_existing/tools/eSLIM/src/reduce.py')
WORK = os.environ.get('BC_WORK', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work'))

U2_SCRIPTS = {
    'resyn': 'dc2; resyn2; dc2; resyn2rs; compress2rs; dc2',
    'dch': 'dch; resyn2; dch -f; resyn2rs; compress2rs',
    'deep': '&get -n; &dc2; &syn2; &put; dc2; compress2rs; &get -n; &deepsyn -I 4 -J 50 -T {T} -S {seed} -t; &put',
    'deepfast': '&get -n; &deepsyn -I 2 -J 20 -T {T} -S {seed} -t; &put',
    'rs': 'resub -K 12 -N 3; rewrite -z; refactor -z; resub -K 10 -N 2 -z; dc2; compress2rs; compress2rs',
}


def _tmpdir():
    os.makedirs(WORK, exist_ok=True)
    return tempfile.mkdtemp(dir=WORK, prefix='t_')


def _run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, text=True)
        return p.stdout
    except subprocess.TimeoutExpired as e:
        return None


def abc_u2(c, script='resyn', T=30, seed=1, timeout=None):
    """Optimize as an AIG with ABC.  XOR nodes are expanded into ANDs."""
    d = _tmpdir()
    try:
        inp = os.path.join(d, 'in.bench')
        out = os.path.join(d, 'out.aig')
        write_bench(c, inp)
        shutil.copy(ABC_RC, os.path.join(d, 'abc.rc'))
        s = U2_SCRIPTS.get(script, script).format(T=T, seed=seed)
        cmd = [ABC, '-c', 'read_bench %s; strash; %s; strash; write_aiger -s %s' % (inp, s, out)]
        _run(cmd, d, timeout or (4 * T + 120))
        if not os.path.exists(out):
            return None
        r = read_aiger(out)
        r.output_names = c.output_names
        return r
    finally:
        shutil.rmtree(d, ignore_errors=True)


def abc_b2(c, pre='dch; resyn2', timeout=300):
    """Map to 2-input LUTs with ABC (a 2-LUT is a B2 gate)."""
    d = _tmpdir()
    try:
        inp = os.path.join(d, 'in.bench')
        out = os.path.join(d, 'out.bench')
        write_bench(c, inp)
        shutil.copy(ABC_RC, os.path.join(d, 'abc.rc'))
        cmd = [ABC, '-c', 'read_bench %s; strash; %s; if -K 2 -a; mfs2 -a; mfs2 -a; '
               'write_bench %s' % (inp, pre, out)]
        _run(cmd, d, timeout)
        if not os.path.exists(out):
            return None
        return read_bench(out)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def eslim(c, basis, T=60, seed=None, extra=(), timeout=None):
    """eSLIM: SAT-based local improvement.  basis 'u2' -> AIG mode,
    'b2' -> 2-input gates."""
    d = _tmpdir()
    try:
        outb = os.path.join(d, 'out.blif')
        if basis == 'u2':
            inp = os.path.join(d, 'in.aag')
            if not c.is_aig():
                c = xor_to_and(c)
            write_aag(c, inp)
            outa = os.path.join(d, 'out.aag')
            cmd = [ESLIM_PY, ESLIM, inp, outb, str(T), '--aig', '--aig-out', outa, '--syn-mode', 'sat']
        else:
            inp = os.path.join(d, 'in.blif')
            write_blif(c, inp)
            cmd = [ESLIM_PY, ESLIM, inp, outb, str(T), '--gs', '2', '--syn-mode', 'sat']
        if seed is not None:
            cmd += ['--seed', str(seed)]
        cmd += list(extra)
        log = _run(cmd, d, timeout or (2 * T + 120))
        if basis == 'u2':
            if not os.path.exists(outa):
                return None
            r = read_aiger(outa)
        else:
            if not os.path.exists(outb):
                return None
            r = read_blif(outb)
        r.output_names = c.output_names
        return r
    finally:
        shutil.rmtree(d, ignore_errors=True)


CI_PY = os.environ.get('CI_PY', HOME + '/github/circuit_improvement/venv/bin/python')
CI_RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ci_runner.py')


def circuit_improvement(c, basis, T=120, speed='easy', timeout=None):
    """SAT-based circuit local improvement (github.com/alexanderskulikov/circuit_improvement)."""
    d = _tmpdir()
    try:
        inp = os.path.join(d, 'in.bench')
        out = os.path.join(d, 'out.bench')
        if basis == 'u2' and not c.is_aig():
            c = xor_to_and(c)
        write_bench(c, inp)
        _run([CI_PY, CI_RUNNER, inp, out, 'aig' if basis == 'u2' else 'xaig', speed, str(T)], d,
             timeout or (2 * T + 120))
        if not os.path.exists(out):
            return None
        r = read_bench(out)
        r.output_names = c.output_names
        return r
    finally:
        shutil.rmtree(d, ignore_errors=True)
