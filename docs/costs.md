[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Import and attribute provider bills

Preview and confirm an owner-only import of dated provider billing statements, then review exact currency-grouped totals, provider, service and release changes, unallocated spend, coverage and cautious cost per measured goal across the CLI, read-only MCP and dashboard.

- [Statement schema](#statement-schema)
- [Small synthetic example](#small-synthetic-example)
- [Preview, confirm and verify](#preview-confirm-and-verify)
- [Attribute spending to services, releases and goals](#attribute-spending-to-services-releases-and-goals)
- [Corrections, idempotency and provenance](#corrections-idempotency-and-provenance)

## Statement schema

Statements can be CSV or JSON, up to **512 KiB** and **500 rows** per import. Read from a local regular file (`--file PATH`, symlinks rejected) or standard input (`--stdin`) via the CLI, or pass inline `content` to authenticated owner-only tool calls (`ekg_costs_import_preview` and `ekg_costs_import`). Local filesystem paths are never accepted over HTTP/MCP or stored in the database.

| Field | Required | Format and rules |
| --- | --- | --- |
| `date` | Yes | Exact daily civil date `YYYY-MM-DD` (1970–2100, leap-year validated). No timestamps or offsets. Aliases: `cost_date`, `usage_date`, `bill_date`, `day`. |
| `provider` | Yes | Stable provider slug `[a-z0-9][a-z0-9._-]{0,63}` (normalized lowercase, e.g. `hosting`, `cdn`, `payments`). Alias: `vendor`. |
| `external_id` | Yes | Stable provider line ID (1–128 printable ASCII chars, no whitespace). Must be unique per `(project, provider)` within a statement. Aliases: `line_id`, `invoice_line_id`, `id`. |
| `currency` | Yes | Explicit 3-letter ISO 4217 code (normalized uppercase, e.g. `USD`, `EUR`, `GBP`). Symbols such as `$` are rejected. Alias: `currency_code`. |
| `kind` | Yes | One of `charge` (`>= 0`), `fee` (`>= 0`), `credit` (`< 0`, strictly negative) or `correction` (any exact signed amount including `0.00`). Aliases: `type`, `line_type`. |
| `amount` or `amount_micros` | Exactly one | Exact fixed decimal with up to 6 fractional digits (e.g. `12.34`, `-5.00`, `0.000001`) or exact integer micros (`12340000`, where `1,000,000` micros = 1 major unit). Scientific notation (`1e5`), commas, currency symbols, `+`, `-0` and rounding beyond 6 decimal places are rejected. |
| `service` | No | Service slug `[A-Za-z0-9._-]{1,64}`. Leave empty for unallocated project spend. Alias: `service_name`. |
| `version` | No | Optional release tag (1–64 printable ASCII chars, no whitespace, e.g. `v2.0`). Aliases: `release`, `service_version`. |
| `note` | No | Optional single-line description up to 160 bytes. Aliases: `description`, `memo`. |

- **No secrets or personal data:** Unknown columns/keys, secret-like field names (`api_key`, `token`, `password`, `authorization`, `card_number`, etc.), credential tokens, emails and local filesystem paths are rejected without echoing secrets.
- **JSON shape:** Pass either a JSON array of row objects `[...]` or `{"version": 1, "label": "2026-01-synthetic", "rows": [...]}`. In JSON, `amount` may be a decimal string (`"12.50"`) or exact JSON number (`12.50`) parsed directly from its raw lexeme without floating-point conversion.

## Small synthetic example

This synthetic CSV covers two periods, two services, release versions, two currencies (`USD` and `EUR`), a fee, a negative credit and an unallocated line:

```csv
date,provider,external_id,currency,kind,amount,service,version,note
2026-01-15,hosting,inv-2026-01-api-001,USD,charge,42.50,api,v1.0,Compute nodes
2026-01-15,hosting,inv-2026-01-web-002,USD,charge,18.00,web,v1.0,Static edge
2026-01-15,payments,inv-2026-01-fee-003,USD,fee,4.25,api,v1.0,Processing fee
2026-01-15,hosting,inv-2026-01-crd-004,USD,credit,-5.00,api,v1.0,Uptime credit
2026-01-16,dns,inv-2026-01-eur-005,EUR,charge,12.00,web,v1.0,EU DNS zone
2026-01-20,support,inv-2026-01-unalloc-006,USD,fee,10.00,,,Account support plan
2026-02-15,hosting,inv-2026-02-api-001,USD,charge,48.00,api,v2.0,Compute nodes v2
2026-02-16,dns,inv-2026-02-eur-002,EUR,charge,12.00,web,v2.0,EU DNS zone
```

Equivalent JSON (using `amount_micros` or `amount`):

```json
{
  "version": 1,
  "label": "2026-q1-synthetic",
  "rows": [
    {
      "date": "2026-01-15",
      "provider": "hosting",
      "external_id": "inv-2026-01-api-001",
      "currency": "USD",
      "kind": "charge",
      "amount": "42.50",
      "service": "api",
      "version": "v1.0",
      "note": "Compute nodes"
    },
    {
      "date": "2026-01-15",
      "provider": "hosting",
      "external_id": "inv-2026-01-crd-004",
      "currency": "USD",
      "kind": "credit",
      "amount_micros": -5000000,
      "service": "api",
      "version": "v1.0",
      "note": "Uptime credit"
    }
  ]
}
```

## Preview, confirm and verify

Preview writes nothing and returns additions, updates, unchanged rows, per-currency exact totals and a 10-minute `review_token` bound to the project, normalized statement and current stored costs:

```sh
# Preview from a local file (owner only)
ekg costs import-preview --project shop --file statement.csv --label 2026-q1-synthetic

# Apply atomically with the exact review_token and --confirm (owner only)
ekg costs import --project shop --file statement.csv --label 2026-q1-synthetic --review-token TOKEN --confirm

# Or pipe via stdin (owner only)
ekg costs import-preview --project shop --stdin --format json < statement.json
ekg costs import --project shop --stdin --format json --review-token TOKEN --confirm < statement.json
```

Verify current approved cost lines and import provenance (available to both owner and reader access, strictly scoped to one project):

```sh
ekg costs list --project shop --limit 25 --read-only
ekg costs list --project shop --currency USD --service api --read-only
ekg costs list --project shop --unallocated-only --read-only
ekg costs imports --project shop --limit 10 --read-only
```

## Attribute spending to services, releases and goals

Open **Performance → Costs** (`/costs?project=shop`) in the dashboard, run `ekg costs report`, or call the read-only `ekg_costs_report` MCP tool (available in the `pulse`, `observe` and `all` profiles with reader or owner access; use the `costs` MCP prompt for a guided read-only review).

```sh
# Compare the latest approved statement month with the preceding equal-length period
ekg costs report --project shop --goal signup --read-only

# Compare two explicit equal-length civil-date periods
ekg costs report --project shop \
  --from-date 2026-02-01 --to-date 2026-02-28 \
  --compare-from-date 2026-01-01 \
  --goal signup --read-only

# Drill into one service, provider, release or currency
ekg costs report --project shop --from-date 2026-02-01 --to-date 2026-02-28 --service api --read-only
ekg costs report --project shop --from-date 2026-02-01 --to-date 2026-02-28 --currency EUR --read-only
```

How `ekg_costs_report` and `/costs` keep accounting honest:

- **Current revision only, no double counting:** Every total reads only the latest approved revision of each `(project, provider, external_id)` line. Re-importing a corrected charge updates the line in place (incrementing `revision`) and reports `revised_line_count` alongside explicit `correction` rows without double-counting superseded revisions.
- **Exact per-currency accounting:** Charges, fees, negative credits, corrections, net spend and period deltas use exact integer micros (`1,000,000` micros = 1 major unit) grouped strictly by ISO 4217 currency. Different currencies are never converted or summed together. Provider shares are withheld with an explanation whenever currency net spend is zero/negative or any provider has negative current net spend.
- **Like-for-like disjoint periods:** Current and comparison periods always span the same number of civil days (`1–366`, within `1970-01-01`–`2100-12-31`) and never overlap. When dates are omitted, ekg defaults to the latest approved statement month (capped at today UTC if in progress) compared against the immediately preceding equal-length period. Percentage deltas stay `null` when the prior period net is zero or negative.
- **Explicit unallocated and unversioned spend:** Cost lines without a `service` appear in a dedicated `unallocated` section (by currency and provider) rather than being hidden or prorated. Lines without a `version` are counted separately as `unversioned` and excluded from `by_release`. Limited breakdown tables distribute rows across currencies and direct readers to filter by currency or raise `limit` when rows or currencies are truncated.
- **Cautious cost per measured goal:** Cost per goal is computed per currency only when there are approved cost lines in that currency, non-negative net spend, full telemetry retention for that period, and a positive measured goal denominator in the matching UTC civil-date window. It exposes the exact numerator, denominator, `denominator_kind` (such as `browser_goal_sessions`), goal coverage status (distinguishing paused sites with historical goals from active sites), retention coverage for both periods and caveats (multi-currency, unallocated spend even under currency/provider filters, filtered scope, low sample). When goal tracking is missing, paused without goals, has no browser data, has zero matching goal events, or falls partially/wholly outside `EKG_RETENTION_DAYS`, `measured_goals` and `cost_per_goal` stay `null` (`withheld`). Cost-per-goal deltas are suppressed across incompatible session and event denominators.
- **Observed AI estimates and telemetry context kept distinct:** Instrumented OpenTelemetry `gen_ai` spend estimates appear in a separate `ai_estimates` section for the matching UTC windows and are never added to invoiced bills. Service and release telemetry links carry the exact report interval (up to 30 days) and explicitly label mixed deployment environments. No live billing API calls or billing credentials are ever used or stored.

## Corrections, idempotency and provenance

- **Idempotent repeats** leave costs, revisions and totals unchanged. A retry with the original `review_token` returns its original import ID and timestamp. Confirming a fresh preview with zero changes creates no import and returns `import_id` and `imported_ms` of `0` with an empty `imported_at`.
- **Line corrections:** Re-importing an existing `(provider, external_id)` with a changed amount, kind, date, currency, service, version or note updates the current line in place and increments its `revision` while appending the change to revision history.
- **Atomic and stale-guarded:** Any invalid row blocks the entire statement (`can_apply: false`, no `review_token`). Intervening imports or concurrent writes invalidate stale review tokens so simultaneous imports cannot overwrite each other.
- **Provenance without retaining files:** `ekg costs imports` records the normalized `statement_digest`, optional safe `statement_label`, format, timestamp, counts and per-currency summaries. Raw uploaded files and local file paths are never stored.
- **Separate from AI estimates:** Imported provider bills live apart from instrumented `ekg ai` token estimates and model rates.

## Related guides

- [Investigate AI and MCP calls](ai.md)
- [Run a private collector](operations.md)
