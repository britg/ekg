# Run ekg on a persistent host

One ekg process runs the collector, private dashboard, MCP server and workers. The optional [Compose file](compose.yaml) runs a release or source build, stores its data in a named volume and adds [Caddy](https://caddyserver.com/docs/running#docker-compose) for HTTPS. A standalone [systemd user service](ekg.service) is also included. If you are moving an existing OpenTelemetry project from Maple, follow the [reversible Maple cutover guide](from-maple.md).

Before a busy launch, [measure ingestion, report latency and disk usage together](capacity.md). The guide includes a disposable collector exercise and two reference workloads.

## Docker from a release

Use this path to run ekg on a small Linux host without compiling Blood. It requires Docker with BuildKit. The [release Dockerfile](release/Dockerfile) downloads the [0.18.0 archive](https://github.com/britg/ekg/releases/tag/v0.18.0) for Linux x86-64 or arm64 and checks its SHA-256 digest against the value pinned in this checkout. The image runs as user 10001. It needs a writable `/data` volume for credentials, SQLite and media.

### Standalone install from any directory

First check `docker ps -a` and `docker volume ls`. Reuse the intended container and its volume. If stopped, run `docker start ekg` with its actual name, then skip to the checks below. Never start a second writer on the same volume. Verify the effective project before sending data.

For a **new** install, replace `orbit` and choose an unused local port. This example requires Docker with BuildKit, curl and either sha256sum or shasum. It needs no checkout, local ekg binary or Blood compiler. The immutable Dockerfile pins both Linux release archives.

```sh
(
  set -eu
  recipe=$(mktemp)
  trap 'rm -f "$recipe"' EXIT
  curl -fsSL https://raw.githubusercontent.com/britg/ekg/cab5d8c0aeeafeea242df53d20ceacb8d4515641/deploy/release/Dockerfile -o "$recipe"
  digest=7c48c51cee9838f0808aeaf79af24d5b9f7d9c3404a3b7274e4a85e311045654
  if command -v sha256sum >/dev/null; then
    echo "$digest  $recipe" | sha256sum -c -
  else
    echo "$digest  $recipe" | shasum -a 256 -c -
  fi
  docker build -t ekg:0.17.0 - < "$recipe"
  docker volume create ekg-data
  docker run -d --name ekg --restart unless-stopped --read-only --cap-drop ALL \
    --security-opt no-new-privileges --tmpfs /tmp:mode=1777,noexec,nosuid,size=64m \
    -e EKG_PROJECT=orbit -p 127.0.0.1:7331:7331 -v ekg-data:/data ekg:0.17.0
)
```

### Connect from the Docker host

```sh
docker port ekg 7331/tcp
docker exec ekg ekg version
docker exec ekg ekg doctor --json
```

Wait for startup and confirm `running`, `listener.same_database` and `setup.project`. Use the **published** address from `docker port` on the host. For `127.0.0.1:17331:7331`, use `http://127.0.0.1:17331` for the dashboard, MCP and OTLP/HTTP exporter. Doctor and environment snippets inside the container see port 7331 and container paths. Leave the internal port unchanged. Use HTTPS for a remote collector.

- **Owner** signs into the dashboard. Give the user the plain URL (`http://127.0.0.1:7331/` by default). On macOS the user can run `docker exec ekg ekg key owner | tr -d '\r\n' | pbcopy` privately, paste into the login form and clear the clipboard. Elsewhere use a private terminal and a trusted credential manager. Never put credentials in a link, transcript or agent output.
- **Reader** authorizes inspection over MCP. Configure Streamable HTTP at `http://127.0.0.1:7331/mcp/setup` with a Bearer credential from the client's private secret store. A reader cannot sign into the dashboard. For stdio use `docker exec -i ekg ekg mcp --profile setup --read-only` as the host command without a TTY. This uses the existing volume and starts no second collector. Either way, call `ekg_setup_status` with the intended project.
- **Ingest** is the only key for the application exporter. Pass it privately via the app's secret store. Keep it out of browser bundles.

For a host-side connectivity check set the published URL below. Run in a private shell with tracing disabled. curl reads the header from stdin so no key appears in the command line.

```sh
origin=http://127.0.0.1:7331
ekg_header() {
  printf 'Authorization: Bearer '
  docker exec ekg ekg key "$1" | tr -d '\r\n'
  printf '\n'
}
ekg_header reader | curl -fsS -H @- -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ekg_setup_status","arguments":{"project":"orbit"}}}' "$origin/mcp/setup"
ekg_header ingest | curl -fsS -H @- -H 'Content-Type: application/json' -H 'X-Ekg-Project: orbit' \
  -d '{"resourceSpans":[]}' "$origin/v1/traces"
```

Expect a successful setup result and an empty OTLP response (`{}`). This empty export checks routing and authentication without creating signals or an extra project. It does not prove application instrumentation. On a fresh install the trace step remains pending. Use the real app and the original trace verification arguments next.

Stop and start the container with `docker stop ekg` and `docker start ekg`. Reuse `ekg-data` when replacing it.

For a public hostname, **use the Compose instructions below instead of starting a second collector**. Choose one deployment for a project. The standalone Docker command and Compose create different volumes by default.

Before replacing a standalone container, stop it and keep a private copy of its volume. The commands below keep the old container stopped.

```sh
(
  set -eu
  umask 077
  mkdir -p "$HOME/ekg-backups"
  backup=$(mktemp "$HOME/ekg-backups/ekg-XXXXXXXX")
  docker stop ekg
  docker run --rm --network none -v ekg-data:/data:ro --entrypoint tar ekg:0.17.0 -C /data -czf - . > "$backup"
  tar -tzf "$backup" >/dev/null
  printf 'Backed up to %s\n' "$backup"
)
```

For Compose, follow the [Compose backup steps](#docker-compose-volume-archives) instead. Keep the previous version tag, checkout and matching configuration. For Compose, save the current image with `docker tag "$(docker compose images -q ekg)" "ekg:rollback-$(date +%Y%m%d-%H%M%S)"` in `deploy` before rebuilding. Use the previous checkout if you need to rebuild the previous version. Review the release notes and verify the pinned version before replacing the container. Start with `EKG_PAUSE_JOBS=1` to review pending work. To roll back after a migration, stop the new process and restore the matching backup to a fresh volume with the earlier image. Reconcile deliveries before resuming jobs.

## Public HTTPS with Docker Compose

Use a Linux host with Docker Compose v2 or later, a hostname with DNS pointing to this host and inbound TCP ports 80 and 443. Forward UDP 443 for HTTP/3 if desired. Choose a dedicated hostname. Caddy manages its [certificates and redirects](https://caddyserver.com/docs/automatic-https/). Only the proxy publishes host ports.

From the repository root, create `deploy/.env` with the public hostname, a project slug and retention. Set `EKG_DOMAIN` to the name only. Keep tokens out of this file.

```dotenv
EKG_DOMAIN=ekg.example.org
EKG_PROJECT=orbit
EKG_RETENTION_DAYS=30
EKG_PUBLIC_STATUS=0
EKG_PAUSE_JOBS=0
```

Choose the build in `deploy/.env`. On Linux, add one of the following lines for a verified release. Leave `COMPOSE_FILE` unset to compile the source checkout using the root Dockerfile.

| Transport | Setting |
| --- | --- |
| HTTPS and OTLP/HTTP | `COMPOSE_FILE=compose.yaml:compose.release.yaml` |
| Also accept OTLP/gRPC | `COMPOSE_FILE=compose.yaml:compose.release.yaml:compose.grpc.yaml` |

The [release override](compose.release.yaml) changes only the build context. Caddy, the data volume and operating settings stay the same. Run from the `deploy` directory.

```sh
cd deploy
docker compose config --quiet
docker compose up --build --wait -d
docker compose exec -T ekg ekg doctor --json
curl --fail https://ekg.example.org/healthz
```

The collector initializes separate keys under `/data/.ekg` on first start. The database is `/data/ekg.sqlite`. Production retains both inside the `collector` volume. Caddy keeps its own state in `caddy-data` and `caddy-config`. Preserve those volumes across upgrades.

### Optional OTLP over gRPC

With the release and gRPC setting above, keep using `docker compose` without `-f`. Verify the exporter address with `docker compose exec -T ekg ekg otel --stack python --protocol grpc --source api`. Explicit file arguments replace `COMPOSE_FILE`.

For a source build, use both files to serve gRPC and HTTP on the same HTTPS hostname. Run these commands from `deploy`.

```sh
docker compose -f compose.yaml -f compose.grpc.yaml up --build --wait -d
docker compose -f compose.yaml -f compose.grpc.yaml exec -T ekg ekg doctor --json
docker compose -f compose.yaml -f compose.grpc.yaml exec -T ekg ekg otel --stack python --protocol grpc --source api
```

For this source build, keep both `-f` arguments on subsequent Compose commands. Caddy routes the trace, log and metric Export methods over HTTP/2 to an internal listener. Only Caddy publishes host ports. Export to `https://ekg.example.org` without a path, set `OTEL_EXPORTER_OTLP_PROTOCOL=grpc` and supply the ingest key through a secret manager. Use lowercase metadata names, for example `authorization=Bearer%20<ingest-key>,x-ekg-project=orbit`. The normal HTTP collector and browser endpoint remain available. Use the HTTP health check for readiness.

For standalone deployments, `EKG_GRPC_PORT=4317` enables cleartext HTTP/2 on the same bind address as HTTP. The default is loopback. For remote clients keep this port private behind a trusted TLS proxy with gRPC support and set `EKG_GRPC_ORIGIN=https://ekg.example.org` before starting ekg. Never expose the cleartext port to the public internet. The listener accepts unary OTLP exports with `identity` or `gzip` compression up to 4 MiB decoded (`deflate` and `zstd` are supported on OTLP/HTTP only). Leave `EKG_GRPC_PORT` unset to disable gRPC.

### Sign in and connect an agent

On your private terminal run `docker compose exec -T ekg ekg key owner`, then use that key to sign in at your hostname. For an agent, transfer the reader key directly into the client's secret store. Start on `https://ekg.example.org/mcp/setup`. Use `/mcp/pulse` for daily checks or `/mcp` for the full tool catalog. Use the owner key only for intended changes. Export the ingest key from the secret store into the app's instrumentation environment. Send OTLP/HTTP to the same HTTPS origin and select a project with `X-Ekg-Project`.

Agents should keep key output out of chat, terminal captures and command arguments. On the collector host, an interactive Bash session can connect a private account after registration.

```bash
read -rs -p 'Account token › ' ACCOUNT_TOKEN
printf '%s' "$ACCOUNT_TOKEN" | docker compose exec -T ekg ekg secret set community --stdin
unset ACCOUNT_TOKEN
```

The project argument selects data. Authorization keys are instance-wide. Give unrelated owners separate deployments. The public marketing site does not proxy personal telemetry. `/healthz` reports process readiness. The Compose example uses `EKG_PUBLIC_STATUS=0` to disable anonymous status reports. Use `pages` to let owners publish [selected components](../docs/monitoring.md#publish-a-status-page) at `/status/{slug}` and `/status/{slug}.json`. A draft stays private until approved. A bare ekg process defaults to `pages`. Mode `1` also exposes all active monitor names and results for the default project at `/status` and `/status.json`.

## Public website capture

Register each exact website origin with `ekg browser add` on the collector host. Do this only for sites you control and after choosing a consent flow. Permit the collector in that site's `script-src` and `connect-src` directives.

- Public script and browser writes use `GET /b/CODE/v1.js` and `POST /b/CODE/events`. Pass through `Origin`, `Sec-GPC` and `DNT`. Never attach a collector key. Preserve the response's exact origin and avoid shared caching.
- Rate-limit incoming requests separately. The app's site budget limits accepted events. The public adapter uses JSON in `text/plain` with at most 16 events and 16 KiB per batch. Site codes and incoming data are untrusted. Use a private network or a separate restricted route for the dashboard, MCP, media management and OTLP where possible.
- Review reverse-proxy logging for IP addresses, paths and query strings. Verify with a fresh `ekg browser snippet --code CODE` check URL and compare the ID with `ekg browser list`.

## Local HTTPS rehearsal

Use an isolated Compose project on loopback. These settings keep the listener local and ask Caddy to use its local certificate authority. Choose your `COMPOSE_FILE` in `deploy/.env` first.

```sh
cd deploy
export COMPOSE_PROJECT_NAME=ekg-rehearsal
export EKG_DOMAIN=localhost EKG_ORIGIN=https://localhost:17443
export EKG_BIND_IP=127.0.0.1 EKG_HTTPS_PORT=17443 EKG_HTTP_PORT=17080
export EKG_PAUSE_JOBS=1
docker compose up --build --wait -d
cert=$(mktemp)
docker compose exec -T caddy cat /data/caddy/pki/authorities/local/root.crt > "$cert"
curl --fail --cacert "$cert" https://localhost:17443/healthz
rm "$cert"
docker compose down
```

Use a fresh shell for the production deployment so the rehearsal variables do not carry over.

## Cold backups and recovery

Store backups privately outside the source tree (`0700` directory, `0600` files) and encrypt them in your backup system. They contain account credentials, active session data, media, messages and telemetry. Quiesce external writers and stop the collector before copying. Backup, preflight, restore and cutover are owner-only local commands and are never exposed over HTTP or MCP.

### Cold backup, preflight and paused restore rehearsal

Stop the collector first (`ekg down --json`, `systemctl --user stop ekg.service` or `docker compose stop ekg`), then capture a cold backup covering the database, media, configuration and credentials without printing secret contents.

```sh
ekg backup create --to "$HOME/ekg-backups/pre-upgrade" \
  --config "$HOME/.config/ekg/service.env" --json
ekg backup preflight --from "$HOME/ekg-backups/pre-upgrade" --json
```

`ekg backup create` refuses to run while a collector holds the database lock, checks database integrity and checkpoints SQLite WAL before and after copying, guards against concurrent writes, requires stored credentials for enabled managed accounts, stages privately before publishing, and records per-file SHA-256 digests in a private `backup.json` manifest. Pass `--accounts-file FILE` (or keep `EKG_ACCOUNTS_FILE` set) to include host-configured accounts.

`ekg backup preflight` validates the database (including integrity and schema migration rehearsal on a private disposable copy without mutating the backup), referenced media, configuration and credentials (instance keys, managed secrets, OAuth clients and heartbeat headers) without touching `~/.ekg` or printing secret contents. It rejects non-empty `-wal`/`-journal` sidecars, symlinks, path escapes, group- or world-accessible permissions, checksum mismatches and missing components.

Rehearse the restore into a **new, empty private directory** before an upgrade. `ekg backup restore` runs preflight first, guards against overwrites, symlinks, mount points and paths overlapping or nested under `HOME`, `~/.ekg`, `EKG_HOME` or `EKG_DB`, stages a private migrated copy with stale collector runtime records cleared and a database-persisted restore hold set, re-keys heartbeat header filenames for the target database path, and publishes atomically so interrupted restores leave no partial live target.

```sh
ekg backup restore --from "$HOME/ekg-backups/pre-upgrade" \
  --to /path/to/fresh-rehearsal --port 17331 --json
```

Start the restored copy on a separate loopback port using the `rehearsal` commands returned by `ekg backup restore` (which set `EKG_PAUSE_JOBS=1`). Because the restore hold is stored in the restored database itself, background delivery, sync, monitoring, alerts and cleanup stay paused on `up`, `start` and `serve`—even when `EKG_PAUSE_JOBS` is unset or the database is launched with a separate `EKG_HOME`—and `EKG_PAUSE_JOBS=0` is refused until explicit cutover.

```sh
export EKG_HOME=/path/to/fresh-rehearsal
export EKG_DB=/path/to/fresh-rehearsal/ekg.sqlite
export EKG_PORT=17331
export EKG_PAUSE_JOBS=1
ekg up --json
ekg doctor --json
ekg storage stats
ekg posts
ekg post receipts
ekg accounts
```

### Cutover and rollback

Review all relevant projects while the rehearsal copy is paused. Reconcile any deliveries made since the snapshot with remote destinations and cancel stale queued copies. Keep one live scheduler. Never enable both the original and restored deployments against the same accounts. Recheck account credentials, especially rotating OAuth grants.

- **Cut over explicitly**: confirm the original collector is stopped, stop the paused rehearsal collector (`ekg down --json`), preview with `ekg backup cutover --json`, release the hold with `ekg backup cutover --confirm --json`, then start the restored collector with `EKG_PAUSE_JOBS=0`. Due jobs become eligible immediately.
- **Roll back**: stop the rehearsal collector (`ekg down --json`), keep the rehearsal directory paused or delete it, and restart the untouched original deployment (`ekg up --json`, `systemctl --user start ekg.service` or `docker compose up --no-build --wait -d ekg`).

### Docker Compose volume archives

Avoid the Docker option that removes volumes. In the `deploy` directory, this example stops the container, writes a private tar archive of `/data` and restarts the original instance even if archiving fails.

```sh
(
  set -eu
  umask 077
  mkdir -p "$HOME/ekg-backups"
  archive=$(mktemp "$HOME/ekg-backups/ekg-XXXXXXXX")
  docker compose stop ekg
  trap 'docker compose up --no-build --wait -d ekg' EXIT
  docker compose run --rm --no-deps -T --entrypoint tar ekg -C /data -czf - . > "$archive"
  tar -tzf "$archive" >/dev/null
  printf 'Backed up to %s\n' "$archive"
)
```

Restore a trusted archive into a **new, empty volume**. Set `archive` to the backup path. The following commands use a different project and only start an interactive CLI. No background jobs run.

```sh
export COMPOSE_PROJECT_NAME=ekg-restored
export EKG_PAUSE_JOBS=1
docker compose build ekg
docker compose run --rm --no-deps -T --entrypoint sh ekg -ec \
  'test -z "$(ls -A /data)" && exec tar -C /data -xzf -' < "$archive"
docker compose run --rm --no-deps -T ekg storage stats
docker compose run --rm --no-deps -T ekg posts
docker compose run --rm --no-deps -T ekg post receipts
```

Review all relevant projects. Reconcile any deliveries made since the snapshot with remote destinations and cancel stale queued copies. A restored database can contain jobs that already ran on the original host. Keep one live scheduler. Never enable both the original and restored deployments against the same accounts. Recheck account credentials, especially rotating OAuth grants.

`EKG_PAUSE_JOBS=1` keeps the dashboard and API available while automatic posting, synchronization, monitoring, alerts and retention cleanup are stopped. Explicit API and CLI actions still work. Set it persistently on a restored server until the queue and alerts are reviewed. When ready to cut over, keep the original deployment stopped, set `EKG_PAUSE_JOBS=0` and run `docker compose up --no-build --wait -d`. Due jobs are eligible immediately.

## Standalone Linux service

Install the native Linux binary at `$HOME/.local/bin/ekg` and generate a reviewable, secret-free loopback plan with `ekg deploy plan`. The command checks path conflicts, active database locks and occupied loopback ports, writes private `0600` files (`service.env`, `ekg.service`, and an optional `Caddyfile` when `--host` is set) without shell interpolation, refuses to overwrite edited files, and makes no automatic `systemctl` changes.

```sh
"$HOME/.local/bin/ekg" deploy plan \
  --to "$HOME/ekg-host-plan" \
  --project orbit \
  --data-dir "$HOME/.ekg" \
  --port 7331 \
  --json
```

Repeating the exact command reports `matching` for unchanged files and `edited` (exiting `2` without overwriting) if any generated file was modified. Add `--host ekg.example.org` (and optional `--grpc-port 4317`) to include `EKG_ORIGIN=https://ekg.example.org` and an offline-reviewable `Caddyfile` that terminates TLS in front of loopback `127.0.0.1:7331`.

### Review, start and verify

1. **Initialize private storage and review the generated files** (`service.env` and `ekg.service` contain no secrets; keys remain in `EKG_HOME`):

   ```sh
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" init --project orbit --json
   ```

2. **Install and start the user service** (the standalone [unit template](ekg.service) is also kept in this directory):

   ```sh
   (umask 077 && mkdir -p "$HOME/.config/ekg" "$HOME/.config/systemd/user")
   install -m 0600 "$HOME/ekg-host-plan/service.env" "$HOME/.config/ekg/service.env"
   install -m 0600 "$HOME/ekg-host-plan/ekg.service" "$HOME/.config/systemd/user/ekg.service"
   systemctl --user enable "$HOME/.config/systemd/user/ekg.service"
   systemctl --user daemon-reload
   systemctl --user start ekg.service
   ```

   With a custom unit path, match the filename to the service name. For example, pair `--service-name shop` with `--unit-file "$HOME/services/shop.service"`. Enable the absolute path so systemd can find the unit. Use trusted directories for both files. The commands create private directories and preserve permissions on existing ones. Check for local edits before installing.

   Without systemd (or before enabling the unit), verify the same configuration in the foreground using the `verification.foreground_command` returned by `ekg deploy plan`.

3. **Verify health and a scoped read-only MCP connection**:

   ```sh
   curl --noproxy 127.0.0.1 --fail http://127.0.0.1:7331/healthz
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" doctor --project orbit --json
   ```

   Check `running` and `listener.same_database`. Connect a read-only agent via `verification.mcp_stdio_command` (`--profile pulse --read-only`) or `http://127.0.0.1:7331/mcp/pulse` (or `https://ekg.example.org/mcp/pulse` behind the optional proxy) using a reader key from `ekg key reader` in a private terminal or a `0600` token file. Keep keys out of chat, unit files and command arguments.

4. **Verify restart, backup and rollback**:

   ```sh
   systemctl --user restart ekg.service
   systemctl --user is-active ekg.service
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" doctor --project orbit --json
   ```

   Before upgrades or host changes, stop the user service and capture a cold backup using the same `EKG_HOME`, `EKG_DB`, `EKG_PORT` and `EKG_PROJECT` with `--config "$HOME/.config/ekg/service.env"`:

   ```sh
   systemctl --user stop ekg.service
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" backup create --to "$HOME/ekg-backups/pre-upgrade" \
     --config "$HOME/.config/ekg/service.env" --project orbit --json
   "$HOME/.local/bin/ekg" backup preflight --from "$HOME/ekg-backups/pre-upgrade" --json
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" backup restore --from "$HOME/ekg-backups/pre-upgrade" \
     --to "$HOME/ekg-rehearsal" --port 7332 --project orbit --json
   systemctl --user start ekg.service
   ```

   To roll back, stop `ekg.service`, restore the previous verified binary at `"$HOME/.local/bin/ekg"` if rolling back an upgrade, restore the cold backup into a fresh private directory (`"$HOME/ekg-rollback"`), review queued posts and receipts while paused (`EKG_PAUSE_JOBS=1`), release the restore hold on that restored directory, regenerate and install `service.env` and `ekg.service` pointing at the restored `EKG_HOME` and `EKG_DB` (so restored keys, secrets, media and re-keyed heartbeat headers match), then reload, start and verify with `doctor`:

   ```sh
   systemctl --user stop ekg.service
   EKG_HOME="$HOME/.ekg" EKG_DB="$HOME/.ekg/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" backup restore --from "$HOME/ekg-backups/pre-upgrade" \
     --to "$HOME/ekg-rollback" --port 7332 --project orbit --json
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7332 EKG_PROJECT=orbit EKG_PAUSE_JOBS=1 \
     "$HOME/.local/bin/ekg" up --json
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7332 EKG_PROJECT=orbit EKG_PAUSE_JOBS=1 \
     "$HOME/.local/bin/ekg" doctor --project orbit --json
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7332 EKG_PROJECT=orbit EKG_PAUSE_JOBS=1 \
     "$HOME/.local/bin/ekg" posts
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7332 EKG_PROJECT=orbit EKG_PAUSE_JOBS=1 \
     "$HOME/.local/bin/ekg" post receipts
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7332 EKG_PROJECT=orbit EKG_PAUSE_JOBS=1 \
     "$HOME/.local/bin/ekg" down --json
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" backup cutover --project orbit --confirm --json
   "$HOME/.local/bin/ekg" deploy plan --to "$HOME/ekg-rollback-plan" \
     --binary "$HOME/.local/bin/ekg" --data-dir "$HOME/ekg-rollback" \
     --db "$HOME/ekg-rollback/ekg.sqlite" --project orbit --port 7331 \
     --config-file "$HOME/.config/ekg/service.env" \
     --unit-file "$HOME/.config/systemd/user/ekg.service" --json
   install -m 0600 "$HOME/ekg-rollback-plan/service.env" "$HOME/.config/ekg/service.env"
   install -m 0600 "$HOME/ekg-rollback-plan/ekg.service" "$HOME/.config/systemd/user/ekg.service"
   systemctl --user daemon-reload
   systemctl --user start ekg.service
   EKG_HOME="$HOME/ekg-rollback" EKG_DB="$HOME/ekg-rollback/ekg.sqlite" EKG_PORT=7331 EKG_PROJECT=orbit \
     "$HOME/.local/bin/ekg" doctor --project orbit --json
   ```

For unattended operation, configure the host to keep the user service running after logout (for example `loginctl enable-linger "$USER"` where host policy permits). Keep `EKG_HOME`, `EKG_DB`, `EKG_PORT` and `EKG_PROJECT` consistent across the service, MCP and CLI processes. If you add an HTTPS reverse proxy, keep `EKG_LISTEN=127.0.0.1`, validate the `Caddyfile` offline (`caddy validate --config "$HOME/ekg-host-plan/Caddyfile" --adapter caddyfile`) before reloading Caddy, and confirm `curl --fail https://ekg.example.org/healthz`.
