# Tool delivery evaluation

The benchmark runs in a disposable campaign. The baseline is the unmodified bridge from 37612a5, with the same benchmark driver and fixture files copied into an archive of that revision. The candidate uses search_tools. One intended method is assigned to each query. A hit within five means the DM still has to pick the appropriate option.

| Requests | Baseline first | New first | Baseline top five | New top five |
| --- | ---: | ---: | ---: | ---: |
| 276 covering every original method twice | 125 | 275 | 197 | 276 |
| 40 conversational | 15 | 37 | 24 | 40 |
| 40 indirect phrasings | 8 | 37 | 11 | 40 |
| 40 later paraphrases | 10 | 36 | 19 | 40 |
| 396 total | 158 | 385 | 251 | 396 |

These are regression fixtures. They informed development, including the file named tool_blind. On first exposure to the indirect set only 19 of 40 appeared in the first five. The later paraphrases initially scored 30 first and 38 within five. Subsequent work broadened vocabulary, removed conversational filler and preserved intent phrases. Final scores measure coverage of the revised corpus. No independent estimate of model success is implied. For example, opening a backpack can rank a decision prompt first, and dice history can be confused with revealing a hidden roll.

On the original 276 requests the median compact JSON result fell from 5,647 to 446.5 characters. The new maximum was 519. This excludes shell envelopes, detail calls and turn guidance. Median in-process lookup moved from 3.76 ms to 0.05 ms. Median fresh-process lookup was similar at 71.39 and 70.85 ms. On the new bridge context plus guide took 99.84 ms together versus 155.63 ms separately. The shell sample uses ten runs per path. Timings are local observations, sensitive to load, save size and Python startup. No model inference or external campaign services were involved.

## Reproduce

Run `uv run python scripts/benchmark_tool_delivery.py --shell --errors` for coverage and process timings. Repeat with each of `--conversation`, `--transfer` and `--blind` individually for the other sets. Run `uv run python -m pytest -q tests/test_tool_delivery.py` for registry completeness, exact contracts, paging, limits, nonmutation, cast and audience isolation, matching old party terms, multi-action routing, real shell combat, validation and exactly-once retry. These tests enforce per-set top-one and top-five floors and a compact response size ceiling. The [research plan](plan.md) records upstream design sources.

The full suite passed all 3,834 cases collected at launch. After the vocabulary refinements and three additional tests, the eight affected suites passed all 152 cases including all ten tool delivery tests. Counts overlap. Rules validation, generated operations, native skill mirror comparison, Ruff for the new modules and strict OpenSpec validation passed.
