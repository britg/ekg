#!/bin/sh
# Rehearse a release from committed HEAD without contacting the configured origins.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export EKG_SITE_ORIGIN=https://docs.invalid EKG_CONNECT_ORIGIN=https://pair.invalid
export EKG_CONNECT_DEFAULT_MODES=youtube:read
unset EKG_BROWSER_ORIGIN EKG_BROWSER_CODE EKG_LOGIN_ORIGIN
reject() {
    if python3 deploy/configure.py "$1" 2>/dev/null; then
        echo 'Unexpectedly accepted an unsafe build configuration' >&2
        exit 1
    fi
}
reject .
reject "$tmp"
for bad in '' http://docs.invalid https://user@docs.invalid https://docs.invalid:443 \
    https://docs.invalid/ https://docs.invalid/login 'https://docs.invalid?x' 'https://docs.invalid#x' \
    https://docs..invalid 'https://docs.invalid"$'; do
    (EKG_SITE_ORIGIN="$bad" reject "$tmp/source")
    (EKG_CONNECT_ORIGIN="$bad" reject "$tmp/source")
    (EKG_LOGIN_ORIGIN="$bad" reject "$tmp/source")
    (EKG_BROWSER_ORIGIN="$bad" EKG_BROWSER_CODE=docs reject "$tmp/source")
done
(EKG_BROWSER_CODE=docs reject "$tmp/source")
(EKG_BROWSER_ORIGIN=https://metrics.invalid reject "$tmp/source")
for bad in '' 'youtube:read x:typo' 'none x:publish' 'x:read"'; do
    (EKG_CONNECT_DEFAULT_MODES="$bad" reject "$tmp/source")
done
for bad in '' . .. 'a/b' 'a?b' 'a"b' 'a b' 123456789012345678901234; do
    (EKG_BROWSER_ORIGIN=https://metrics.invalid EKG_BROWSER_CODE="$bad" reject "$tmp/source")
done
login=https://account.invalid
EKG_LOGIN_ORIGIN="$login" python3 deploy/configure.py "$tmp/source"
git diff --quiet HEAD
cd "$tmp/source"
blood pkg fetch
blood --frozen build --dev -o ./ekg
(
    export HOME="$tmp" EKG_HOME="$tmp/collector"
    unset EKG_CONNECT_MODES
    ./ekg oauth --project shop --network youtube | python3 -c '
import json, sys
guide = json.load(sys.stdin)
assert guide["connect_url"].endswith("&pair=youtube") and guide["read_scopes"] and not guide["scopes"]'
    ./ekg oauth --project shop --network x | grep -qF '&network=x'
    EKG_CONNECT_MODES=x:read ./ekg oauth --project shop --network x | grep -qF '&pair=x'
)
make test-built
sh tests/installer.sh
./ekg site
grep -qF "rel=\"canonical\" href=\"$EKG_SITE_ORIGIN/\"" dist/index.html
sed -n '/<nav aria-label="Main">/,/<\/nav>/p' dist/index.html | grep -qF "href=\"$login/\">Log in"
