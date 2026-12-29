# Finding your way around ekg

[main.blood](main.blood) starts the executable. All directories here share the `ekg` namespace and one [package manifest](../package.blood). Run `make check test` from the repository root.

## Follow a request

A [CLI command](cli/cli.blood) or [MCP call](agents/mcp.blood) selects an operation from the [catalog](agents/catalog.blood). The [dispatcher](cli/commands.blood) invokes the feature. The [HTTP server](runtime/server.blood) also accepts telemetry and serves the [dashboard](dashboard/dashboard.blood).

## Find a feature

| Area | Where to start |
| --- | --- |
| Startup, storage and worker jobs | [runtime](runtime/), [setup](setup/) |
| Backups and paused restores | [backup](runtime/backup/) |
| Commands, agent profiles and tools | [cli](cli/), [agents](agents/) |
| Project health and launch comparisons | [reports](reports/), [digests](reports/digests/) |
| Launch planning, delivery and links | [launches](launches/) |
| Telemetry and troubleshooting | [ingest](observability/ingest/), [signals](observability/signals/), [traces](observability/traces/), [errors](observability/errors/), [metrics](observability/metrics/), [AI usage](observability/ai/), [costs](observability/costs/) |
| Service operations | [uptime](observability/uptime/), [alerts](observability/alerts/), [objectives](observability/objectives/), [status pages](observability/status/), [hosts](observability/hosts/), [releases](observability/releases/) |
| Website activity | [browser](product/browser/), [journeys](product/journeys/), [search](product/search/), [source maps](product/sourcemaps/) |
| Social connections | [accounts](social/accounts/), [OAuth](social/oauth/), [providers](social/providers/) |
| Social workflows | [publishing](social/publishing/), [calendar](social/calendar/), [media](social/media/), [threads](social/threads/), [inbox](social/inbox/), [post analytics](social/posts/), [live edits](social/live/) |
| Screens and examples | [dashboard](dashboard/), [demo](demo/), [public site generator](site/), [static assets](../site/) |

Keep feature-specific views beside their logic. Shared navigation, forms and styles live in [dashboard](dashboard/). The [contributing guide](../CONTRIBUTING.md) covers issues, end-to-end checks and review.
