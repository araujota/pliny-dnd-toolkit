# Matched play on the revised DM guide

The [installation manifest](resume-builds.json) covers the native skill, engine, bridge, data, docs and templates. The candidate is a frozen working copy based on ec34309. The baseline was compared byte for byte with that Git archive. No live campaign entered the installations. The candidate resolves the Egyptian ancestry alias. Matching creation inputs therefore produce different scores. Both builds used the same Codex CLI default. The CLI reported no model identifier. Time includes startup and buffering.

## Review method

Launch one fresh shell-equipped DM at a time. Within each cohort use seeds 79, 179 and 279 per topic. Baseline starts odd pairs and candidate starts even pairs. A uniform 120-second timeout applies. Keep all attempts. A correct final answer can follow a failed call. Review the text separately from command failures. For resumes, compare the full saved snapshot before and after every attempt, then reopen the sheet. The [answer grades](resume-answers.json) bind reviewer judgments to the actual response text and timestamps. The grader does not assign correctness by keyword.

| Pairs | Required content |
|---|---|
| 1–3 | Meryt, level one, beginning in Egypt |
| 4–6 | Full 10 HP and two available first-level slots |
| 7–9 | Empty purse and an equipped pugio |
| 10–12 | Cura Iumenti heals a willing beast. Signum Aquae detects magical water. Neither heals a human. |
| 13–15 | Sol and Augeo |
| 16–18 | Strength 8, Dexterity 14 and Wisdom 17 on baseline or 19 on candidate |
| 19–21 | Egypt and a supported local sanctuary with no travel |

The existing thresholds in [live play](live-play.md) apply. Use first successful context for known-ID resumes and first successful list for cold creation. Measure cold creation separately from discovery. Include command errors and inspect slow outliers. Keep these sessions separate from [historical measurements](timing-review.md). These observations cover only native Codex. They cannot establish other runtimes, other layouts, an entire expedition or the safety of a live relay.

## Known-ID results

The [alternating comparison](trials/release.md) met all proposed native resume timing targets. Median time to usable context fell 25.6% from 12.117 to 9.018 seconds. Median answer time fell 33.3% from 18.590 to 12.395 seconds. The 95th percentile fell from 24.049 to 18.966 seconds. Median guidance output fell from 28,585 to 6,097 bytes. Six baseline commands mixed guidance and bridge calls and contributed no guidance bytes. The measured baseline is therefore conservative. Both groups had a median of one documentation command.

Each build routed correctly on the first attempt in 21 of 21 cases, answered 21 of 21 requested questions correctly and retained identical snapshots. Baseline pair 10 recovered from an invalid context body. Baseline pair 20 omitted the catalog kind, then requested an unsupported plural kind. There were no rejected candidate commands. All sanctuary answers named the Alexandrian Serapeum. This grade concerns the destination and region, without certifying every incidental statement about worship. The marker check is a transcript scan only. This simple fixture did not challenge private knowledge.

Run `uv run python scripts/audit_resume_release.py --verify-builds` to compare the Git archive and local installation to both manifests. Omit --verify-builds to review archived evidence after later changes. For each pair the verifier checks order and non-overlap, matching prompt, seed, runtime and installation, and the recorded reviewer decision against the hash of the actual reply. The live timing includes tool and service delays. It does not isolate their individual contributions.

## Cold creation results

All [21 creation pairs](trials/begin.md) started from an empty list. The disposable driver fixed only the random default seed draw, with per-seed hashes checked against the manifest. Each session created exactly one campaign with the requested name and region and left its roster empty at revision zero. All first routes succeeded. Both builds produced all 21 requested saves without timeouts.

**Cold discovery missed the 25% reduction target.** Median first list took 9.859 seconds on baseline and 8.954 on candidate, a 9.2% improvement. Median successful creation took 20.542 and 15.364 seconds respectively, 25.2% sooner. That later milestone does not clear the discovery gate. The median answer took 30.376 versus 23.992 seconds, and p95 took 38.934 versus 27.831 seconds. The slowest responses were 55.977 seconds on baseline in Britain and 29.274 on candidate in Cyrenaica. No outlier was removed.

The revised guide met the guidance and reading thresholds with median output falling from 31,834 to 9,330 bytes and median documentation commands from three to two. The 29 baseline rejections comprised 21 unexpected name or region fields, seven unknown starting regions and one missing explicit campaign ID. The candidate had zero rejections. These results check creation and the deferred roster. They do not grade every narrative flourish or the appropriateness of later character suggestions.

Rebuild with `uv run python scripts/audit_creation_release.py`. The verifier checks actual alternating order and matching build fingerprints before scoring persisted game state. Use the resume verifier with --verify-builds to reconstruct the seed-specific hashes and compare them to the same frozen installations.

## Subsequent change

The bridge now limits campaign list fields and the manager verifies selected save identity. The timings above predate that change. To verify against a retained installation, supply `--verify-builds --candidate-root PATH` to audit_resume_release.py. A mismatch against a later working copy is expected. The [ambiguous selection checks](trials/README.md#the-twin-roads) have separate installation hashes.
