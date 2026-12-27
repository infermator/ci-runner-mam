#!/usr/bin/env bash
# End of one job: store its full log and result privately. Prints one fixed line.
#   SHA, LABEL, RUN_DATE, RUN_KEY, LOG_REPO, LOG_KEY in the environment.
set -uo pipefail
result="$RUNNER_TEMP/result.json"
[ -f "$result" ] || printf '{"label":"%s","state":"error","steps_ok":0,"steps_run":0,"seconds":0,"reason":"job did not reach its steps"}\n' "$LABEL" >"$result"
touch "$RUNNER_TEMP/job.log"
# A log that could not be stored fails the job: a green result always has its evidence.
bash "$(dirname "$0")/push-log.sh" "$RUN_DATE" "$RUNNER_TEMP/job.log" "$LABEL-$RUN_KEY.log" "$result" "$LABEL-$RUN_KEY.json"
