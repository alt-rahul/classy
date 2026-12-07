#!/bin/bash
# Run a short command while my own background engine processes are paused (SIGSTOP/SIGCONT), so that only one core is used.
# Only engine processes started from the p1 scratchpad bin dir (triwalk_ref, triwalk_new, tw_p1, tw_p1_run*) are paused;
# with --cpu they do not accrue CPU time while stopped, and VIRT builds are unaffected.  usage: pause_run.sh CMD...
PIDS=$(pgrep -f "^/tmp/claude-0/[^ ]*/scratchpad/p1/bin/(triwalk_ref|triwalk_new|tw_p1|tw_p1_run[A-Za-z0-9_]*) ")
[ -n "$PIDS" ] && kill -STOP $PIDS
"$@"; rc=$?
[ -n "$PIDS" ] && kill -CONT $PIDS
exit $rc
