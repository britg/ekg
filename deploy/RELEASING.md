# Releasing ekg

GitHub hosts source, issues, reviews and downloads. Run verification locally before opening a PR. Reserve cross-platform packaging for releases.

## Local checks

Use the [build prerequisites](../docs/setup.md#build-from-source). For fast feedback while editing, run `make quick ONLY=launch` or `make quick` for every end-to-end journey. Run `make ci` from a clean checkout after committing. It exports the current commit to temporary storage, checks the package layout, verifies the locked dependencies and runs `make check test`. Record the printed commit and platform on the PR.

For release configuration changes, run `PATH="$HOME/.blood/bin:$PATH" sh tests/configured.sh` in the clean checkout. It rehearses an export with reserved test hostnames. For the optional broker, follow [its own isolated HTTP checks](../connect/README.md#run-locally).

## Configure release builds

A normal checkout uses repository documentation and the GitHub release installer. Leave both variables unset for a standalone build. To produce a configured release, privately export both bare HTTPS origins with no credentials, ports, paths, query strings or trailing slashes.

- `EKG_SITE_ORIGIN` supplies the documentation, setup and installer links.
- `EKG_CONNECT_ORIGIN` supplies the optional account pairing service.
- `EKG_CONNECT_DEFAULT_MODES` optionally sets the sign-in choices offered by a fresh installation. Match the service’s `/v1/status`, for example `youtube:read` for a read-only YouTube beta. Use `none` to disable managed sign-in. Omitting it offers all supported modes. The service must still authorize every grant.

These addresses become public in the artifacts. Keep provider credentials in the service. The build never needs those credentials.

### Optional website login

For a hosted account service, set `EKG_LOGIN_ORIGIN` privately before running `deploy/configure.py` for the website. Use a bare HTTPS DNS origin with no credentials, port, path, query, fragment or trailing slash. The site's **Log in** link opens the root of that origin. Leave the variable unset to omit the link. Changing it requires a new export and build.

### Optional website analytics

Leave `EKG_BROWSER_ORIGIN` and `EKG_BROWSER_CODE` unset to build the site without analytics. To enable the choice, [register the exact site origin](../docs/web.md#connect-a-website) on your own collector. Use the default memory storage and leave request tracing and replay off. Set both variables for the website export only.

- `EKG_BROWSER_ORIGIN` is the collector’s bare HTTPS DNS origin. The exported site permits scripts and event posts to that exact origin.
- `EKG_BROWSER_CODE` is the public site code from registration. Use 1–23 ASCII letters, digits, underscores, dots or dashes, excluding `.` and `..`. Never supply an access key.

Check that a fresh visit and **Decline** on the Privacy page make no requests to the collector. Choose **Allow** there and confirm a page view with `ekg browser report --project PROJECT --code "$EKG_BROWSER_CODE"`. Visitors can change their choice under **Privacy → Site analytics**. Do Not Track and Global Privacy Control take precedence.

## Package a release

Start at the reviewed, merged commit on an Apple Silicon Mac with Xcode Command Line Tools, Python 3.9+ and a local Docker engine supporting Linux arm64 and amd64. OrbStack works. Verify the version bump in `package.blood`, `src/runtime/common.blood` and `site/install.sh` and [refresh the packaged skill](../site/README.md) before review.

```sh
git fetch origin main
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
make release
```

The command builds macOS arm64 natively and both Linux targets in disposable containers. The x86-64 package uses the ARM64 Blood compiler with the x64 target and runs under x86-64 emulation. Each target verifies the version, architecture, journeys, packaged skill and installer. The Mac build also checks the minimum OS and code signature. This does not notarize the binary.

A successful run prints a unique directory under `bin/releases/` containing three archives, the installer and SHA-256 checksums. Builds never upload files.

## Publish on demand

Review the destination from `gh repo view`. Run `make draft ASSETS=bin/releases/.../assets` using the exact relative directory printed by `make release` for the merged revision. This requires GitHub CLI release write access. The command checks main, the version, tag availability and all four file hashes before uploading the five assets. It creates an unpublished draft. It never replaces an existing release.

Review the draft, publish it when ready and download the public files into a fresh folder. Compare the downloaded checksums against the locally generated manifest. Then [verify the public setup prompt](agent-setup.md).

## Refresh the Docker release after publication

The archives include `deploy/`. Pinning a checksum inside the archive it describes would change the checksum. The image recipe in a release archive therefore points to the last verified release when it was packaged.

Once the new assets are public, update the two URLs, SHA-256 pins and version label in [release/Dockerfile](release/Dockerfile) and the [deployment guide](README.md#docker-from-a-release) in a follow-up PR. Use the verified public digests for `ekg-linux-x86_64.tar.gz` and `ekg-linux-arm64.tar.gz`. Review the Ubuntu image index pin when a base update is due.

After merging the release Dockerfile, update the standalone guide with its immutable commit URL and the SHA-256 digest of the Dockerfile itself. Run the documented commands outside the checkout.

Build each supported platform with `docker buildx build --platform linux/amd64 --load -t ekg:release-amd64 deploy/release` and the equivalent `arm64` command. Verify `ekg version`, then run the [local HTTPS rehearsal](README.md#local-https-rehearsal) with the release override and check a reader MCP request across a restart.

## Publish the website

Set `EKG_SITE_ORIGIN`, `EKG_CONNECT_ORIGIN`, `VERCEL_SCOPE` and `VERCEL_PROJECT` privately. Include [the login origin](#optional-website-login) if the site should link to hosted accounts. Publish only the newly generated static directory.

```sh
set -eu
build=$(mktemp -d)
python3 deploy/configure.py "$build/source"
(
  cd "$build/source"
  make build site-assets
  ./ekg site
  diff -u skills/ekg/SKILL.md dist/SKILL.md
  diff -ru skills/ekg/references dist/references
  cd dist
  vercel link --yes --scope "$VERCEL_SCOPE" --project "$VERCEL_PROJECT"
  vercel deploy --prod --yes --scope "$VERCEL_SCOPE"
  curl -fsS "$EKG_SITE_ORIGIN/SKILL.md" | diff -u SKILL.md -
  curl -fsS "$EKG_SITE_ORIGIN/install.sh" | diff -u install.sh -
)
```

Check the homepage, demo, setup prompt and link preview at the configured origin. Preserve existing aliases for older installers and agent instructions.
If login is enabled, follow **Log in** from the published homepage at desktop and phone widths and verify it reaches the intended sign-in page.
