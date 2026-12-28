# Releasing ekg

Every release ships verified binaries for all three supported platforms alongside the installer script and a combined `SHA256SUMS` file. Pull request checks run on dependable hosted Linux runners (`linux-x86_64` and `linux-arm64`), while full release packaging and Apple Silicon verification run via explicit `workflow_dispatch` (or the documented local Apple Silicon fallback when hosted macOS capacity is unavailable).

## Supported platform matrix

| Platform | Archive | Workflow artifact | Hosted runner | PR check | Runtime and Blood 0.0.25 constraints |
| --- | --- | --- | --- | --- | --- |
| `linux-x86_64` | `ekg-linux-x86_64.tar.gz` | `ekg-linux-x86_64` | `ubuntu-24.04` | Yes | Ubuntu 24.04 (glibc 2.27+, Clang 16+, `libcurl4-openssl-dev`, `BLOOD_CPU=generic`) |
| `linux-arm64` | `ekg-linux-arm64.tar.gz` | `ekg-linux-arm64` | `ubuntu-24.04-arm` | Yes | Ubuntu 24.04 arm64 (glibc 2.27+, Clang 16+, `libcurl4-openssl-dev`, `BLOOD_CPU=generic`) |
| `macos-arm64` | `ekg-macos-arm64.tar.gz` | `ekg-macos-arm64` | `macos-15` (default) or `macos-26` | Release dispatch only | Apple Silicon, macOS 15+ (`MACOSX_DEPLOYMENT_TARGET=15.0`, `BLOOD_CPU=generic`, Xcode Command Line Tools, system `libcurl`) |

Additional release assets published on GitHub Releases:

- `install.sh` (copied from [`site/install.sh`](../site/install.sh) at the release revision)
- `SHA256SUMS` (SHA-256 digests covering all three platform archives and `install.sh`)

### Runner and Blood constraints

- Blood `0.0.25` ships native compiler archives for `linux-x86_64`, `linux-arm64`, and `macos-arm64` (macOS 15.0 floor; `minos 15.0`). There is no Intel macOS compiler archive, so `macos-15-intel` and `macos-26-intel` runners are unsupported and Intel Macs must build from source.
- GitHub retired `macos-14`; `macos-15` and `macos-26` are the active standard GitHub-hosted Apple Silicon labels for public repositories. `macos-15` is the default release runner to match Blood's macOS 15 floor, and `macos-26` is selectable via `workflow_dispatch`.
- `ubuntu-24.04` and `ubuntu-24.04-arm` are standard GitHub-hosted Linux runners for public repositories and run on every pull request with `Build (linux-x86_64)` and `Build (linux-arm64)` check names.

## Pull request checks vs. release packaging

- **`pull_request`:** Runs `Build (linux-x86_64)` and `Build (linux-arm64)`. Verifies the pinned Blood SHA-256 digest, runs `blood --frozen check/lint/test/build`, runs the full executable smoke suite, and runs `sh tests/installer.sh` (verifying `SHA256SUMS` checksum validation and rejecting corrupt downloads or missing checksums). Skips release tarball packaging (`Package`) and artifact upload.
- **`workflow_dispatch`:** Runs all three targets (`targets=all`, `macos_runner=macos-15`) by default, packages `ekg-$PLATFORM.tar.gz`, verifies the packaged archive through `sh tests/installer.sh`, and uploads artifacts named `ekg-linux-x86_64`, `ekg-linux-arm64`, and `ekg-macos-arm64`.

## Release-revision checks

Before dispatching a release build, check out the exact release commit on a clean tree and verify version alignment:

```sh
git status --short
RELEASE_SHA=$(git rev-parse HEAD)
echo "Release commit: $RELEASE_SHA"
grep -n 'VERSION' common.blood
grep -n 'version:' package.blood
grep -n "version=" site/install.sh
```

Confirm all three version strings match `X.Y.Z` (and `package.blood` pins the expected Blood toolchain version), then dispatch the hosted release workflow on that exact ref:

```sh
gh workflow run build.yml --ref main
```

Inspect the completed run and verify that `headSha` matches `$RELEASE_SHA` and every platform job passed for that commit:

```sh
gh run view <run-id> --json headSha,conclusion,jobs
```

Never mix artifacts built from different commits in a single release.

## Fallback when hosted Apple Silicon runners are unavailable

Hosted GitHub Apple Silicon runners (`macos-15` and `macos-26`) can fail to acquire a VM under capacity constraints (`The job was not acquired by Runner of type hosted even after multiple attempts`). Because `.github/workflows/build.yml` uses `fail-fast: false`, both Linux jobs still finish and upload `ekg-linux-x86_64` and `ekg-linux-arm64`.

### 1. Optional hosted retry on the alternate Apple Silicon runner

