"""Summarize a uniform search and compare the current circuits to saved sizes.

Run with --run work/uniform_research/RUN_ID [--final]. Reports stay in
that run directory. The size comparison includes subsequent improvements
to the same targets, so it need not reproduce a historical snapshot.

--final requires the original deadline to have passed and the managed
controller to be stopped. It never starts searches or changes the queue.
"""

import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

from spec import spec
from store import REPO,best_path
from verify import check_bdd
from xaig import read_bench


STEMS=('uniform_bounds','partial_sum','mdfa_bounds','mdfa_offset','mdfa_terminals',
       'uniform_multipartite','uniform_sort','uniform_collision','uniform_collision_four',
       'multipartite_expansion','uniform_collision_prefix')


def collect(run,verify=False):
    root=Path(REPO);sources={};gains={}
    for stem in STEMS:
        path=root/'util/data'/(stem+'.json');data=json.loads(path.read_text())
        actual=hashlib.sha256((root/'util'/(stem+'.py')).read_bytes()).hexdigest()
        assert actual==data['script_sha256'],stem
        for dependency,digest in data.get('dependency_sha256',{}).items():
            assert digest==hashlib.sha256((root/'util'/dependency).read_bytes()).hexdigest()
        sources[stem]=dict(report=str(path.relative_to(root)),script_sha256=actual,
                           proof=data['proof'])
        for item in data.get('improvements',[]):
            function=item.get('function', 'sort' if stem=='uniform_sort' else
                              'majority' if stem=='mdfa_terminals' else None)
            basis=item.get('basis','b2' if stem=='mdfa_terminals' else None)
            assert function is not None and basis is not None
            key=(function,basis,item['n'])
            size,path=best_path(*key)
            assert size<=item['size']<item['old_size'],(key,size,item)
            c=read_bench(path)
            assert c.size()==size and c.n==item['n'] and c.topo_ok()
            assert basis!='u2' or c.is_aig()
            if verify:assert check_bdd(c,spec(function,item['n']))[0],key
            gains[key]=dict(function=function,basis=basis,n=item['n'],old_size=item['old_size'],
                size=size,file=str(Path(path).relative_to(root)),
                file_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                full_bdd_rechecked=verify,source_report=stem)
    queue=json.loads((run/'queue.json').read_text());campaigns=defaultdict(Counter)
    for entry in queue:
        task=entry['task'];name=task.get('campaign','legacy-'+task['kind'])
        label=entry.get('result',entry['status']) if entry['status']=='done' else entry['status']
        campaigns[name][label]+=1
    now=datetime.now(timezone.utc)
    return dict(created_utc=now.isoformat(),run=run.name,
        summary_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        deadline=json.loads((run/'config.json').read_text())['until'],
        controller=json.loads((run/'status.json').read_text()),
        sources=sources,improvements=list(gains.values()),
        queue_counts=dict(Counter(entry['status'] for entry in queue)),
        campaigns={name:dict(counts) for name,counts in sorted(campaigns.items())},
        found_certificates=sorted(str(p.relative_to(run)) for p in (run/'found').glob('**/certificate.json')))


def render(report, final=False):
    gains = report['improvements']
    counts = Counter((x['function'], x['basis']) for x in gains)
    saved = sum(x['old_size'] - x['size'] for x in gains)
    lines = [
        f"# Поиск схем {report['run']}",
        '',
        f"Число улучшенных схем в отчётах о конструкциях на {report['created_utc']} — {len(gains)}.",
        f"Их текущие размеры дают экономию в {saved} элементов относительно исходных размеров.",
        'Все эти схемы проверены по BDD.' if final else 'Для повторной проверки по BDD запустите скрипт с --final.',
        '',
        '| Функция | Базис | Улучшенных записей |',
        '|---|---|---:|',
    ]
    lines.extend(f'| {function} | {basis.upper()} | {count} |'
                 for (function, basis), count in sorted(counts.items()))
    lines.extend(['', '| Статус задачи | Количество |', '|---|---:|'])
    lines.extend(f'| {status} | {count} |' for status, count in sorted(report['queue_counts'].items()))
    lines.extend(['', f"Найдено сертификатов в `found/` — {len(report['found_certificates'])}."])
    return '\n'.join(lines) + '\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--final',action='store_true')
    a=p.parse_args();run=a.run.resolve()
    if a.final:
        status=json.loads((run/'status.json').read_text())
        deadline=datetime.fromisoformat(json.loads((run/'config.json').read_text())['until'])
        assert not status['running'],'Controller must be stopped before final verification'
        assert datetime.now(timezone.utc)>=deadline,'Original research window is still active'
    report=collect(run,verify=a.final)
    stem = 'report-final' if a.final else 'report-draft'
    json_path = run / (stem + '.json')
    md_path = run / (stem + '.md')
    json_path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    md_path.write_text(render(report,a.final))
    print(md_path)
    print('Gains',len(report['improvements']),'fully rechecked',a.final)


if __name__=='__main__':
    main()
