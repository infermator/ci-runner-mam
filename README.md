# CI runner

Runs the checks of one private repository on GitHub's free hosted Linux runners for public repositories. There is **no product code** here, only the plumbing. The private repository and the log repository are named only in encrypted secrets.

It follows the design of `ci-runner-a7`, and shares no key, secret or repository with it.

## How it works

1. **Start.** By hand only: `gh workflow run verify.yml -R infermator/ci-runner-mam -f sha=<40 hex characters> -f jobs=all`. There is no schedule and no `pull_request` trigger, so a fork never gets a secret.
2. **Source.** Each job fetches the exact commit with a read-only deploy key. The commit has to be on a branch of the source repository.
3. **Checks.** The jobs `checks` and `container` are defined in the source repository's own workflow file at that commit. `bin/run-job.py` runs their shell steps in order. Anything it doesn't support is an error, never a silent skip.
4. **Logs.** The public log shows one line per job: `<job>: pass|fail|error, steps N/M, Ns`. The full log goes to a private repository as `runs/<date>/<sha>/<job>-<run>-<attempt>.log`, with a `.json` result. A job whose log can't be stored fails. Logs older than 30 days are deleted weekly.
5. **Status.** `bin/publish-status.sh <source repository> <run id>` copies the result to the tested commit as `remote-ci/<job>`. It runs on the owner's machine with their own login.

## Secrets

| Secret | Value | Can do |
|---|---|---|
| `SOURCE_REPO` | `owner/name` of the source repository | |
| `SOURCE_KEY` | Private half of a deploy key of the source repository | Read that repository |
| `LOG_REPO` | `owner/name` of the private log repository | |
| `LOG_KEY` | Private half of a deploy key of the log repository | Read and write that repository |

To replace a key, make a new ed25519 pair, add the public half as a deploy key, set the secret, then delete the old deploy key.

## What to trust

The source's own code runs on the machine that later stores the log, so assume that it could read both keys. They reach nothing but the source it already has and its own logs. Only start commits that you trust, and never add a production secret here. No key here can change the source repository or its commit statuses.