Retry only `macos-arm64` on the other official Apple Silicon runner pool without rebuilding Linux:

```sh
gh workflow run build.yml --ref main -f targets=macos-arm64 -f macos_runner=macos-26
```

Verify the retry run's `headSha` still matches `$RELEASE_SHA`.

### 2. Local Apple Silicon Mac fallback

If hosted Apple Silicon runners remain unavailable, build, validate, and package `ekg-macos-arm64.tar.gz` on an Apple Silicon Mac (macOS 15+, Xcode Command Line Tools) from a clean checkout of `$RELEASE_SHA`:

1. Confirm the host architecture, clean working tree, and exact release commit:

   ```sh
   test "$(uname -s)/$(uname -m)" = "Darwin/arm64"
   git status --short
   git rev-parse HEAD
   ```

2. Use the pinned Blood `0.0.25` distribution (`blood-0.0.25-macos-arm64.tar.gz`, SHA-256 `d480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566`). Either confirm `blood --version` reports `0.0.25` from a verified install or download and verify it in a temporary directory:

   ```sh
   tmp_blood=$(mktemp -d)
   curl -fsSL --retry 3 \
     "https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-macos-arm64.tar.gz" \
     -o "$tmp_blood/blood.tgz"
   echo "d480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566  $tmp_blood/blood.tgz" \
     | shasum -a 256 -c -
   tar xzf "$tmp_blood/blood.tgz" -C "$tmp_blood"
   export PATH="$tmp_blood:$PATH"
   ```

3. Run the same frozen checks, tests, and portable build flags used by CI:

   ```sh
   export BLOOD_CPU=generic
   export MACOSX_DEPLOYMENT_TARGET=15.0
   blood --version
   blood pkg fetch
   blood --frozen check
   blood --frozen lint
   blood --frozen test
   blood --frozen build -o ./ekg
   ```

4. Confirm the binary targets Apple Silicon and macOS 15.0 minimum (`minos 15.0`):

   ```sh
   file ./ekg
   otool -l ./ekg | grep -A 3 LC_BUILD_VERSION
   ```

5. Run the executable smoke suite and skill check:

   ```sh
   ./ekg version
   ./ekg skill | diff -u skills/ekg/SKILL.md -
   sh tests/lifecycle.sh
   sh tests/status.sh
   sh tests/heartbeats.sh
   sh tests/reports.sh
   ```

6. Package `ekg-macos-arm64.tar.gz` and run the installer checksum and corruption checks against the packaged archive:

   ```sh
   tar czf ekg-macos-arm64.tar.gz ekg LICENSE licenses README.md skills/ekg
   sh tests/installer.sh
   ```

7. Record the fallback visibly in the release verification notes (release commit SHA, hosted Linux run URL, failed hosted macOS run URL if attempted, local macOS/Clang versions, and the `ekg-macos-arm64.tar.gz` SHA-256) so Apple Silicon validation is never silently skipped.

When using the local Mac fallback from the start, you can also dispatch Linux-only release artifacts with `gh workflow run build.yml --ref main -f targets=linux` instead of waiting on a congested hosted macOS queue.

## Assembling checksums and publishing

Collect all three platform archives for `$RELEASE_SHA` plus `site/install.sh` into a clean staging directory:

```sh
mkdir -p release-assets
gh run download <linux-or-full-run-id> -D release-assets/hosted
cp release-assets/hosted/ekg-linux-x86_64/ekg-linux-x86_64.tar.gz release-assets/
cp release-assets/hosted/ekg-linux-arm64/ekg-linux-arm64.tar.gz release-assets/
# Copy ekg-macos-arm64.tar.gz from hosted artifacts or the local Apple Silicon fallback:
cp release-assets/hosted/ekg-macos-arm64/ekg-macos-arm64.tar.gz release-assets/
cp site/install.sh release-assets/install.sh
```

Verify archive contents, generate `SHA256SUMS`, and verify all checksums before creating the GitHub release:

```sh
(
  cd release-assets
  for archive in ekg-linux-arm64.tar.gz ekg-linux-x86_64.tar.gz ekg-macos-arm64.tar.gz; do
    tar -tzf "$archive" >/dev/null
  done
  shasum -a 256 ekg-linux-arm64.tar.gz ekg-linux-x86_64.tar.gz ekg-macos-arm64.tar.gz install.sh > SHA256SUMS
  shasum -a 256 -c SHA256SUMS
)
```

Compare the 5 files in `release-assets` (`ekg-linux-arm64.tar.gz`, `ekg-linux-x86_64.tar.gz`, `ekg-macos-arm64.tar.gz`, `install.sh`, `SHA256SUMS`) against the platform matrix above before uploading them to the GitHub Release for tag `vX.Y.Z` at `$RELEASE_SHA`.
