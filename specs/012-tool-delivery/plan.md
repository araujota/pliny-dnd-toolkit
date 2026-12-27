# Plan and research

The baseline at 37612a5 describes every registered method before substring filtering. The previous probe returned zero for attack and 63 for the disguised prince. Inspect the old bridge against the same labels for a paired comparison.

- [OpenAI Codex search spec](https://github.com/openai/codex/blob/bf0707860eceaf75a07ff13f3dd3ce1afb3a85e9/codex-rs/core/src/tools/handlers/tool_search_spec.rs) separates query, bounded result count and optional source listings. Keep signatures deferred.
- [Anthropic advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) combines on-demand discovery and examples. Preserve signature-bound examples in exact details and teach the route in the portable skill.

Build a local vocabulary index over explicit bridge handlers and reviewed turn methods. Normalize words, suppress filler, rank exact IDs, phrases and discriminative tokens deterministically. No model dependency. Keep operations as a full compatibility path. Route host turn guidance through the same index and Continuity projections. Limit facts and signal omissions. Treat conditional sequences as reading aids. Check examples, no-match, scope and side effects in synthetic roots. Measure warm lookup separately from shell round trips.
