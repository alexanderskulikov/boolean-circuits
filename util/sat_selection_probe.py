"""Submit an opt-in one-hot-selector encoding only for unresolved SAT targets.

The saved task contains the previous UNKNOWN job and its budget. This
never resubmits closed UNSATs, decoder long probes or critical-front probes.
Run the produced JSON through uniform_research.py enqueue.
"""

import argparse
from collections import defaultdict
import json
from pathlib import Path


def key(task):
    return task['basis'],tuple(task['encoding']),task['gates']


def make_tasks(run):
    queue=json.loads((run/'queue.json').read_text())
    campaigns={'nonlinear-three-wire-encodings','closed-partial-three-wire-codes'}
    grouped=defaultdict(list)
    low=[]
    for entry in queue:
        task=entry['task']
        if task.get('selection_onehot'):
            continue
        if task.get('campaign') not in campaigns and not task.get('low_counter'):
            continue
        path=run/'jobs'/entry['id']/'result.json'
        if not path.exists():
            continue
        result=json.loads(path.read_text())
        row=(entry,result)
        if task.get('low_counter'):
            if task['k']==4 and result.get('status')=='unknown':
                low.append(row)
        else:
            grouped[key(task)].append(row)
    candidates=[]
    for rows in grouped.values():
        # A previous UNSAT closes this exact unrestricted macro relation.
        if any(result.get('status')!='unknown' for _,result in rows):
            continue
        candidates.append(max(rows,key=lambda pair:pair[0]['task']['budget']))
    picked=[]
    for campaign in sorted(campaigns):
        for basis in ('b2','u2'):
            pool=[pair for pair in candidates
                  if pair[0]['task']['campaign']==campaign and pair[0]['task']['basis']==basis]
            pool.sort(key=lambda pair:(len(pair[0]['task'].get('preparation',{}).get('nodes',[])),
                                       key(pair[0]['task'])))
            picked.extend(pool[:4])
    tasks=[]
    for entry,result in picked+low:
        assert result['status']=='unknown'
        old=entry['task'];task=dict(old)
        task.update(selection_onehot=True,budget=120,priority=197 if old.get('low_counter') else 198,
                    attempt=2,campaign='onehot-critical-low-counter' if old.get('low_counter') else 'onehot-wide-macros',
                    previous_unknown_job=entry['id'],previous_unknown_budget=old['budget'])
        tasks.append(task)
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--tasks-out',type=Path,required=True)
    a=p.parse_args();tasks=make_tasks(a.run)
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Prepared',len(tasks),'one-hot-selector probes; all previous outcomes UNKNOWN')
