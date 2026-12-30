"""Long improvement run: cycle through the mockturtle-based methods until a
deadline, committing and pushing after every phase.  Resumable: the phase
counter and deadline live in STATE (default /mnt/project-files/mt_run/state.json).

Usage: python long_run.py [--hours H] [--branch B]
"""
import argparse
import json
import os
import subprocess
import sys
import time

UTIL = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(UTIL)
PY = sys.executable
STATE = os.environ.get('LONG_RUN_STATE', '/mnt/project-files/mt_run/state.json')
LOG = os.environ.get('LONG_RUN_LOG', '/mnt/project-files/mt_run/run.log')

FUNCS_ALL = 'threshold2,threshold3,threshold4,exact2,exact3,majority'
PHASES = [
    ('eSLIM on SORT', [PY, 'optimize.py', '--jobs', '4', '--eslim', '300', '--abc-T', '0', '--bases', 'b2',
                       '--funcs', 'sort', '--nmin', '16', '--nmax', '39']),
    ('seeds THR4/EXACT3/MAJ', [PY, 'mt_seeds.py', 'threshold4,exact3,majority', '8', '63', '40']),
    ('cascade', [PY, 'restrict_cascade.py', FUNCS_ALL]),
    ('cross THR3/EXACT2', [PY, 'mt_cross.py', 'threshold3,exact2', '10', '63', '120']),
    ('mt walk', [PY, 'optimize.py', '--jobs', '4', '--eslim', '0', '--abc-T', '0', '--mt', '60', '--bases', 'b2',
                 '--funcs', 'sort,majority,threshold4,exact3,threshold3,exact2', '--nmin', '10', '--nmax', '63']),
    ('cascade', [PY, 'restrict_cascade.py', FUNCS_ALL]),
    ('restriction seeds of any circuit', [PY, 'mt_seeds2.py', FUNCS_ALL, '8', '63', '30', '3'], 5400),
]
FUNCS5 = 'threshold4,exact3,majority,threshold3,exact2'
# second plan (Dec 28): new seed families, longer walks, annealing, eSLIM on large SORT
PHASES2 = [
    ('restricted SORT / SUM cone seeds', [PY, 'mt_seeds.py', FUNCS5, '8', '63', '30'], 7200,
     {'MT_SEEDS_ONLY': r'SORT_\d+\(x|SUM_', 'MT_SEEDS_SHUFFLE': '1'}),
    ('SUM cone seeds T=60', [PY, 'mt_seeds.py', FUNCS5 + ',threshold2', '8', '63', '60'], 7200,
     {'MT_SEEDS_ONLY': r'SUM_', 'MT_SEEDS_SHUFFLE': '1'}),
    ('eSLIM on large SORT', [PY, 'optimize.py', '--jobs', '4', '--eslim', '600', '--abc-T', '0', '--bases', 'b2',
                             '--funcs', 'sort', '--nmin', '40', '--nmax', '63'], 5400),
]
# third plan (Dec 29): more SUM-cone variants (restricted SUM_{n+j}, equality tests for EXACT)
FUNCS6 = FUNCS5 + ',threshold2'
PHASES3 = [
    ('U2 MAJ/THR4/EXACT3 cone seeds T=120', [PY, 'mt_seeds.py', 'majority,threshold4,exact3', '8', '63', '120'],
     7200, {'MT_SEEDS_ONLY': r'SUM_\d+ cone|SORT_\d+ cone|SORT_\d+\(x', 'MT_SEEDS_SHUFFLE': '1', 'MT_BASIS': 'u2'}),
    ('U2 SUM / SORT cone seeds', [PY, 'mt_seeds.py', 'majority,threshold4,exact3,threshold3,exact2', '8', '63', '60'],
     7200, {'MT_SEEDS_ONLY': r'SUM_\d+ cone|SORT_\d+ cone|SORT_\d+\(x', 'MT_SEEDS_SHUFFLE': '1', 'MT_BASIS': 'u2'}),
    ('SUM / restricted SORT cone seeds', [PY, 'mt_seeds.py', FUNCS6, '8', '63', '30'], 7200,
     {'MT_SEEDS_ONLY': r'SUM_\d+ cone|SORT_\d+\(x', 'MT_SEEDS_SHUFFLE': '1'}),
]
if os.environ.get('LONG_RUN_PLAN') == '3':
    PHASES = PHASES3
if os.environ.get('LONG_RUN_PLAN') == '2':
    PHASES = PHASES2


def log(msg):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
    print(line, flush=True)
    with open(LOG, 'a') as f:
        f.write(line + '\n')


def sh(cmd, **kw):
    return subprocess.run(cmd, cwd=REPO, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)


def commit_push(branch, msg):
    sh([PY, 'util/make_readme.py'])
    sh(['git', 'add', '-A', '.'])
    r = sh(['git', 'commit', '-q', '-m', msg + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n'
            'Claude-Session: https://claude.ai/code/session_01MZdLwBw4TGrcbmGf5j4uZW'])
    if r.returncode != 0:
        return
    for i in range(4):
        if sh(['git', 'push', '-q', '-u', 'origin', branch]).returncode == 0:
            log('pushed: ' + msg)
            return
        time.sleep(2 ** (i + 2))
    log('push failed')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hours', type=float, default=12)
    ap.add_argument('--branch', default='claude/project-thread-u3yc1c')
    a = ap.parse_args()
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if 'deadline' not in st:
        st = {'deadline': time.time() + a.hours * 3600, 'phase': 0}
        json.dump(st, open(STATE, 'w'))
    while time.time() < st['deadline']:
        ph = PHASES[st['phase'] % len(PHASES)]
        name, cmd = ph[0], ph[1]
        left = st['deadline'] - time.time()
        limit = min(left, ph[2]) if len(ph) > 2 else left
        log('phase %d (%s) start, %.1f h left' % (st['phase'], name, left / 3600))
        try:
            env = dict(os.environ, **(ph[3] if len(ph) > 3 else {}))
            p = subprocess.run(cmd, cwd=UTIL, timeout=limit, env=env, stdout=open(LOG + '.phase', 'w'), stderr=subprocess.STDOUT)
            log('phase %d (%s) done rc=%s' % (st['phase'], name, p.returncode))
        except subprocess.TimeoutExpired:
            log('phase %d (%s) stopped at its time limit' % (st['phase'], name))
        commit_push(a.branch, 'Long run: %s (phase %d)' % (name, st['phase']))
        st['phase'] += 1
        json.dump(st, open(STATE, 'w'))
    log('deadline reached')


if __name__ == '__main__':
    main()
