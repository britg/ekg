# Releasing ekg

[Build ekg](https://github.com/britg/ekg/blob/main/.github/workflows/build.yml) builds, packages and verifies Linux x86-64 and arm64 on pull requests. A manual run also builds Apple Silicon and uploads the requested archives. Each job checks the pinned Blood download before compiling. The [hosted runner list](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) identifies native arm64 labels.

After publishing, [verify the public setup prompt](agent-setup.md) in a clean directory. Check the installed skill, both MCP transports, a real request, a public audience baseline and a second setup run with the same credentials.

## Configure release builds

A normal checkout uses the repository docs, raw setup skill and GitHub release installer. No operator settings are needed. The manual workflow on `main` uses the **release** GitHub Actions environment. Restrict that environment to reviewed releases from `main` and add these environment secrets there.

- `EKG_SITE_ORIGIN` supplies the public documentation, setup and installer links.
- `EKG_CONNECT_ORIGIN` supplies the hosted connection endpoint for builds with account pairing.

Both must be `https://` followed by a DNS hostname only. Omit credentials, ports, paths, trailing slashes, queries and fragments. The resulting URLs are public in the artifacts. Never put credentials in either value. Pull requests build the source defaults and rehearse configuration with reserved test names, without the release environment.

For a local release or website build, export the same two variables from your private environment. Run this from the merged checkout with [build prerequisites](../docs/setup.md#build-from-source) and Python 3.9+. The script extracts `git archive HEAD` into a new directory outside the checkout. Uncommitted edits are excluded. Use a fresh export whenever a setting or revision changes.

```sh
set -eu
build=$(mktemp -d)
python3 deploy/configure.py "$build/source"
(
  cd "$build/source"
  make check test
  make site-assets && ./ekg site
  diff -u skills/ekg/SKILL.md dist/SKILL.md
)
```

Keep `$build` in this shell for the publishing steps. Remove the temporary directory when finished. For a local rehearsal with no operator settings, put Blood on PATH and run `sh tests/configured.sh` from a clean checkout.

## Pin the release revision

Start with a clean checkout of the merged release commit. Compare the version in [`src/runtime/common.blood`](https://github.com/britg/ekg/blob/main/src/runtime/common.blood), `package.blood` and `site/install.sh`.

```sh
test -z "$(git status --porcelain)"
RELEASE_SHA=$(git rev-parse HEAD)
gh workflow run build.yml --ref main
```

Check the run’s head SHA against `$RELEASE_SHA` before downloading any artifacts. Use `gh run view "$RUN_ID" --json headSha,conclusion,jobs` with the actual run ID. Each target must pass at that same commit. A newer push to main can change what a manual dispatch builds.

The default targets are `linux-x86_64`, `linux-arm64` and `macos-arm64`. To retry only the Apple Silicon job on another hosted image, use `gh workflow run build.yml --ref main -f targets=macos-arm64 -f macos_runner=macos-26`. The default Apple runner is `macos-15`. A Linux-only run accepts `-f targets=linux`.

## If no hosted Mac is available

Use an Apple Silicon Mac with macOS 15 or later and Xcode Command Line Tools. Verify the Blood 0.0.25 archive against the macOS SHA-256 digest in the workflow and put the verified compiler on PATH. Use a clean checkout at `$RELEASE_SHA`.

```sh
set -eu
test "$(uname -s)/$(uname -m)" = Darwin/arm64
test "$(git rev-parse HEAD)" = "$RELEASE_SHA"
test -z "$(git status --porcelain)"
build=$(mktemp -d)
python3 deploy/configure.py "$build/source"
cd "$build/source"
export BLOOD_CPU=generic BLOOD_CC=/usr/bin/clang MACOSX_DEPLOYMENT_TARGET=15.0
blood --version
blood pkg fetch
blood --frozen check
blood --frozen lint
blood --frozen build -o ./ekg
./ekg version
./ekg skill | diff -u skills/ekg/SKILL.md -
make test-built
file ./ekg
otool -l ./ekg | grep -A 3 LC_BUILD_VERSION
codesign --verify --strict ./ekg
export COPYFILE_DISABLE=1
tar czf ekg-macos-arm64.tar.gz ekg LICENSE licenses README.md docs deploy skills/ekg
EKG_TEST_ARCHIVE=ekg-macos-arm64.tar.gz sh tests/installer.sh
```

Confirm the binary is arm64 with a minimum macOS version of 15.0. Record the fallback, signing status, host and compiler versions and hosted run URLs in the release notes. Local signature verification does not establish notarization.

## Publish and check

Download each verified archive into an empty staging directory. Copy `site/install.sh` from the same revision. From the staging directory run the following commands.

```sh
set -eu
for archive in ekg-linux-arm64.tar.gz ekg-linux-x86_64.tar.gz ekg-macos-arm64.tar.gz
do
    tar tzf "$archive" | grep -x ekg
done
shasum -a 256 ekg-*.tar.gz install.sh > SHA256SUMS
shasum -a 256 -c SHA256SUMS
```

Publish the three archives, `install.sh` and `SHA256SUMS` at the verified commit. Download the public files and check their digests before deploying the matching site. Install into an empty directory and confirm the installed version and MCP setup.

## Refresh the Docker release after publication

The archives include `deploy/`. Pinning a checksum inside the archive it describes would change the checksum. The image recipe in a release archive therefore points to the last verified release when it was packaged.

Once the new assets are public, update the two URLs, SHA-256 pins and version label in [release/Dockerfile](release/Dockerfile) and the [deployment guide](README.md#docker-from-a-release) in a follow-up PR. Use the verified public digests for `ekg-linux-x86_64.tar.gz` and `ekg-linux-arm64.tar.gz`. Review the Ubuntu image index pin when a base update is due.

After merging the release Dockerfile, update the standalone guide with its immutable commit URL and the SHA-256 digest of the Dockerfile itself. Run the documented commands outside the checkout.

Build each supported platform with `docker buildx build --platform linux/amd64 --load -t ekg:release-amd64 deploy/release` and the equivalent `arm64` command. Verify `ekg version`, then run the [local HTTPS rehearsal](README.md#local-https-rehearsal) with the release override and check a reader MCP request across a restart.

## Publish the website

Generate the configured site at the verified release revision using [Configure release builds](#configure-release-builds). Publish only `$build/source/dist` to a static host with clean URLs and the headers in [vercel.json](https://github.com/britg/ekg/blob/main/site/vercel.json). For Vercel, set `VERCEL_SCOPE` and `VERCEL_PROJECT` privately and verify the destination before publishing.

```sh
(
  set -eu
  cd "$build/source/dist"
  vercel link --yes --scope "$VERCEL_SCOPE" --project "$VERCEL_PROJECT"
  vercel deploy --prod --yes --scope "$VERCEL_SCOPE"
  curl -fsS "$EKG_SITE_ORIGIN/SKILL.md" | diff -u SKILL.md -
  curl -fsS "$EKG_SITE_ORIGIN/install.sh" | diff -u install.sh -
)
```

Check the homepage, `/demo`, setup prompt and canonical links at the configured origin. Preserve existing aliases for older installers and agent instructions.
