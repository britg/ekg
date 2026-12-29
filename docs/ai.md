[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Investigate AI and MCP calls

Account for token costs, inspect a conversation and check which tool calls failed.

- [Inspect AI calls and costs](#inspect-ai-calls-and-costs)
- [Diagnose a conversation](#diagnose-a-conversation)
- [Check MCP tool reliability](#check-mcp-tool-reliability)

## Inspect AI calls and costs

Open **Performance → AI usage**, or use the `ai` MCP prompt. Send [OpenTelemetry GenAI spans](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai) to the regular OTLP traces endpoint. No provider key is needed to inspect spans.

```sh
ekg ai --project shop --group-by model --range 24h
ekg ai --project shop --group-by tool --rank-by errors
ekg ai --project shop --group-by conversation --rank-by cost
ekg ai calls --project shop --only-errors
ekg ai rates --project shop
```

- Supply `gen_ai.operation.name`, `gen_ai.provider.name` and `gen_ai.request.model`. The response model wins when present. The legacy `gen_ai.system` provider key also works. Tool spans use `execute_tool` or `gen_ai.tool.name`. Use `gen_ai.agent.name` to identify an agent. The summary includes all matching roles. Each model or tool group counts its own role.
- `ekg_ai_usage` compares with the preceding window of equal length and includes a time series. For an example failure, filter `ekg_ai_calls` by the exact tool or service, then follow `trace_id` with `ekg_trace`. Keep `gen_ai.conversation.id`, `session.id` and `user.id` opaque. You can filter each independently. Repeated exports with the same service, trace ID and span ID count once. Missing IDs stay separate.
- Supply `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` as nonnegative integers. Only model spans count toward token and cost totals. Cache reads and writes are subsets of input. Reasoning is a subset of output. Missing values remain unknown. Inspect `complete_usage_calls` and `unpriced_calls` alongside totals.
- To report actual USD on a model span, add `ekg.cost_usd` or `gen_ai.usage.cost_usd`. These are ekg conventions. For estimates, an owner can enter exact provider and model rates under **Model rates** or use `ekg ai rate-set`. Enter USD per million input, output and optionally cached input tokens. Estimates require both counts, except for `embeddings` where the input count is sufficient. Cached reads default to the input rate. Cache writes use the input rate. The current rates apply to all time windows. Explicitly recorded costs take precedence. Unpriced calls contribute no dollar amount.
- Keep prompt and response capture disabled at the exporter. ekg masks recognized GenAI message, instruction, prompt, completion and tool payload fields before storage. Avoid including sensitive content in names, status descriptions, log text, labels or custom fields. The setup audit flags common historical payload attributes in its sample. New filters leave old data unchanged. Earlier ekg releases masked numeric token counts, so those values cannot be reconstructed from storage.

## Diagnose a conversation

Ask your agent “Find the conversation that cost us the most today. Which calls failed, how much time went into tools, and how much of that cost is an estimate?”

```sh
ekg ai --project shop --group-by conversation --rank-by cost
ekg ai session --project shop --conversation-id CONVERSATION_ID
ekg mcp usage --project shop --range 1h
ekg mcp usage --project shop --source boards --tool list_cards
```

In **AI usage → Conversations**, choose an opaque conversation ID. The timeline covers model and tool calls across traces. Overlapping calls count once toward active time. A gap can include a person thinking, work outside the model or missing spans. Check sample counts before interpreting changes in cache use or input size. The report highlights repeated tool failures and calls without a known price.

- `ekg_ai_session` accepts `conversation_id` and an optional range or half-open `from_ms` and `to_ms`. It reads the first 1,000 AI spans in the window. Use `refine_window` on partial results. Spans sharing the boundary millisecond can appear in both reports.
- The collector recognizes [OpenInference](https://openinf.dev/spec/attributes/semantic-conventions.html) model, agent and tool attributes and [AI SDK telemetry](https://ai-sdk.dev/docs/ai-sdk-core/telemetry). Native OpenTelemetry GenAI fields take precedence. Explicit outer AI SDK operations are treated as wrappers so their rolled-up tokens do not duplicate model usage. Send inner provider spans for accurate totals.
- An opaque `session.id` can supply the conversation ID when a dedicated one is missing. Modern AI SDK embedding spans are grouped when the service, trace, provider, model, span name and parent link match and the parent has no recorded usage or cost. A standalone embedding call still counts. When OpenInference traces both LangChain and its direct OpenAI call, ekg counts a matching model and token pair once. The parent remains visible as workflow time. On recognized AI and MCP spans, ekg masks metadata, tags, exception messages, stacks and status messages. Keep private content out of span names, custom fields and identifiers. The new masking rules apply at ingest. Upgrading rebuilds the AI index from retained spans and leaves historical raw data unchanged.

## Check MCP tool reliability

Open **AI usage → MCP servers** or call `ekg_mcp_usage`. Instrument an MCP server with [OpenTelemetry server spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/mcp/README.md). Include `mcp.method.name` and, for `tools/call`, `gen_ai.tool.name`. Set `error.type=tool_error` for a failed tool result. The first stored server span for a service, trace ID and span ID counts once. Spans with missing IDs count separately. Failed JSON-RPC calls and other transport errors are grouped separately. Client spans are excluded. RPC spans without an explicit GenAI operation stay out of model and tool execution totals.

You can also measure ekg’s own MCP tool calls locally. Set `EKG_MCP_TELEMETRY_PROJECT=ekg-mcp` in the collector process or the stdio server’s environment and restart it. Choose a separate project to avoid counting agent checks as user traffic. Run a tool, then inspect `ekg mcp usage --project ekg-mcp`. Leave the setting unset to turn measurement off.

This optional recording covers dispatched tools only. It stores the approved tool name, version, profile, access mode, transport, elapsed time, outcome and random trace identifiers. It skips `ekg_mcp_usage` itself and omits arguments, results and client identity. Activity stays in the same local database and follows normal retention. Project names separate reporting within one installation. They are not access controls.

## Related guides

- [Investigate a service](traces.md)
- [Resolve an incident](incidents.md)
