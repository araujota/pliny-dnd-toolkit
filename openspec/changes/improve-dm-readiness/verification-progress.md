# Implementation verification

The automated checks below use a working tree based on ec34309. See [the independent DM results](trials/README.md) for separate live evidence, exclusions and observed failures. Repeat both against the final frozen candidate before release.

| Check | Observed result |
|---|---|
| uv run python -m pytest -q | 1,280 passed including campaign recall, sparring, interpreter and attribution checks |
| scripts/validate_rules_data.py | Passed |
| scripts/sync_agent_skills.py and scripts/document_operations.py | No drift |
| openspec validate --all --strict | 21 passed |
| agent_playtest.py | 22 passed, including all 32 regional contexts, 321 atomic turn commits, 184 actions, 22 reloads and six fights |
| supplemental_playtest.py | 10 passed, including a continued expedition and a named opponent |
| boundary_playtest.py | 11 passed using an isolated copy for the installed launcher |
| turn_fault_playtest.py | Passed failed commit and lost reply on a decisive spell. XP went from 275 to 300 and one slot was spent. |

The scripted exercises used an empty temporary PLINY_TEST_ROOT. Run the main exercise before supplemental and boundary, which read its synthetic expedition. The migration tests used separate temporary installations and an injected write failure. Feedback exercised a loopback stub only. No hosted room was contacted.

## Regional and economic follow-up

The [coverage ledger](region-ledger.md) reports all 32 regions with at least two ordinary animals and a local departure. The six added links reuse peaceful forms. The route matrix exercises access flags, both directions, partial progress for multi-hour legs and immediate arrival for one-hour legs. All four scripted exercises ran again after the British and Cyrenaican corrections and the revised allocation guidance.

Gaulish catalog trade goods use a 0.9 factor. A positive quote rounds down with a minimum charge of one as. A negotiated 200 cp potion was paid with 50 sesterces in a neutral market. The default catalog price remains 500 cp.

## Outstanding evidence

- See region-ledger.md for the catalog audit. Counts and in-world faction goals do not authenticate historical statements.
- Regional action profiles now run on opt-in encounters. tests/test_action_profiles.py checks initiative ties, resource expiry, deterministic recharge, reload, combat and a single loot claim. The [2014 monster rules](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/monsters) inform timing. Text options spend resources and require DM adjudication. Regional wind and the sphinx ward have typed handlers.
- tests/test_wild_shape.py compares the grant names and policy immediately before and at each Moon and Feral Master threshold. Unsupported upgrades are visible as false. Other rangers no longer advertise the Feral Master feature.
- tests/test_regional_drops.py verifies seven regional special drops at zero and guaranteed chance, below threshold and outside their region. One percent is an authored gameplay choice, starting at CR 11 or CR 17 for the legendary item. Gem pools represent portable treasure, not mineral deposits. Existing enemy tiers retain their authored weights except CR 5–10, now 70/25/5. The 50/30/15/4/1 fallback applies to bands without their own weights. Strict local availability can lower awarded rarity. Verify the remaining economy requirements before archive.
- Keep the independent trials and timing gates open until the paired protocol in live-play.md is actually run. Scripted runs are supplemental.

## Follow-up verification

The local multiplayer guard suite passed 20 tests. A loopback resolver exercised a lost response, recovery with the same dispatch key, a single committed step and publication recovery. Redirects were refused. The relay package passed its type check and nine tests. External Telegram and hosted Hermes delivery remain unverified.

In Lugdunensis the ordinary regional magic draw reserves 40% for local themes and 60% for portable imports. The fictional supply route runs from Massalia to Lugdunum, then along petitioners_path. Both pools must exist in the selected tier. A normal rare enemy roll falls back to uncommon because the golden sickle is reserved for its separate special roll. A saved rare container retains rare. The shared loot and regional regression run passed 281 tests. The 40% rule is a game convention.

See [the trace index](trials/index.md) for the independent sessions. Refresh with uv run python scripts/audit_live_trials.py --write after reviewing new sanitized files. Missing decisions, a changed fixture or inconsistent revision history fail verification. This cannot assess player-facing prose.

## Campaign continuity

The porter's statement in decision 15 did not survive the original check. The updated skill asks the DM to record an attributed party fact alongside an established turn, or after a successful contingent check and before revealing its clue. The normal context request supports a focused query. A separate campaign_recall read uses the same selection. Ranking uses distinct normalized word matches and reverse save order. Corrections suppress the old account in new recall results. Legacy narrative beats retain their original recent window. No automatic migration guesses what a party knew.

