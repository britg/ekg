#!/bin/sh
# Bootstrap a checksum-verified native ekg release. No elevated privileges required.
set -eu

install_ekg() (
    umask 077
    version='0.10.0'
    exe_dir=${EKG_INSTALL_DIR:-"$HOME/.local/bin"}
    case "$exe_dir" in
        /*) ;;
        *) echo 'ekg requires an absolute EKG_INSTALL_DIR' >&2; exit 1 ;;
    esac
    case "$(uname -s)/$(uname -m)" in
        Darwin/arm64) platform=macos-arm64 ;;
        Darwin/x86_64)
            if [ "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" = 1 ]; then
                platform=macos-arm64
            else
                echo 'Build ekg from source for Intel macOS.' >&2
                exit 1
            fi ;;
        Linux/aarch64|Linux/arm64) platform=linux-arm64 ;;
        Linux/x86_64|Linux/amd64) platform=linux-x86_64 ;;
        *) echo 'No native ekg release for this platform. See https://github.com/britg/ekg' >&2; exit 1 ;;
    esac
    for util in curl tar awk mktemp; do
        command -v "$util" >/dev/null || { echo "Missing dependency: $util" >&2; exit 1; }
    done
    if command -v sha256sum >/dev/null; then checksum=sha256sum
    elif command -v shasum >/dev/null; then checksum=shasum
    else echo 'Install sha256sum or shasum to verify the release.' >&2; exit 1
    fi
    mkdir -p "$exe_dir"
    if [ -d "$exe_dir/ekg" ] || [ -L "$exe_dir/ekg" ]; then
        echo "Refusing to replace a directory or symlink at $exe_dir/ekg" >&2
        exit 1
    fi
    tmp=$(mktemp -d "$exe_dir/.ekg-install.XXXXXXXX")
    trap 'rm -rf "$tmp"' EXIT
    trap 'exit 1' HUP INT TERM
    release="https://github.com/britg/ekg/releases/download/v$version"
    name="ekg-$platform.tar.gz"
    echo "Downloading ekg $version for $platform" >&2
    curl -qfsSL --proto '=https' --proto-redir '=https' --retry 3 -o "$tmp/checksums" "$release/SHA256SUMS"
    expected=$(awk -v name="$name" '$2 == name { print $1 }' "$tmp/checksums")
    if [ "${#expected}" != 64 ]; then echo "Missing checksum for $name" >&2; exit 1; fi
    curl -qfsSL --proto '=https' --proto-redir '=https' --retry 3 -o "$tmp/release" "$release/$name"
    if [ "$checksum" = sha256sum ]; then actual=$(sha256sum < "$tmp/release")
    else actual=$(shasum -a 256 < "$tmp/release")
    fi
    if [ "${actual%% *}" != "$expected" ]; then
        echo "Checksum mismatch for $name" >&2
        exit 1
    fi
    tar -xzOf "$tmp/release" ekg > "$tmp/ekg"
    chmod 755 "$tmp/ekg"
    if [ "$("$tmp/ekg" version)" != "ekg $version" ]; then
        echo 'Cannot run the downloaded binary. Check the system architecture, libc and libcurl.' >&2
        exit 1
    fi
    mv -f "$tmp/ekg" "$exe_dir/ekg"
    echo "Installed ekg $version at $exe_dir/ekg" >&2
    case ":$PATH:" in
        *":$exe_dir:"*) ;;
        *) echo "Add $exe_dir to PATH or use the full path." >&2 ;;
    esac
)
install_ekg
