#!/bin/sh
# Rehearse a release from committed HEAD without contacting either origin.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export EKG_SITE_ORIGIN=https://docs.invalid EKG_CONNECT_ORIGIN=https://pair.invalid
reject() {
    if python3 deploy/configure.py "$1" 2>/dev/null; then
        echo 'Unexpectedly accepted an unsafe build configuration' >&2
        exit 1
    fi
}
reject .
reject "$tmp"
for bad in '' http://docs.invalid https://user@docs.invalid https://docs.invalid:443 \
    https://docs.invalid/ 'https://docs.invalid?x' 'https://docs.invalid#x' \
    https://docs..invalid 'https://docs.invalid"$'; do
    (EKG_SITE_ORIGIN="$bad" reject "$tmp/source")
    (EKG_CONNECT_ORIGIN="$bad" reject "$tmp/source")
done
python3 deploy/configure.py "$tmp/source"
git diff --quiet HEAD
cd "$tmp/source"
blood pkg fetch
blood --frozen build --dev -o ./ekg
make test-built
sh tests/installer.sh
./ekg site
grep -qF "rel=\"canonical\" href=\"$EKG_SITE_ORIGIN/\"" dist/index.html
