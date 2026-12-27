# Sourced. Lets git use one deploy key, for one repository, for as long as this shell runs.
#   use_key KEY_TEXT   then: g <git arguments>
# The key goes to a 0600 file that is deleted when the shell ends. GitHub's host key is pinned.
use_key() {
  [[ -n ${1:-} ]] || { echo "key not configured"; exit 2; }
  _keys=$(mktemp -d "${RUNNER_TEMP:-/tmp}/key.XXXXXX")
  trap 'rm -rf "$_keys"' EXIT
  (umask 077; printf '%s\n' "$1" >"$_keys/key")
  echo 'github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl' >"$_keys/hosts"
}
g() {
  GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -i $_keys/key -o IdentitiesOnly=yes -o IdentityAgent=none -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$_keys/hosts -F /dev/null" \
    git -c credential.helper= "$@"
}
repo_ok() { [[ ${1:-} =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]]; }
sha_ok() { [[ ${1:-} =~ ^[0-9a-f]{40}$ ]]; }
