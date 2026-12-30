"""Probe the previously omitted partial three-wire cap2 encodings.

Targets are conditional: no improved bound is asserted without a checked
transition. Submit the emitted task file to the existing controller inbox.
"""

import argparse
import json
from pathlib import Path

from encoded_low_counter import encodings


def relation_key(task):
    if not task.get('low_counter'):
        return None
    return (tuple(task['encoding']), task['k'], task['basis'], task['gates'])


def make_tasks(run=None):
    known=set()
    if run is not None:
        queue=json.loads((Path(run)/'queue.json').read_text())
        known={relation_key(entry['task']) for entry in queue}
    tasks=[]
    for encoding in encodings(3):
        if 9 not in encoding:
            continue  # The complete total-code campaign is already closed.
        for k in (1,2):
            for basis in ('b2','u2'):
                task=dict(kind='counter',low_counter=True,encoding=encoding,
                    k=k,basis=basis,gates=2*k,budget=10 if k==1 else 20,
                    priority=190 if k==1 else 191,attempt=2,state_width=3,
                    campaign='partial-three-wire-critical-low-counters',
                    conditional_result='jointOR/THR2<=2n+O(1); only after verified SAT')
                if relation_key(task) not in known:
                    tasks.append(task)
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--tasks-out',type=Path,required=True)
    a=p.parse_args();tasks=make_tasks(a.run)
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Prepared',len(tasks),'new partial-code self transitions; no bound claimed')
