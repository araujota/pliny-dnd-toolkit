# Historical timing and accuracy review

The strongest result was direct resumption with a known campaign ID. It reached game context 27% sooner at the median. **Cold discovery still missed the 25% target.** These timings apply only to the identified historical installations.

| Native Codex task | Correct, baseline → candidate | First usable result, seconds | Median answer, seconds | p95 answer, seconds | Failed commands | Guidance bytes, median |
|---|---:|---:|---:|---:|---:|---:|
| [Cold creation](trials/cold.md) | 21 → 21 | List 9.088 → 8.960 | 26.924 → 23.285 | 32.633 → 24.651 | 28 → 0 | 30,949 → 8,081 |
| [Resume via list](trials/paired.md) | 21 → 21 | List 8.173 → 7.934 | 17.298 → 14.193 | 27.992 → 19.379 | 4 → 0 | 28,585 → 4,811 |
| [Direct resume](trials/direct.md) | 21 → 21 | Context 11.730 → 8.558 | 17.298 → 12.401 | 27.992 → 17.514 | 4 → 0 | 28,585 → 4,848 |

Each row contains 21 matched pairs. The last two rows share the same historical control, leaving 105 distinct sessions. The direct follow-up ran later. It compares time to the same usable scene on each build. The control first queried the list. The first two cohorts alternated checkout order. First-choice candidate routing was 21/21 in each row. Each met the two-read median, guidance reduction and p95 limits. List discovery improved by 1.4% and 2.9% respectively. No new incorrect requested answers were found in these cohorts. Command errors count recovered failures too.

The [review notes](trials/README.md#exact-solo-id-follow-up) explain the score differences resulting from the ancestry correction. The cold oracle checks title, region, seed and empty roster. [The raw timing tables](trials/index.md) link the individual traces. CLI event times include buffering. Separate model and tool latency was unavailable. The model was the CLI default and its exact identity was unreported.

## Version verification

The [manifest](timing-versions.json) records the native CLI, baseline commit, installed file hashes and the distinct initial and direct candidate builds. The cold candidate used the direct installation. In each cold build the driver pinned the otherwise random default campaign seed to 79, 179 or 279. Template hashes are recorded separately because the original timing runner omitted templates from its combined installation digest. No campaign saves enter the manifest.

Run `uv run python scripts/audit_trial_versions.py --verify-base` from a checkout containing the baseline commit. This regenerates baseline digests from Git, checks all historical trace hashes and recalculates the three reports. Without Git history, omit the flag to verify the archived comparisons only. With both preserved installations, `--write-from PAIRED_ROOT DIRECT_ROOT` regenerates the manifest after matching the traces. Historical candidate files were fingerprinted from preserved installations and have no separate release commit. The verifier reports drift against the working checkout.

The Claude authentication failures are excluded from gameplay metrics. The portable skill, Claude and final candidate still require their own matched measurements. No current release or cross-runtime performance conclusion follows from these historical samples.
