#!/bin/sh
# Run in a disposable source export on the target OS.
set -eu
version=$1
out=$2
export BLOOD_CPU=generic COPYFILE_DISABLE=1
case "$(uname -sm)" in
    'Darwin arm64') platform=macos-arm64; set -- ;;
    'Linux aarch64') platform=linux-arm64; set -- ;;
    'Linux x86_64') platform=linux-x86_64; set -- --target linux-x64 ;;
    *) echo 'Unsupported release host' >&2; exit 1 ;;
esac
echo "Building $platform"
blood --version
blood pkg fetch
blood --frozen check
blood --frozen lint
blood --frozen build "$@" -o ./ekg
test "$(./ekg version)" = "ekg $version"
case "$platform" in
    macos-arm64)
        codesign --verify --strict ./ekg
        otool -l ./ekg | grep -q 'minos 15\.0$' ;;
    linux-arm64) readelf -h ./ekg | grep -q 'Machine:.*AArch64' ;;
    linux-x86_64) readelf -h ./ekg | grep -q 'Machine:.*X86-64' ;;
esac
archive="$out/ekg-$platform.tar.gz"
tar czf "$archive" ekg LICENSE licenses README.md docs deploy skills/ekg
make test-built
EKG_TEST_ARCHIVE="$archive" sh tests/installer.sh
