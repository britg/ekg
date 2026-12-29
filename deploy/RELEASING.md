# Releasing ekg

[Build ekg](https://github.com/britg/ekg/blob/main/.github/workflows/build.yml) builds, packages and verifies Linux x86-64 and arm64 on pull requests. A manual run also builds Apple Silicon and uploads the requested archives. Each job checks the pinned Blood download before compiling. The [hosted runner list](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) identifies native arm64 labels.

After publishing, [verify the public setup prompt](agent-setup.md) in a clean directory. Check the installed skill, both MCP transports, a real request, a public audience baseline and a second setup run with the same credentials.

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

The GitHub repository stays at `britg/ekg`. Production is the `ekg` project in Vercel's `tavernpunk` team. From a clean checkout of the merged commit, generate and deploy only the static site.

```sh
(
  set -eu
  make build site-assets
  ./ekg site
  diff -u skills/ekg/SKILL.md dist/SKILL.md
  cd dist
  vercel link --yes --scope tavernpunk --project ekg
  vercel deploy --prod --yes --scope tavernpunk
  curl -fsS https://ekg.sh/SKILL.md | diff -u SKILL.md -
  curl -fsS https://ekg.sh/install.sh | diff -u install.sh -
)
```

Check the [homepage](https://ekg.sh/), [demo](https://ekg.sh/demo) and the setup prompt. Preserve existing Vercel aliases for older installers and agent instructions.
