#!/bin/sh
# Exercise the release installer against a local fixture, including corrupt and incomplete archives.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
mkdir -p "$tmp/mock" "$tmp/snapshot"
export EKG_INSTALL_DIR="$tmp/bin with spaces"
export FIXTURE_DIR="$tmp/snapshot"
export PATH="$tmp/mock:$PATH"
cat > "$tmp/mock/curl" <<'MOCK'
#!/bin/sh
set -eu
while [ "$1" != '-o' ]; do shift; done
case "$3" in
    https://github.com/britg/ekg/releases/download/v*/SHA256SUMS|https://github.com/britg/ekg/releases/download/v*/ekg-*.tar.gz)
        cp "$FIXTURE_DIR/${3##*/}" "$2" ;;
    *) exit 1 ;;
esac
MOCK
chmod +x "$tmp/mock/curl"
case "$(uname -s)/$(uname -m)" in
    Darwin/*) platform=macos-arm64 ;;
    Linux/aarch64|Linux/arm64) platform=linux-arm64 ;;
    Linux/*) platform=linux-x86_64 ;;
esac
name="ekg-$platform.tar.gz"
if [ -n "${EKG_TEST_ARCHIVE:-}" ]; then cp "$EKG_TEST_ARCHIVE" "$FIXTURE_DIR/$name"
else tar czf "$FIXTURE_DIR/$name" ekg
fi
(
    cd "$FIXTURE_DIR"
    if command -v sha256sum >/dev/null; then sha256sum "$name"
    else shasum -a 256 "$name"
    fi > SHA256SUMS
)
sh site/install.sh
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
printf 'damaged' >> "$FIXTURE_DIR/$name"
if sh site/install.sh; then echo 'Installed a damaged archive' >&2; exit 1; fi
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
echo 'no checksum' > "$FIXTURE_DIR/SHA256SUMS"
if sh site/install.sh; then echo 'Installed without a checksum' >&2; exit 1; fi
cmp ./ekg "$EKG_INSTALL_DIR/ekg"
echo 'Installer verified'
