#!/bin/sh
# Validate a commit without reading ignored binaries, credentials or old site output.
set -eu
sha=$(git rev-parse HEAD)
clean() {
    if [ "$(git rev-parse HEAD)" != "$sha" ] || [ -n "$(git status --porcelain)" ]; then
        echo 'Commit your changes before validating a revision.' >&2
        exit 1
    fi
}
clean
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
src="$tmp/source"
export PATH="$HOME/.blood/bin:$PATH"
if [ "$1" = release ] && [ -n "${EKG_SITE_ORIGIN:-}${EKG_CONNECT_ORIGIN:-}${EKG_CONNECT_DEFAULT_MODES+x}" ]; then
    python3 deploy/configure.py --revision "$sha" "$src"
else
    mkdir "$src"
    git archive -o "$tmp/source.tar" "$sha"
    tar xf "$tmp/source.tar" -C "$src"
fi
bad=$(cd "$src" && find . -name '*.blood' ! -path './package.blood' ! -path './src/*')
if [ -n "$bad" ]; then echo "Move application sources under src/: $bad" >&2; exit 1; fi
if [ "$1" = ci ]; then
    (cd "$src" && blood pkg fetch && make check test BLOOD='blood --frozen')
    clean
    echo "Local checks passed for $sha on $(uname -sm)"
    exit
fi

test "$1" = release
if [ "$(uname -sm)" != 'Darwin arm64' ]; then
    echo 'Use Apple Silicon with Docker for the three-platform release.' >&2
    exit 1
fi
version=$(sed -n 's/^ *version: "\(.*\)"/\1/p' "$src/package.blood")
test -n "$version"
grep -qF "version='$version'" "$src/site/install.sh"
mkdir "$tmp/assets" "$tmp/compiler"
curl -fsSL --retry 3 https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-macos-arm64.tar.gz -o "$tmp/compiler.tgz"
(cd "$tmp" && echo 'd480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566  compiler.tgz' | shasum -a 256 -c -)
tar xzf "$tmp/compiler.tgz" -C "$tmp/compiler"

# Only release builds need Docker. Keep the test workspaces and output separate.
(
    cd "$src"
    trap 'docker image rm "ekg-verify:arm64-$$" >/dev/null 2>&1 || true' EXIT
    docker build --platform linux/arm64 --target verification -t "ekg-verify:arm64-$$" --iidfile "$tmp/arm64" .
    docker build --platform linux/amd64 --build-arg "COMPILER=ekg-verify:arm64-$$" \
        -f deploy/x86.Dockerfile --iidfile "$tmp/amd64" .
    for arch in arm64 amd64; do
        docker run --rm --platform "linux/$arch" -v "$src:/source:ro" -v "$tmp/assets:/out" \
            "$(cat "$tmp/$arch")" sh -ec 'cp -R /source/. /src/; sh deploy/package.sh "$1" /out' sh "$version"
    done
)
(
    cd "$src"
    export PATH="$tmp/compiler:$PATH" BLOOD_CC=/usr/bin/clang MACOSX_DEPLOYMENT_TARGET=15.0
    sh deploy/package.sh "$version" "$tmp/assets"
)
cp "$src/site/install.sh" "$tmp/assets/"
(
    cd "$tmp/assets"
    shasum -a 256 ekg-linux-arm64.tar.gz ekg-linux-x86_64.tar.gz ekg-macos-arm64.tar.gz install.sh > SHA256SUMS
    shasum -a 256 -c SHA256SUMS
)
clean
mkdir -p bin/releases
out=$(mktemp -d "bin/releases/v$version-$sha.XXXXXXXX")
mv "$tmp/assets" "$out/assets"
echo "Verified v$version from $sha in $out/assets"
