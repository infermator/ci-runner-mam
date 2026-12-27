#!/usr/bin/env bash
# Copies the result of one finished run to the tested commit, with the owner's own `gh` login, from the owner's machine.
#   publish-status.sh SOURCE_REPO RUN_ID
# The runner itself has no credential that can write to the source repository, so it can't mark a commit green.
set -euo pipefail
source=${1:?source repository} run=${2:?run id} self=${SELF_REPO:-infermator/ci-runner-mam}
read -r status url title < <(gh api "repos/$self/actions/runs/$run" -q '[.status, .html_url, .display_title] | @tsv')
sha=${title##* }
[[ $status == completed && $sha =~ ^[0-9a-f]{40}$ ]] || { echo "run is not finished, or names no commit"; exit 1; }
gh api "repos/$self/actions/runs/$run/jobs" -q '.jobs[] | select(.name | startswith("test")) | [(.name | capture("\\((?<l>[a-z-]+)").l), .conclusion] | @tsv' | while read -r label conclusion; do
  case $conclusion in success) state=success ;; failure) state=failure ;; *) state=error ;; esac
  gh api -X POST "repos/$source/statuses/$sha" -f state=$state -f context="remote-ci/$label" -f description="$conclusion on GitHub-hosted Linux" -f target_url="$url" -q '.context + ": " + .state'
done