In an in-process diagnostic, ten calls over 1,000 synthetic observations produced median elapsed times of 2.21 ms for recent facts, 7.21 ms for a matching keyword and 6.66 ms for a miss. The fixture used sequential boat IDs, a short arrival statement, a common source and two tags per record. These measurements exclude disk access, shell overhead and model wait. They do not establish the paired live latency target.

The 60-cue Egyptian campaign and one explicit speaker clarification reached revision 39. See the [arc review](trials/README.md) for misses and the [decision index](trials/index.md) for raw timings and sanitized command traces. Independent reruns used a separate updated installation. The combined results do not close the paired multi-runtime protocol.

## Follow-up on correction chains and regional sources

The [passage register](region-ledger.md) now includes 93 evidence records across all 32 regions. The test checks a matching and mismatching region, 78 and 80 CE exclusions, mutation isolation and default context in 79 CE. The ancient literary links were checked against named anchors in the consulted translations. All 96 core paragraphs have explicit evidence mappings. Linked catalog entries are audited separately.

The later correction-chain test uses a second revision of the same account. Queries for either discarded direction retrieve the latest description and mark the earlier terms separately. An independent account with a current matching term ranks ahead of a historical match on a tie. This extension postdates the four independent memory trials and the frozen resume benchmark.

## Native resume benchmarks

The [alternating cohort](trials/paired.md) missed the first-list discovery target. The [known-ID follow-up](trials/direct.md) reached campaign context in a median 8.558 seconds compared with 11.730 seconds on the historical control. See [review and limitations](trials/README.md). All 21 direct sessions supplied a focused query. Claude authentication still failed on the seed 179 retry.

## Cold creation and connector recovery

The [cold comparison](trials/cold.md) covers 21 fresh campaign pairs. Initial list latency missed the target despite zero rejected candidate commands. The full Python run passed after the stable intent terms were added. The relay test suite passed 9 tests and TypeScript checking succeeded. The isolated scripted replay passed all 44 checks. This repeat used a different generated campaign and recorded 136 atomic turns, 78 actions, 15 reloads and four fights in the main suite. Counts in the earlier table belong to the earlier run.

The two-seat connector test exercises real command processes and loopback HTTP only. Solo context makes no relay request. Host enablement retains the campaign ID. Incomplete decisions block the early step and solo bypass. Two watcher invocations send identical jobs, then two separate host processes race the same step. One receives the original commit and one the replay. A changed request fails, publication succeeds, and only one resolution receipt survives. Empty and malformed wake results cannot mark the job dispatched. This covers the transport contract without connecting to a real bot or provisioned Hermes profile.

## Regional testimony and privacy

