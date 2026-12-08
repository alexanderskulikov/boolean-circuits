"""Run optimization rounds (eSLIM + ABC on all stored circuits) until a
deadline, with growing time limits, and commit + push the improvements
every `every` hours and at the end.

Usage: python simplify_loop.py <deadline unix time> [jobs] [every hours]
"""

import os
import subprocess
import sys
import time

UTIL = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(UTIL)
PY = os.path.join(REPO, '.venv', 'bin', 'python')
LOG = os.path.join(REPO, 'work', 'logs', 'simplify_loop_opt.log')
BRANCHES = ['HEAD', 'HEAD:main']


def commit():
    for s in ('plot.py', 'make_readme.py'):
        subprocess.run([PY, os.path.join(UTIL, s)], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(['git', 'add', '-A', '.'], cwd=REPO)
    r = subprocess.run(['git', 'commit', '-qm', 'Simplification run: smaller circuits found by eSLIM/ABC\n\n'
                        'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'], cwd=REPO)
    if r.returncode == 0:
        for _ in range(4):
            if subprocess.run(['git', 'push', '-q', 'origin'] + BRANCHES, cwd=REPO).returncode == 0:
                break
            time.sleep(30)
    print(time.strftime('%H:%M:%S'), 'commit', r.returncode, flush=True)


def main():
    deadline = float(sys.argv[1])
    jobs = sys.argv[2] if len(sys.argv) > 2 else '10'
    every = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
    schedule = [(300, 60), (600, 120), (900, 200), (1200, 300)]
    rnd = 0
    last = time.time()
    while time.time() < deadline - 600:
        es, abcT = schedule[min(rnd, len(schedule) - 1)]
        args = [PY, '-u', os.path.join(UTIL, 'optimize.py'), '--jobs', jobs, '--eslim', str(es),
                '--abc-T', str(abcT), '--ci', '0', '--rounds', '1', '--nmin', '5']
        print(time.strftime('%H:%M:%S'), 'round', rnd, es, flush=True)
        with open(LOG, 'a') as f:
            p = subprocess.Popen(args, cwd=REPO, stdout=f, stderr=subprocess.STDOUT)
            while p.poll() is None:
                time.sleep(60)
                if time.time() > deadline:
                    subprocess.run(['pkill', '-P', str(p.pid)])
                    p.kill()
                    subprocess.run(['pkill', '-f', 'eSLIM/src/reduce.py'])
                    break
                if time.time() - last > every * 3600:
                    commit()
                    last = time.time()
        commit()
        last = time.time()
        rnd += 1
    commit()


if __name__ == '__main__':
    main()
