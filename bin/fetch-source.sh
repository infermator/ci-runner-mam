#!/usr/bin/env bash
# Fetch the source at one exact commit into DEST. No credential stays behind.
#   SOURCE_REPO, SOURCE_KEY, SHA in the environment; usage: fetch-source.sh DEST LOGFILE
# Only a commit that is on a branch of the source repository is accepted. Git's own output goes to LOGFILE.
set -uo pipefail
. "$(dirname "$0")/git-key.sh"
dest=${1:?dest} log=${2:?log}
sha_ok "${SHA:-}" || { echo "invalid commit id"; exit 2; }
repo_ok "${SOURCE_REPO:-}" || { echo "source not configured"; exit 2; }
use_key "${SOURCE_KEY:-}"
(
  set -e
  mkdir -p "$dest"
  cd "$dest"
  git init -q
  g fetch -q --no-recurse-submodules "git@github.com:${SOURCE_REPO}.git" '+refs/heads/*:refs/remotes/origin/*'
  test -n "$(git branch -r --contains "$SHA")"
  git checkout -q --detach "$SHA"
  test "$(git rev-parse HEAD)" = "$SHA"
) >>"$log" 2>&1 || { echo "source fetch failed"; exit 1; }
echo "source fetched"
