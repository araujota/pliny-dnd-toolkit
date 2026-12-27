# Procedure delivery and prose evaluation

The [entry skill](../../.agents/skills/pliny-dm/SKILL.md) is 578 words. It links all 18 reference files. The [registry](../../src/dm_engine/procedure_index.py) maps 63 stable IDs to headings and intent cues. A trusted DM can select by meaning from a compact directory and pass the exact section with a context request. The same request includes state checks, scoped facts and tool guidance. The [design sources](plan.md) explain why the directory stays accessible even when search is ambiguous.

## What was measured

Run `uv run python scripts/benchmark_procedures.py` and `uv run python -m pytest -q tests/test_dm_procedures.py`. Independent readers of isolated skill packages produced the questions and intended headings. The first four sets informed development. The final 30 cases stayed out of ranking changes. An independent agent saw a compact list of IDs, file names and headings plus the core skill and only the questions from [the holdout](holdout.txt). The [recorded selection](reader.txt) is replayed against the actual section fetcher. That score measures a single agent trial and cannot guarantee what another model will choose.

| Path | First | Within five |
| --- | ---: | ---: |
| Standalone search, 96 development questions | 94/96 | 96/96 |
| Search with tool cues, same 96 | 89/96 | 96/96 |
| Existing gameplay requests with exactly one documented solo procedure | 237/248 | 247/248 |
| Standalone search, 30 unseen questions | 15/30 | 20/30 |
| Search with tool cues, same 30 | 15/30 | 23/30 |
| DM choosing by directory, same 30 | 29/30 | 30/30 |

The primary directory workflow cleared the 90% first and 98% top-five targets. **Automatic search missed both on unseen wording.** For instance, “which animals are attested” can lead to historical sources and miss local animal evidence. Ranking weighs distinctive words, phrases, state and operation matches. It cannot reliably disambiguate indirect questions. Earlier first-pass scores included 12/24 first on procedure_frozen and 14/24 on procedure_validation before vocabulary updates. Those filenames identify captured prompts. They no longer represent independent validation. The reader’s only first-choice difference on the 30 was a Telegram resumption question where it chose the sealed recovery section, then included the configured host section among its alternatives. One expected journal heading concerns recording a reflection. The actual journal handles recovery of operations, so a heading match alone does not authorize a diary write.

All 30 selected first sections were delivered. Both automated paths included all mandatory bodies on 126/126 requests at a 6,000-character body budget. At smaller limits the system reports required size and returns no partial text. Tests exercise nine role and surface combinations with all state cues. One of 96 development packets and zero of 30 held-out packets delivered an unnecessary full multi-section document, defined as including all its indexed bodies when only a subset was requested or mandatory. This measures content returned to the model. It excludes independent files opened by the agent and disk reads by the Markdown parser. All relative reference links and section IDs resolved.

## Table behavior

See [eleven replies and their editorial review](table-trials.md). The key correction was to show what a person believes through speech and observable action. The reviews examine pacing, withheld information, handoff of choice, dice, injuries and unsupported detail separately. A single aggregate prose score would hide those distinctions.

In an additional disposable OpenClaw-layout trial, the DM used the directory, context with recall and the owner reply composer. It wrote “A running hare was stamped on the jar’s seal. It’s still intact. And yes, you still have your dagger.” The final text card matched Meryt’s level, HP 10/10, AC 12, spell slots, gear and advancement. It did not reveal the concealed second stamp. The equipped dagger also appears in the inventory total. These refer to one item. The reader opened five complete references, prompting the explicit section-first rule in the final entry.

## Presentation and boundaries

The [example post](../../docs/examples/pliny-dm/post.html) came from a synthetic owner sheet. Playwright opened the details control in Chromium and captured [360 px](../../docs/examples/pliny-dm/phone.png) and [1,280 px](../../docs/examples/pliny-dm/desktop.png) layouts. The card was last. The local preview server returned a missing favicon, which did not affect rendering. HTML and text are verified locally. Native Muse and live Telegram delivery were not exercised. The Telegram test used a two-seat loopback and checked the exact safe footer. Prior committed posts remain byte-identical on retry.

The host verifies identity, supplied draft details, facts and implications. A screen for technical traces and literal hidden statements cannot evaluate paraphrases. The reply composer and host shell enforce presentation on their own paths. An agent sending free text outside them can still omit a card. Bot control responses and private development messages are outside the DM reply rule.

## Follow-up after entry revision

A second agent in a synthetic Claude-layout checkout read only the entry file in full. It requested the heading list, a scoped recall section inside context, the render section, then an owner reply. All four calls succeeded. It reported “The jar bore a red ibis stamped in wax. And yes, you have your pugio, a dagger sharp enough to cut wax.” The card matched the sheet and no hidden contents appeared. Explaining pugio in place was effective. The last clause is a plausible inference about the blade. A more conservative wording would be “Your pugio is still at hand.” The agent did not cut anything. The context still contained some unrelated regional material, and the two section requests repeated mandatory voice and card guidance. These were agents using the package layouts, not tests of the external Claude or OpenClaw products.

## Regression record

The full suite passed 3,866 tests collected at launch. After final exact directory selection, entry edits and transcript checks, 193 tests passed across the eight affected suites including 31 procedure tests. Counts overlap. Strict OpenSpec, skill frontmatter validation, all three mirrors, rules data, generated operations and lint checks on the new Python files passed.
