#!/bin/sh
set -eu
umask 077
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
bin=${EKG_TEST_BINARY:-./ekg}
accounts() {
    env -i PATH="$PATH" HOME="$tmp" EKG_HOME="$tmp" EKG_PROJECT=shop EKG_PAUSE_JOBS=1 "$bin" accounts "$@"
}
add() {
    repo=$1
    shift
    accounts add --network github --account "$repo" --actor "example/$repo" "$@"
}

add original >/dev/null
accounts remove --account original >/dev/null
# The limit is shared across projects on the collector.
i=1
while [ "$i" -le 99 ]; do
    add "repo-$i" --project other >/dev/null
    i=$((i + 1))
done
add current >/dev/null
for profile in new original; do
    if add "$profile" >"$tmp/rejected"; then
        echo "Unexpectedly connected $profile at capacity" >&2
        exit 1
    fi
    grep -q 'Disconnect a profile before adding another' "$tmp/rejected"
done
add current --sync-minutes 15 >/dev/null
accounts list >"$tmp/active"
grep -q '"count":1,' "$tmp/active"
grep -q '"id":"current"' "$tmp/active"
grep -q '"sync_minutes":15,' "$tmp/active"
accounts remove --account current >/dev/null
add original >/dev/null
accounts list | grep -q '"id":"original"'
echo 'Active profile limit, settings updates and reconnection verified'
