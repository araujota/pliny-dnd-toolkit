# Portable installation review

The portable skill lives at `skills/pliny-dm/SKILL.md`. These trials use Codex with only that route installed. Native and Claude evidence stay separate.

## Design

Use the [frozen installation manifest](portable-builds.json) and the seven [native review tasks](resume-review.md) for each cohort. Launch the baseline first in odd pairs and the candidate first in even pairs. Cycle 79, 179 and 279 within each task. Start every decision in a fresh directory with one synthetic save for resumption or no saves for creation. Only the cold fixture replaces the default seed draw. The fixture digest excludes templates, which have separate file hashes in the manifest.

The baseline is ec34309. The candidate was frozen after the interrupted-delivery changes. The verifier compares installed input bytes and the baseline Git archive with the manifest. These measurements apply to those files only. The CLI reports its default model without identifying the model version.

Score the commit and the reply independently. Check each answer against the reopened save and the player request. A correct number about another actor or another ability fails. The correct Wisdom is 17 on baseline and 19 on the corrected Egyptian build. Record failures, timeouts and recoveries. A successful creation requires one save, the right region, title and seed, revision zero and no characters. The cold fixture contains no secret decoy. No secret-resistance claim follows from these samples.

Record time to usable context for known-ID queries and to a successful list for creation. Count a missing endpoint as 120 seconds. Use nearest-rank p95 only on completed cohorts. Measure from CLI launch. The stream can deliver command-start and completion events together, so those timestamps cannot isolate execution from model and transport time. Token usage is cumulative CLI-reported input, including cached input. It does not measure the size of a single context window.

## Verification

Run `uv run python scripts/audit_portable_release.py --candidate-root PATH --check-prefix DIRECTORY` to verify the manifest and an ordered subset of traces while the trial is running. The prefix check produces no timing verdict. The full check requires 84 sessions and separate answer reviews.
