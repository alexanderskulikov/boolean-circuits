"""Long unattended run: alternate construction passes and optimization rounds
until a deadline, committing and pushing the results after every round.

Usage: python campaign.py <hours> [jobs]
"""

import os
import subprocess
import sys
import time

UTIL = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(UTIL)
PY = os.path.join(REPO, '.venv', 'bin', 'python')
LOGS = os.path.join(REPO, 'work', 'logs')


def run(args, log, timeout=None):
    print(time.strftime('%H:%M:%S'), ' '.join(args), flush=True)
    with open(os.path.join(LOGS, log), 'a') as f:
        try:
            subprocess.run([PY, '-u'] + args, cwd=REPO, stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
        except subprocess.TimeoutExpired:
            print('  timeout', flush=True)


def commit(msg):
    run([os.path.join(UTIL, 'plot.py')], 'campaign_misc.log')
    run([os.path.join(UTIL, 'make_readme.py')], 'campaign_misc.log')
    subprocess.run(['git', 'add', '-A'], cwd=REPO)
    subprocess.run(['git', 'commit', '-qm', msg + '\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'],
                   cwd=REPO)
    for _ in range(4):
        if subprocess.run(['git', 'push', '-q'], cwd=REPO).returncode == 0:
            break
        time.sleep(30)


def constructions(first):
    u = lambda s: os.path.join(UTIL, s)  # noqa: E731
    if first:
        run([u('sumtree.py'), 'majority', 'threshold2', 'threshold3', 'sort', 'mod3', 'exact2', 'exact3'],
            'campaign_sumtree.log', 6 * 3600)
    run([u('from_sum.py')], 'campaign_fromsum.log', 4 * 3600)
    run([u('restrict.py'), '2'], 'campaign_restrict.log', 3 * 3600)


def main():
    hours = float(sys.argv[1])
    jobs = sys.argv[2] if len(sys.argv) > 2 else '10'
    deadline = time.time() + hours * 3600
    rnd = 0
    schedule = [(200, 30), (400, 60), (600, 60), (900, 120)]
    while time.time() < deadline:
        constructions(rnd == 0)
        commit('Campaign round %d: constructions' % rnd)
        es, abcT = schedule[min(rnd, len(schedule) - 1)]
        left = deadline - time.time()
        if left < 1800:
            break
        run([os.path.join(UTIL, 'optimize.py'), '--jobs', jobs, '--eslim', str(es), '--abc-T', str(abcT),
             '--ci', '0', '--rounds', '1'], 'campaign_opt.log', timeout=left)
        commit('Campaign round %d: optimization (eSLIM %ds)' % (rnd, es))
        rnd += 1


if __name__ == '__main__':
    main()
