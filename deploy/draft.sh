#!/bin/sh
# Explicit upload of the exact local package set. Never publish or replace a release.
set -eu
sha=$(git rev-parse HEAD)
git diff --quiet HEAD || { echo "Commit changes before uploading." >&2; exit 1; }
version=$(sed -n 's/^ *version: "\(.*\)"/\1/p' package.blood)
tag="v$version"
assets=${ASSETS:-}
assets=${assets%/}
case "$assets" in
    bin/releases/"$tag-$sha".*/assets) ;;
    *) echo 'Set ASSETS to the relative directory printed by make release for this commit.' >&2; exit 1 ;;
esac
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
test "$sha" = "$(gh api "repos/$repo/commits/main" --jq .sha)" || {
    echo 'Only the current main commit can be uploaded.' >&2
    exit 1
}
existing=$(git ls-remote --tags origin "refs/tags/$tag")
if [ -n "$existing" ]; then
    echo "Tag $tag already exists." >&2
    exit 1
fi
cd "$assets"
set -- ekg-linux-arm64.tar.gz ekg-linux-x86_64.tar.gz ekg-macos-arm64.tar.gz install.sh
hashes=$(shasum -a 256 "$@")
printf '%s\n' "$hashes" | diff -u SHA256SUMS -
gh release create "$tag" --repo "$repo" --target "$sha" --draft --generate-notes "$@" SHA256SUMS
