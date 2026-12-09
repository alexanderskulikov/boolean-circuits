#!/bin/bash
# (Re)start the ABC recipe search; safe to run any time (no-op if running).
# Usage: bash /mnt/project-files/abc_search/resume.sh [deadline unix time]
set -e
ST=/mnt/project-files/abc_search
UNTIL=${1:-$(cat $ST/deadline)}
echo $UNTIL > $ST/deadline
if pgrep -f abc_recipes.py >/dev/null; then echo already running; exit 0; fi
R=/home/user/boolean-circuits
BR=claude/project-thread-vggfy5
if [ ! -d $R/.git ]; then git clone -q https://github.com/alexanderskulikov/boolean-circuits $R; fi
cd $R
git fetch -q origin $BR main || true
git checkout -q $BR 2>/dev/null || git checkout -q -b $BR origin/$BR
git pull -q --no-edit origin $BR || true
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip -q install numpy dd matplotlib pandas; }
mkdir -p $HOME/bin work
cp $ST/bin/abc $HOME/bin/abc && chmod +x $HOME/bin/abc
cd util
ABC=$HOME/bin/abc nohup ../.venv/bin/python -u abc_recipes.py --until $UNTIL --jobs $(nproc) --commit-every 3 \
  >> $ST/run.log 2>&1 &
echo started pid $!