[Original sessions and matched replays](trials/regional.md) cover one resumed decision in every region. Each recovered an old mistaken claim and checked it against regional evidence. Four original sessions unnecessarily opened private records. All four targeted replays stayed within the public material and preserved revision 2. See [review notes](trials/README.md#recovering-disputed-testimony-across-32-regions) for narration limitations. The Python suite passed 1,282 tests before the final report parity assertion. The complete regional, skill and trial tests were rerun after publication. The historical evidence review, other runtime and full live matrix remain open.

## Sacred fish and shared definitions

[Six matched decisions](trials/fish.md) and [one geography follow-up](trials/codex-candidate-native-179-fishgeo07.json) cover two passages from the same chapter, eight regional catalog associations and a Greek islands control. See [review](trials/README.md#sacred-fish) for errors and interpretation. One intermediate suite found two definition parity failures. The corrected suite passed 1,300 tests. The ledger now has 95 claim records. Other linked records still need review across all 32 regions. No evidence here establishes the remaining runtime, human review or multiplayer gates.

## Trade provenance

The [ledger](region-ledger.md) separates 78 ordinary supplies, six reviewed associations and 59 unresolved trade listings across 143 regional item rows. Four additional magic items have limited material evidence links. [Five synthetic decisions](trials/trade.md) recovered all 16 requested stock entries and all nine expected passage IDs. The Python suite passed 1,341 tests before the report assertion was added. The subsequent stock and evidence-index run passed 41 tests, including the report drift check. This sample covers advice only.

## Host publication and party memory

[Four independent host sessions](trials/README.md#host-decisions-with-an-isolated-relay) exercise registration, a missing intention, sealed resolution, publication and reopened party recall. One original status read failed. Its replay completed without rejected commands. These tests use an offline transport double. No real service credentials or messages were involved.

Eight malformed publication responses reproduced the missing acknowledgment check. The corrected connector rejects them, including when the remote side already accepted the narration. Retrying exactly preserves both the revision and receipt. A Unicode boundary test covers drafts too long for the remote service. Python passed 1,352 tests before the extra evidence assertion, then the five evidence tests passed separately. Nine relay tests and TypeScript checks passed. The remaining live matrix and independent runtime review stay open.

## Whole campaign and reporting controls

[Five synthetic sessions](trials/README.md#moving-campaigns-and-private-feedback) cover offline relocation, verification, hosted refusal and both feedback consent states. The first move exposed an unrelated note in the DM's tool output. Private verification avoided it on replay. The initial full run passed 1,363 tests before the additional picker and evidence checks. All 16 migration tests and six live evidence checks subsequently passed. The collector now covers 255 trials. Reporting used a stub only.

## Older campaign knowledge

[Six live recall sessions](trials/README.md#oldest-message-beyond-the-original-result-limit) exposed a control failure when message IDs could not be guessed. Four updated sessions followed continuations successfully. The complete run passed 1,368 tests before the last context, ranking, normalization and trace assertions. All 19 recall and live evidence tests passed afterward. Large histories still require a scan. No private index is written or transferred.

## Survival boundary review

[Six fresh DM decisions and one group follow-up](trials/README.md#survival-and-party-rest) covered both natural extremes, both thresholds, failed Medicine and guarded aid. Invalid party lists and malformed hit-die maps now fail before a rest can advance time. The full Python run passed 1,388 tests before the new archived-trial assertions. The separate survival and evidence suites exercise those assertions. These trials use Codex on synthetic fixtures and do not cover every runtime or every encounter variation.

## Alias handoff and form exhaustion

[Four DM sessions](trials/README.md#public-commitment-handoff) tested saving a promise and recovering it under a different name. The revised skill teaches aliases and an explicit kind fallback. Recall now indexes the validated public kind. Across 275 archived trials, 219 candidate traces contained a literal shell invocation of pliny_agent.py context. Of those 143 contained the string query in the first such command, including both traces on index 293d030e2. The 76 misses were on four older skill hashes. This is a command-text diagnostic across different workloads. It cannot prove input validity or campaign-wide compliance.

[Three wounded wolf decisions](trials/README.md#wounded-wolf) confirmed restoration across 8, 9 and 13 damage. Form discovery now explains actor and charge locks, retaining voluntary reversion at zero charges. The full run passed 1,397 tests. Three subsequent restarted-bridge regressions for the same damage boundaries and replay passed separately. All 21 OpenSpec deltas validated. The live probes are excluded from speed comparisons because the series overlapped.

## Combat resumption and automatic advancement

Eight synthetic Codex decisions covered [healing and action exhaustion](trials/README.md#chapel-healing), [movement and reaction interruption](trials/README.md#shore-movement-and-interrupted-departure) and [concentration](trials/README.md#sustained-flame). The current turn's action and bonus usage are visible in compact. A late deployment can no longer overwrite a bonus action. When a defeated actor ends the round, conditions and Wild Shape duration now advance after the actor is saved. The full run passed 1,412 tests before the final flame evidence assertion. All 23 archived evidence tests passed afterward. The 283 recorded sessions include controls, failures and repeat runs. They do not establish all gates across runtimes.

## Material provenance

[Three merchant decisions](trials/README.md#merchant-authentication) covered five existing listings. The regional ledger now records 103 reviewed sources and 11 reviewed stock associations. Another 54 stock associations remain unverified. The full run passed 1,422 tests. The subsequent live evidence assertions passed in the 26-test evidence suite. After reviewing the Italian price list and Egyptian locator wording, the world guide now narrows quotes and preserves edition labels. All 13 skill contract checks passed. The wording update has not been independently replayed.

## Provenance cautions

[Three merchant trials](trials/README.md#lead-jet-and-pigment) tested two regions, including a revised British account with an alternative interpretation. The ledger separates 12 reviewed stock associations, three cautions, 50 unverified listings and 78 ordinary supplies. Its 108 reviewed objects and passages include evidence for limits on what can be claimed. The full run passed 1,441 tests on the material changes. The later context header, source and evidence checks passed in a targeted run of 275 tests. Across all 32 regions the undated description is absent from 79 CE turn context and the corresponding dossier baseline remains available. The live merchant trials preceded the header change. No second runtime was exercised in this cohort.

## Regional keys and port commerce

[Four independent synthetic decisions](trials/README.md#port-commerce-and-production) checked seven listings. The first Indian reader guessed an invalid region twice. The new header gives the actual key even at a 350-token budget and unknown-region errors explain recovery. The repeated reader succeeded on its first regional queries. The ledger includes 116 source records, 16 affirmative stock associations, six cautions and 43 unresolved associations. The full suite passed 1,493 tests before adding the archived sailing assertions. The live evidence suite passed separately.

## African stock and merchant navigation

Six fresh synthetic DM decisions examined ten listings. The register now has 126 sources. Of 143 regional stock entries, 20 have supportive evidence, 12 carry provenance cautions, 78 are ordinary supplies and 33 still need review. [Four matched replays](trials/README.md#single-item-merchant-replays) showed that shorter reads and accurate historical answers can still accompany unsolicited prices. Single-item relevance remains open in Byzacium. All ten sessions used Codex.

## Tack, wine and worked stone

The regional ledger now counts 131 reviewed sources, 24 positive stock associations, 15 cautions, 78 ordinary supplies and 26 remaining unverified listings. [Three tack readers](trials/README.md#shared-leather-tack) and [two wine readers](trials/README.md#wine-and-marble) challenged unsupported claims and preserved the saved revision. [Three replays](trials/README.md#merchant-identity-replays) retained prices and sources while avoiding unsupported pronouns for the merchant. These eight Codex sessions do not cover a second runtime. The full suite passed 1,550 tests before the replay assertions were added. The subsequent live trace suite passed 45 tests.

## Specialty goods and fauna navigation

The [stock ledger](trials/stock.md) links each of 65 specialty listings to at least one resumed synthetic session with the expected region, item, source IDs and numerical price. The 34 positive associations and 31 cautions are distinct from 78 ordinary supplies. A caution records the boundary of an inference, leaving actual origins open. The regional register has 154 sources. All 15 existing dated animal records now resolve from regional creature listings through the separate fauna register. [Two Achaea readers](trials/README.md#boar-at-the-sanctuary) found the festival hunt and preserved the pending decision.

The full run passed 1,631 tests before adding the two boar transcript checks. The final targeted stock and live evidence run passed 188 tests. Nineteen more Codex trials bring the archive to 332. These sessions do not verify Claude, the remaining catalog links for people, patrons, enchanted items or creatures, or the separate stress and multiplayer gates.

## Patron evidence and regional replay

The 79 CE query now returns local patron testimony on request. Eighteen of 32 regional listings have reviewed links, including the earlier Syrian entry. The [17 new cases](trials/patrons.md) returned the requested evidence in one patron read each. The two installations had medians of 22.378 and 21.236 seconds. [Manual review](trials/README.md#local-patron-advice) records the extra context call and a separate corrective Bithynia replay. The archive contains 350 trials. These were Codex pilots. The Claude skill layout passed offline installation checks only.

The [fixture builder](live-play.md#rebuild-a-courier-trial-locally) reproduced the first Achaea hash before the five extra dossiers were installed, then identified the changed build and matched the Bithynia hash. The full suite passed 1,673 tests before the new patron transcript tests and final guidance. The subsequent targeted run passed 358 tests. Fourteen regional patrons and the remaining linked content and live gates still require review.

## Remaining patron dossiers

[All 32 regions](trials/patrons.md) now have a reviewed patron decision. Twenty-one use historical or literary testimony, seven identify invented figures with contextual sources and four have later or undated comparisons only. The 15 new synthetic Codex sessions included Syria as a positive control. [Review observations](trials/README.md#patron-coverage-across-the-setting) distinguish historical attribution from pact mechanics. Median time to the last message was 21.643 seconds for six sessions on the first new installation and 24.567 seconds for nine on the second. The sessions overlapped and the questions differ.

The full suite passed 1,727 tests before the final transcript checks and editorial restart test. The subsequent targeted suite passed 388. The archive contains 365 sessions. These runs do not verify other runtimes or complete the remaining people, magic, creature and multiplayer reviews.

### Personal knowledge and regional context

The full suite passed 1,766 tests before adding the 11 archived decision checks, which passed separately. The regional evidence and player guide subset passed 256 checks after the hybrid reference correction. All 21 OpenSpec items validated strictly. The Egyptian conflict fixture rebuilt with the archived digest. See [people and personal knowledge](trials/README.md#people-and-personal-knowledge) for reviewed answers and runtime exclusions. The first eight regions account for 21 of 62 people associations.

### Complete people roster sweep

All 1,847 tests passed together after the archive index was regenerated for 400 trials. The initial check caught index drift during the import. All 62 listings across 32 regions have locally scoped links. The 24 additional live decisions and the correction to the Lesser Armenia dossier are recorded in [the roster review](trials/README.md#remaining-people-rosters). The edited paragraph and its fictional crossing example were reviewed against Pliny 6.23–26 and their fingerprints refreshed. All 21 OpenSpec items validated strictly.

### First enchanted object review

The suite passed in two disjoint batches, with 1,818 checks outside the two archive modules and 73 checks in test_live_trial_audit.py and test_magic_trials.py after indexing all 429 transcripts. The [enchanted object report](trials/enchanted.md) covers 34 placements in 26 regions and three routing replays. All retained revision 2 and the hidden marker stayed absent. The remaining 94 unlinked enchanted listings still require review. See the [material sources](claim-review.md#enchanted-materials-in-a-79-ce-game) for the distinction between a historical motif and a working game effect.

The separate direct benchmark initially misread a motif-direct filename as a numbered case. Restricting the seed to one filename field isolated the families. Both 21-pair reports now reproduce unchanged. All 77 paired, magic and live-index checks passed together after the correction.

### Named treasure reads and source checks

The archive contains 474 trials after adding 45 named-object sessions, including two matched replays. The regional ledger links 87 of 136 enchanted placements. The amber bead’s earlier northern route evidence was preserved and extended, so the 24 second-set placements add 23 newly linked listings. The remaining 49 are distributed across 20 regions. The fourth set leaves prior Egyptian paper and Indian pearl links intact.

The suite passed in two disjoint batches of 1,881 tests and 82 archive tests. The focused trace audit requires the exact requested roster and exact linked evidence. The two repeated queries reduced catalogue response size by about 44% and 43%. See [the named treasure results](trials/README.md#named-enchanted-items) for coverage and limitations.

### Regional enchanted treasure review complete

The 507-record archive includes 33 new decisions in this round. The [treasure audit](trials/enchanted.md) checks 136 distinct requested region and item pairs. Of those, 130 have a dated source for at least a bounded motif or setting and six have only separately requested comparisons. All entries remain playable. The latest 23 lore edits preserved every gameplay field when compared against the immediately preceding 84-item catalogue. The audit of targeted reads does not establish a fully paired release benchmark or Claude coverage.

The suite passed in two non-overlapping batches, 1,933 tests outside the two archive modules and 91 tests in test_magic_trials.py and test_live_trial_audit.py. All 21 OpenSpec items validated strictly. The Gaul and Iberia editorial replays, including an unusually slow initial response, are retained in the trial notes.

### Named creature reports and wolf testimony

All 2,069 tests passed in 89.28 seconds. All 21 OpenSpec items passed strict validation. Data, generated operations, skill mirrors, skill validation, regional ledger and trial audits passed. The 510 archived decisions include [three new courier and wolf sessions](trials/README.md#wolf-report-and-courier-memory). The Claude attempt failed authentication and adds no gameplay evidence. All 32 scoped wolf reads returned one Italian tradition, with no inferred local population. Of the 188 previously unlinked creature placements, 156 across 85 IDs still require review.

### Land encounters, site evidence and Book VIII

Across 28 additional synthetic Codex sessions the archive reached 538 records. See [the land report and corrected Britannia replay](trials/README.md#land-creatures-and-a-disputed-sighting) and [Book VIII timings](trials/book-viii.md). Twenty creatures now have reviewed links across 46 additional placements. All 64 sites support dated location and place reads. A failed private-marker audit identified an overlapping transcript filename. Renaming the new location repeat preserved the original private-marker cohort and restored the audit without changing its acceptance criteria.

All 2,186 collected tests passed in disjoint batches of 2,106 plus 80 in test_live_trial_audit.py and test_plinian_reports.py. Strict validation passed for all 21 OpenSpec items. Data, agent mirrors, command documents, trial and regional audits passed. Independent before-and-after comparisons of the 92 creature definitions found no action or mechanical changes. Remaining review covers 110 placements across 65 creatures. Claude and paired release gates remain open.

### Nile, serpent, phoenix and coastal accounts

Twenty-five new Codex advice runs bring the archive to 563. [Session timings](trials/water-reports.md) cover 43 new region and creature pairs across nineteen creatures and a separate Italia replay. All returned the requested creature links and the courier record. No private marker appeared and every save reopened at revision 2. One original DM overstated what missing evidence established. The [qualified replay](trials/README.md#marine-and-river-evidence) passed. No Claude gameplay result was available.

All 2,258 collected tests passed in two disjoint runs of 2,184 and 74 (test_live_trial_audit.py and test_shore_reports.py). The 92 creature definitions retained their mechanics. Data validation, generated documentation, skill mirrors and validation, regional and trial audits and 21 strict OpenSpec checks passed. Remaining review covers 67 placements across 46 creatures, along with the open cross-runtime and stress gates.

### Regional audit and final guardian placements

The [regional ledger](region-ledger.md) now resolves all 206 default creature placements through the dated public API. Of these, 191 have scoped reports and 15 rely on fauna evidence alone. The audit checked each of the 32 dossiers for locations, people, beliefs, stock, encounter choices, route departures, local fictional perspectives, limits and locators. The register has 474 scoped entries. Of those, 463 are available in normal play and 11 are restricted to explicit comparison reads (six later, five undated). Counts include repeated literary sources in different regions. They are not counts of independent witnesses.

All 96 dossier paragraphs have linked editorial reviews. The five later Tacitus bibliographic leads remain identified in the editorial ledger and are absent from the automatic source list. Explicit warnings about the limits of later testimony remain in prose. No automatic context claim should be treated as a campaign observation.

The [43 additional Codex sessions](trials/guardian-reports.md) brought the archive to 606 and reached all 67 final placements. The Bithynia routing failure and its replay are separate. All 92 creature definitions retained their mechanical fields. The [regional stress results](guardian-stress.md) cover ordinary and named combat and procedural dungeon reloads. These automated checks neither close the live feature and fault matrix nor establish cross-runtime performance.

The complete suite passed 2,358 tests in 95.10 seconds. A subsequent ledger assertion passed with the 639-test source and legend subset, bringing the collected total to 2,359. All 21 OpenSpec validations passed, along with data, skill, operation and trial checks.

The [Moon trials](trials/README.md#moon-form-duration-and-recovery) bring the archive to 612 sessions. The six decisions passed state and reply review. Claude rejected authentication before inference. Runtime parity remains open.

The [incidental memory trial](trials/README.md#incidental-memory-during-a-clock-change) brings the archive to 621 sessions. Three independently written histories passed advice and correction review. The full suite passed 2,365 tests before adding four memory checks. Those four and the 64 archive checks passed together. All 21 OpenSpec items validated strictly.

## Combat settlement and initiative

[Sixteen new resumed trials](trials/README.md#position-and-action-costs) bring the archive to 637. Three failing tests exposed Dodge persisting through immobilization. Shared settlement now cancels it while preserving positional cover. The full suite passed 2,380 tests before eight additional archive cases. A subsequent 84-test run included all 16 lane and wave checks. The isolated agent playtest passed 22 checks with 224 atomic turns and 16 reloads. Help, other outstanding decisions and cross-runtime qualification remain open.

## Help, effects and legacy spell choices

The archive now contains 654 sessions. [Seven combat decisions](trials/README.md#help-and-sustained-effects) and [ten character decisions](trials/README.md#legacy-corrections-and-advancement) cover Help duration and range, capture, sustained effects, old saves, confirmation, advancement and preflight validation. Three expected negative preview commands remain visible in the archive. The isolated playtest passed 22 checks. The full suite passed 2,407 tests before the final capacity change and five new cases. A subsequent targeted run passed 111 checks including the updated progression, previews, capacity and archive. Runtime parity and the full cross-gate matrix remain open.

## Passage and named custody

[The fare pairs](trials/README.md#east-bank-fare) and [keeper and dungeon trials](trials/README.md#keeper-and-dungeon-custody) add 23 native Codex sessions, bringing the archive to 677. One historical snapshot read exposed a synthetic private note to the DM. The scoped replay avoided it. Fresh Claude authentication returned 401 with zero input tokens and is excluded. The full suite passed 2,420 tests before the final custody additions. The subsequent 104-test subset includes all new cases. The isolated playtest had 20 passes and a party defeat that prevented the subsequent outdoor boss scene. All 21 OpenSpec items validated strictly.

### Gate 5 follow-up
The [check and clock controls](trials/README.md#resumed-checks-and-midnight) cover individual check recall, pursuit termination, expired form and coincident deadlines. An undated 23→1 change previously consumed zero hours. Both undated and subsequently dated transitions now consume two hours. See tests/test_travel_clocks.py and tests/test_check_trials.py. Paired runtime acceptance remains open.

Two [custom relationship inquiries](trials/README.md#directed-links-in-the-serapeum-register) verified direction, jurisdiction and absence of implied testimony. Each ran independently on Codex.

### Gate 6 follow-up
[Six first aid sessions](trials/README.md#first-aid-on-the-deployed-line) verified distant refusal, adjacent aid and an authorized approach. Tests also cover previously accepted distant direct healing, rescue and capture. [Three recovery sessions](trials/README.md#custody-and-treatment-before-a-shared-rest) verified separate treatment, release and a shared rest. These are Codex candidate results. Cross-runtime and paired coverage remain open.

### Gate 7 follow-up
[Eleven Serapeum decisions](trials/README.md#serapeum-testimony) exercised direct and absent observers, secondhand knowledge, report effects and jurisdiction. The first reporting DM volunteered an account detail. The revised DM avoided the text and still applied the correct policy. Direct regression tests cover same-site and remote ID collisions, unspecified locations, multiple observers, duplicate reports and improper office access. These Codex trials do not establish complete regional or cross-runtime coverage.

### Gate 8 watcher, delivery and contention

[Four watcher sessions](trials/README.md#synthetic-watcher-handoffs) used synthetic isolated transport. The host now rejects changed intentions before publication, checks acknowledgement identity and stops on a conflicting completed decision. Eight independent CLI processes raced one step on a loopback relay. One committed and seven recovered the receipt. Separate eight-worker manager tests used both identical and distinct step keys, checking one saved roll and rejection of stale alternatives. The [host suite](../../../tests/test_multiplayer_guard.py) passed 53 cases. The relay package passed type checking and nine tests. The isolated playtests passed 22 main, 11 boundary, 10 supplemental and one blocked-commit and lost-reply scenario.

The receiver never contacted a live bot or Hermes. The wake trial establishes that the host submitted one correct request to an accepting receiver. It cannot establish execution by an external model, availability of a supervised live service or delivery to a real client.

### Version check and claim audit

The [historical timing review](timing-review.md) reconciles 105 unique cold and resumed sessions against the baseline Git archive and both retained candidate installations. The cold list metric and initial resume list metric missed their targets. The [claim index](trials/claims.md) separately checks all regional evidence projections for 78, 79 and 80 CE in both ordinary and editorial mode. Its links establish that a record was returned, not that every claim in a multi-record answer received a substantive interpretation.

### Dated claims and resumed decisions

The [claim audit](trials/claims.md) found 474 of 474 reviewed IDs returned after a same-region resume. The [decision audit](trials/provenance.md) checks 32 wolf rulings, two late comparisons and 15 fauna associations. Four historical controls preserve revision and commit evidence. The 45 new sessions additionally preserve full snapshot equality. Read [the interpretation notes](trials/README.md#animal-listings-and-possession) before scoring these sessions. A successful retrieval alone does not close 20.2 or the cross-runtime release gates.

### Fact retrieval follow-up

The full Python suite passed 2,548 tests on the revised engine and neutral-example skill. After adding the final transcripts and extending the decision ledger, 396 targeted tests passed. All eight final [replays](trials/README.md#keyword-coverage-and-acquisition-replays) reproduced their archived build fingerprints in disposable installations. All 21 OpenSpec items passed strict validation. The rules check, generated operations reference, skill mirrors, canonical skill validation, archive audits and baseline hash reconstruction passed. The archive contains 775 attempts, including rejected calls and authentication failures. Claude continues to lack a successful authenticated inference. Keep cross-runtime gates open.

### Current native comparisons

The [alternating rerun](resume-review.md) adds 42 known-ID and 42 cold sessions. All 84 requested outcomes were correct. Read-only sessions retained full snapshots. Candidate commands had no rejections. Median resume context passed at 25.6% sooner, and cold list discovery missed at 9.2% sooner. The archive now holds 859 attempts. Cross-runtime, layout and broader gameplay gates remain open.

After both archives were synchronized, the full Python suite passed 2,572 tests. All 21 OpenSpec items passed strict validation. Both release verifiers passed, including reconstruction of the baseline and comparison with the current native installation.

### Safe campaign selection

The full Python suite passed 2,575 tests after restricting list metadata and checking manager identity. The subsequent 410 targeted tests included the three new [ambiguous-title decisions](trials/README.md#the-twin-roads). Both timing verifiers passed on archived evidence, including a baseline Git comparison and reconstruction using the retained installation. All 21 OpenSpec checks passed. The revised installation needs separate timing. The archive contains 862 attempts.

### Gate 1 transformation restrictions

[Fifteen independent decisions](trials/README.md#feral-master-and-moon-restrictions) exercised nine initial eligibility and resource cases and six follow-ups. Two initial explanations were incomplete. The first level-six correction exposed the placeholder CR issue. Both final ranger decisions passed. All 33 targeted transformation tests and 2,594 full-suite tests passed. All 21 OpenSpec items passed strict validation. Both timing cohorts remain verifiable against the retained historical installation. The 877 archived attempts include earlier failures and exclude no observed gameplay error from the review. The hosted and cross-runtime portions remain open.

### Gate 1 and 8 host recovery

[Six isolated room decisions](trials/README.md#hosted-moon-and-reconnect) confirmed that a fresh host can discover the prior transformation without a second use, and that an altered seal blocks publication. The full Python run passed 2,606 tests. The 68 focused checks included three additional missing or mismatched receipt tests. TypeScript checking and nine local relay tests passed, as did all 21 OpenSpec validations. The archive contains 883 attempts. These observations do not establish external delivery, cross-runtime or exhaustive per-mode fault coverage.

### Gate 2 turn endings

[Ten fresh DM decisions](trials/README.md#turn-endings-and-active-effects) checked typed defenses, successful concentration, natural expiry and exact redelivery. The archive contains 893 attempts. The Python suite passed 2,615 tests before adding the five archived pair checks. All 40 focused checks passed afterward, including the fact search and incidental memory tests. All 44 scripted scenarios, the historical timing verifiers and 21 strict OpenSpec checks passed. These supplemental native sessions leave paired runtime and mode coverage open.

### Gate 3 starting assets and approvals

[Ten synthetic decisions](trials/README.md#approval-and-starting-inventory) exposed silent loss of stock, patron and purse choices. On repeat all five first previews reflected the intended stock. Two authorized commits per group survived exact replay. The five initial and five revised sessions preceded the last passport range checks. Regression tests separately cover formerly accepted negative quantities, unsupported gear, altered requests, late failure rollback, omitted coins, malformed non-cash wealth and nonportable counts. Legacy loading remains separate. The full Python run passed 2,657 tests before the five archive checks were collected. The focused suite passed 67 tests and the five strengthened transcript checks passed again. All 44 scripted scenarios, 21 strict OpenSpec checks and both frozen timing verifiers passed. The archive holds 903 attempts. Cross-runtime, per-mode and release timing work remains open.

### Gate 4 payment pages

[Four new fare decisions](trials/README.md#the-eleventh-fare) brought the archive to 907 attempts. Two of three original decisions matched the withheld outcomes. The separate explicit-debt case passed with exactly one charge. The full run passed 2,663 tests before adding four recorded observations. All 30 focused tests, 44 scripted scenarios, historical timing verifiers and 21 OpenSpec checks passed. The compatibility argument after_key still supports explicit key lookups and does not protect against interleaved writes. The DM procedure now uses revision-bound cursors.

### Gate 5 historical checks and expedition outcomes

[Three new decisions](trials/README.md#repeated-checks-at-the-east-quay) bring the archive to 910 attempts. The Python run passed 2,671 tests before the three archived observations were collected. The focused run passed 33 tests. All 21 strict OpenSpec checks and both frozen timing audits passed.

The uncontrolled expedition lost all three party members in round 14. The original survivor scenario and rescue assertion reported two spurious failures with zero exit status. Rechecking the same saved defeat with the revised runner gave 41 passes, one gameplay loss and two unavailable follow-ups across 44 scenarios. A separate controlled small dungeon reached victory and all 44 checks passed. A disposable copy with a false victory report failed the missing rescue hook assertion and exited nonzero. Preserve the defeat when reporting coverage. No live external delivery or Claude session was exercised here.

### Gate 6 Medicine and later recovery

[Six synthetic decisions](trials/README.md#first-aid-under-adverse-conditions) bring the archive to 916 attempts. All six matched the reopened state. The first aid change preserves the original die stream and adds the appropriate second die only when needed. Two additional engine controls rejected capture after surrender or retreat. The full run passed 2,678 tests before the added transcript and departure checks. All 64 focused tests, 44 controlled scripted checks, 21 strict OpenSpec checks and both historical timing verifiers passed. The trials used the native Codex skill only.

### Gate 7 simultaneous observation and receipt

[Four fresh synthetic DMs](trials/README.md#two-sources-for-one-theft) separated seeing a theft from receiving a report. All eight answers agreed with the saved evidence. In the slowest run 66.433 seconds elapsed between retrieval and delivery. No cause was established. The archive has 920 attempts. These four used native Codex only.

The full suite passed 2,690 tests. The four new transcript checks were added after collection and passed separately with the other 11 witness checks. All 44 controlled playtests, 21 strict OpenSpec checks, skill and operation synchronization, evidence audits and both frozen timing verifiers passed. The frozen samples describe their original builds.

### Gate 8 receipt identity and interrupted delivery

[Four synthetic recovery decisions](trials/README.md#a-promise-interrupted) bring the archive to 924 attempts. The DM preserved the older save and pending journal when the receipt disappeared. In two lost-reply sessions only the journal moved forward. The already-presented session left both files alone. The guide replay fixed an omitted argument but took longer.

The full suite passed 2,710 tests before the four transcript tests were collected separately in a 33-test focused run. All 44 controlled checks, 21 strict OpenSpec checks and evidence audits passed. Direct saves now preserve type-only changes and solo and hosted retries reject them. Hosted coverage here used a synthetic relay in automated tests. These sessions do not measure Claude or a live relay.

### Gate 7 specialty price attribution

All 65 [specialty listings](trials/stock.md) now link to one [reviewed price excerpt per item](stock-answers.json). The previous number search could credit an unrelated price in the same answer. Reviewed names include three explicit wording variants. The audit checks each transcript digest, successful reads by the answer time at revision 2, the item, all linked evidence IDs, the named excerpt and its single price. Sixteen tests cover ties, shifted prices, failed reads, changed evidence and other exclusions. This verifies a DM's quoted game price, separate from historical provenance or a settled purchase.
