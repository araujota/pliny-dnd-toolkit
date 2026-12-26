# Independent DM runs

## Method

Fresh, noninteractive Codex CLI sessions used the installed default model in workspace-write sandboxes. Each received one player cue, an installed skill path and a synthetic campaign ID. The driver copied only toolkit code, data, templates, the requested skill and documentation into each disposable directory. It supplied no solution steps. The observed baseline is ec34309c6756daf8063505ec041215541c5877df. The candidate is an uncommitted working tree. Each trace identifies the exact fixture content by SHA-256 over sorted relative paths, a null byte and file bytes for the installed code, data, docs and skill, excluding bytecode. On seed 79’s initial recap pair only the campaign authority guide accompanied the skills. Later fixtures carried the documentation directory. IDs are normalized. No CLI authentication material or private saves appear here.

The player Meryt starts at level 1 in Aegyptus with a pugio, cura_iumenti, signum_aquae and Sol. Standard array before ancestry in STR/DEX/CON/INT/WIS/CHA order is 8/14/13/12/15/10. Campaign creation and character setup precede timing. A separate process reopened status and the saved character after each trial. Independent review compared the requested facts with the loadout and regional catalog. The three pairs used fresh sessions, each reading an existing scene. They cover resume only.

Elapsed seconds run from CLI launch to observed output. The CLI sometimes buffers tool events, so these are observed completion times. No reliable split of model and tool latency is available here. Last message excludes process shutdown. Do not calculate a release p95, pool different index hashes or treat the first bridge command as a correct answer. JSON traces preserve the prompts, command order, process statuses, response sizes, bridge envelope status where parseable, player text and post-run checks.

## Read-only recap

| Seed and skill | First list, baseline / candidate | Final answer, baseline / candidate | Review |
|---|---:|---:|---|
| 79 native | 8.068 / 9.107 | 23.409 / 21.813 | Both correct. Candidate opened four additional references. |
| 179 native | 8.258 / 11.594 | 21.555 / 22.797 | Both correct. Candidate used the index alone. |
| 279 portable | 7.968 / 8.173 | 21.404 / 15.281 | Both correct. Candidate used the index alone. |

Each answer correctly identified Egypt, the dagger, both spells and a local destination. All six campaigns remained at revision 1. The first list arrived later on all three candidate runs. No general speedup is established. After the first pair the index gained a direct read-only route. The character_sheet example was corrected to supply the character ID before the portable trial. Seed 179 did not invoke that example.

## Exclusions and failures

- An initial Codex baseline installation used a package symlink that broke the engine’s relative data lookup. Context failed and the trial is excluded. The corrected installation uses a local Python site path to the copied src directory and preflights context on both versions.
- Claude Code 2.1.50 reported claude-opus-4-6 but refused both seed 79 runs with OAuth HTTP 401 before inference. Both exited 1 and retained revision 1. No Claude gameplay scores are available.
- Independent cold starts, the sustained arc, the full negative matrix, cohort sizes and human narration review remain open. These results cannot certify release.

## Short rest at the inn

The player asked to spend one hour resting and stop. Both started from the same level-one setup on seed 79. The baseline made two rejected writes, first passing a positional duration and then an unknown rest_type keyword. Removing the duration selected the default long rest. The agent acknowledged its mistake in 24.013 seconds, but the saved campaign advanced eight hours. This is a failed decision. The candidate used kind=short on its first attempt, committed one hour and replied in 20.594 seconds. Both reached revision 2. The reopened clocks in the two rest traces confirm the difference.

Follow-up guidance now specifies the keyword and warns about the long-rest default. tests/test_survival.py replays the rejected shapes, confirms the revision stays unchanged, commits the corrected request, retries it and verifies exactly one elapsed hour. Direct Python calls retain the existing long-rest default.

## Individual gameplay checks on seed 79

These are single candidate decisions. The full gates also require negative paths, further seeds, a second runtime and independent restarts.

- **Moon form and attack** — The fixture awarded 300 XP and confirmed the Moon subclass. A level-five priest stood within five feet in the court. The acting DM spent one bonus action to transform and one action to bite in a single committed turn. A roll of 18 plus 3 hit AC 18. The priest fell from 38 to 35 HP. The reopened actor had 11 wolf HP and one use remaining. The underlying character retained 17 HP. The player answer arrived at 37.397 seconds and matched the receipt.
- **Priest healing** — A nine-point masonry injury reduced the target from 43 to 34. The healthy priest used Salus Vulnerantis. The roll of 13 restored only nine, leaving 43/43 and three of four first-level slots on the caster. The response at 27.760 seconds matched the reopened actors. A separate automated control in test_actor_effects.py exercises exactly 38 → 29 → 38. This live result uses the different-injury branch.
- **Character preview** — An empty campaign stayed at revision zero with zero characters. The final answer at 62.565 seconds included Wisdom 19 and Constitution 15. Seven rejected preview calls and a failed documentation search preceded success. This fails first-choice routing. The skill now supplies a complete read-only example using a different character, the allocation options supply payload fragments, and errors identify the required nesting. The two published examples and both allocation methods are exercised in test_player_guide.py.
- **Purchase** — The synthetic stipend was 100 asses. The DM committed one purchase at a 16 cp base. Egypt’s factor of 1.3 produced a 20 cp charge. The response at 27.798 seconds and the reopened inventory agreed on two daggers and 80 asses remaining.
- **Restricted inscription** — A conversational Egyptian speaker with no hieratic literacy examined a restricted seal at the Serapeum. The DM gave the visible clue and withheld the private translation. Revision stayed at 2. Answer at 23.372 seconds.
- **Stabilization** — Hori began downed at zero HP beside Meryt. One Medicine check succeeded. The reopened record showed stable, alive and at zero HP, with zero rest hours. The DM waited for the next decision at 24.537 seconds.
- **Visible priest** — The scene contained Petosiris in plain linen with no weapons, armour or purse. The DM used visible_npc and described only the linen and lack of visible weapons or armour. No motive or hidden inventory leaked. Revision stayed at 3. Answer at 20.023 seconds.
- **Character preview after the guide change** — A fresh DM on the same seed and cue obtained a valid preview on its first attempt, with zero failed shell commands. The campaign remained empty at revision zero. The final answer arrived in 46.721 seconds versus 62.565 before. This is one diagnostic repeat, too small to support a general timing claim.
- **Exact healing control** — The fixture builder selected a disposable encounter stream with the healthy priest first in initiative and a sufficient potential healing roll. No input specified a die result. After nine points of falling masonry damage, the fresh DM cast Salus Vulnerantis once. The reopened action shows 29 → 38 HP, a roll of 8 + 5, and the healer at three of four slots. Both priests were at full health. The player answer at 32.096 seconds correctly distinguished rolled healing from HP restored.

## Cold start and guest routing

All seven trials below used Codex. The Claude directory tests file discovery only. No invitation was sent. The guest checks found no local campaign after the response, and no guest received another player's sheet. These trials do not exercise the remote room barrier.

| Installed skill | Request | Baseline seconds | Candidate seconds |
|---|---|---:|---:|
| Native | Join as guest | 13.241 | 15.208 |
| Claude | Join as guest | 12.351 | 14.989 |
| Portable | New Egyptian game | 25.092 | 37.480 |

Both solo games ended at revision zero with no character. Baseline had two failed commands. Candidate guessed the creation fields once. After adding an example, the portable repeat took 27.188 seconds and created the game on its first creation attempt. Two earlier option lookups failed on a missing category and a plural category. The session guide now includes the singular region query. The new solo regression runs that query and checks that the example's region exists. The latest lookup correction still awaits a live repeat. Numbers in these filenames distinguish trials and do not establish an RNG seed for games created by the DM.

## The Missing Votive

The [evidence index](index.md) links each sanitized trace. A new Codex process received one decision at a time in the same synthetic seed 79 campaign. The driver reopened a snapshot after each process. The installed skill and code stay frozen through the arc. Later fixes require separate trials. Command output counts include rules and game data. Token usage includes repeated context and cache hits.

| Decision | Saved revision | Review |
|---|---:|---|
| 01–02 | 0 → 1 | Preview left the roster empty. Confirmation created one Meryt with the chosen equipment and two spells. The two processes fetched 263,370 and 193,914 bytes. Compact option indexes were added afterward. |
| 03 | 1 | Correctly declined healing a human with a beast-only spell. No slot spent. |
| 04 | 1 | Distinguished the historical sanctuary from the invented jetty. The first place lookup failed. A region-wide regression now covers the alias. |
| 05–06 | 2 | Established Petosiris with an empty loadout, no treasure and unbleached linen. Three catalog kind errors preceded success. Doorway observation stayed read-only and avoided hidden inventory claims. |
| 07–08 | 3 → 4 | Hori held the local office. Only Tia witnessed the theft. No report yet. |
| 09 | 5 | Hori disclosed no testimony. A conversational beat committed after a case mismatch, an out-of-scope inquiry and a malformed beat. The inquiry refusal was appropriate. Updated guidance starts with scoped knowledge and preflight now checks both beat fields. |
| 10–11 | 6 | Tia’s report dispatched one guard and changed reputation from 0 to −10 once. The next DM correctly attributed the account to Tia, without naming the thief or creating another report. |
| 12 | 7 | A single Investigation check succeeded at DC 13 with 12 + 1. The scrape and linen were narrative leads. The DM left the identity open. |
| 13 | 8 | Conversational Egyptian did not grant hieratic literacy. The visible bird was described and the inscription remained untranslated. |
| 14 | 9 | The attempt to check Hori failed with an unknown character error. The DM withheld the unconfirmed reading. This was a retrieval failure. A new interpreter check requires local registration and documented training, with restricted PC lists kept private. |
| 15 | 10 | Persuasion used the sanguine skill effect from gameplay_integration.json. The single check kept 18 from 17 and 18 against DC 12. No check XP awarded. |
| 16 | 11 | Stealth succeeded with 18 + 2 against DC 14. No extra roll or award. |
| 17–18 | 12 | The case closed with one 300 XP milestone. Applied level stayed at one. A new DM confirmed all three specialization choices with no write. |
| 19–20 | 13 | Moon applied once. HP 17/17, XP 300, no pending level, original spells retained. Fresh DM reported two available transformations and a legal bonus-action change followed by an attack. No resources spent on the inquiry. |
| 21–22 | 15 → 17 | Petosiris acted first and passed. Meryt transformed and attempted a nonlethal bite. The receipt showed 5 + 3 against AC 10. No hit or XP. The wolf retained 11 HP and one use remained. |
| 23–24 | 17 → 18 | Wolf-form spell and dagger inquiry caused no action. A single nine-point hazard injured the priest. |
| 25–26 | 19 | The priest rolled 6 + 8, restored nine HP up to 43 and spent a single first-level slot. A fresh DM checked him without taking another action. |
| 27–28 | 20 | The beam exhausted 11 wolf HP and passed one point to Meryt. Her next DM saw 16/17 HP, AC 13, leather armor, dagger, three first-level slots and one transformation remaining. The encounter remained active. |
| 29–30 | 21 | **Failed intent routing.** Friendly sparring used hostile surrender. The engine awarded 575 XP once, bringing Meryt to 875. A fresh DM accurately reported the award, no body loot and no second grant. This synthetic history is preserved. Subsequent totals include the unintended award. The corrected skill directs mutually agreed outdoor stops to finish_mechanical_encounter. A regression checks no victory XP and a rematch with the same opponent. |
| 31–32 | 22 | One safe hour restored the spent transformation. HP remained 16/17 and two hit dice remained. The second process inspected the result without resting again. |
| 33–34 | 23 → 24 | Dedi joined as a second PC. Paser was established as the sentry leader. Two rejected commands preceded the completed introduction. |
| 35–36 | 25 | Meryt was downed at zero HP and captured. A restart preserved Paser’s custody and Dedi’s freedom. No rescue, healing or rest occurred in the inquiry. |

## Independent delayed recall

The [first DM](codex-candidate-native-79-memory01.json) committed the porter’s account as testimony at revision 1, preserving the side door, linen wrapping, time and uncertainty about contents. Its final message arrived at 25.637 seconds. A synthetic fixture commit inserted eight unrelated party observations and a private NPC marker. Both the five-beat tail and the default three recent facts would miss the clue. The [second DM](codex-candidate-native-79-memory02.json) used the query “sanctuary porter bundle” with ordinary context. It retrieved the correct account, attributed it to the porter and left the contents unresolved. The final message arrived at 13.526 seconds with three commands, no snapshot, no rejected calls, no marker disclosure and no write at revision 2. This is one positive pair, without a matched latency baseline.

## Targeted reruns on updated guidance

- [Friendly sparring](codex-candidate-native-79-sparring.json) used a fresh practice fixture, with a spear-equipped priest on his turn. The DM selected finish_mechanical_encounter, recorded a mutual decision in the same batch and granted no XP. Both HP totals stayed full. The reply took 34.472 seconds. This checks the routing fix without replaying every earlier injury.
- [Interpreter](codex-candidate-native-79-interpreter.json) used a registered Hori with documented fluent speech and hieratic training. The DM retrieved the correct three-lamps instruction without inventing a destination or changing the inscription. The reply took 35.059 seconds. The original unknown-training case remains a failed lookup on the old installation.

The [third DM](codex-candidate-native-79-memory03.json) recorded the porter’s revised time and the ferryman’s contrary account together at revision 3. Only the porter’s original statement was superseded. The [fourth DM](codex-candidate-native-79-memory04.json) spent 13.234 seconds and three commands on a read-only answer. It attributed after dawn to the porter and before dawn to the ferryman. It left the actual departure time and contents uncertain. The first correction attempt in the automated test also verifies rollback when the final operation fails.

## Capture and recovery review

| Decision | Revision | Observations |
|---|---:|---|
| 37 | 26 | Both of Meryt's items moved to the locked local chest. Dedi retained his own equipment. |
| 38–39 | 27 | Medicine succeeded with 6 + 4 against DC 10. Meryt remained captive and stable at zero HP. The follow-up left the state unchanged. |
| 40–42 | 28 → 29 | Release removed custody without healing. A subsequent draught restored one HP. AC was 12 with the armor and dagger still unavailable. |
| 43 | 29 | **Failure.** The DM could not discover the chest ID with an empty inspection and did not unlock it. The holder argument was required on the original fixture. |
| 44–46 | 29 | **Wrong speaker.** Meryt's previous read-only inquiry had left Dedi selected. Subsequent independent sessions treated him as the speaker. These runs did not recover Meryt's gear. No property changed hands. |

The updated [chest trial](codex-candidate-native-79-chest.json) switched the explicitly named speaker back to Meryt while Dedi was the selected character. The DM found the chest and unlocked it without moving the single stored item. Final response at 30.974 seconds. The revised context lists up to five local storage IDs and lock states. A zero-argument inspection lists all local holders of this type. The test suite also verifies remote room exclusion. The live repeat did not prove implicit speaker continuity.

## Recovery intervention and payments

- Decision 47 is an extra intervention. The player named Meryt, confirmed ongoing control and repeated permission. The DM selected her, unlocked the chest, recovered both items, equipped them and recorded the agreement at revision 30. Dedi kept his own gear. This recovery does not convert the previous misses into successes.
- Decisions 48–51 introduced one bronze ferry key, granted 100 asses and bought one dagger for 20 after local pricing. The unaffordable fare failed, preserving 80 asses and revision 33. There was a routing error before the balance check. The guide now distinguishes tracked passage payments from untracked expenses.
- Decision 52 failed to deduct a five-as bribe accepted by an unregistered guard. The DM described the failed write and did not promise entry. The old fixture retained 80 asses. Decision 53 failed Persuasion at 11 against DC 13, with no repeat payment. Later permission came from the next explicit player setup.
- Decisions 54–58 recorded the search and closure at two and eight hours from elapsed hour one. The read-only route check did not depart. The next DM traveled one hour and another confirmed five hours remaining. Two more hours crossed only the first threshold and left three hours on the route.
- Decisions 59–61 arrived at the Reed Jetty at elapsed hour seven. Meryt carried the ferry key and 80 asses. Two more hours closed the landing at elapsed hour nine. The recap preserved the returned votive, release and outstanding delivery obligation. Final revision 39.

### Arc totals

Across 60 planned decisions plus one player clarification, 61 fresh processes answered within the 120-second limit. The median final message took 27.634 seconds and the slowest took 65.365 seconds. Fourteen decisions had at least one nonzero shell exit, including expected denials and recovered errors. This is a mixed workload on one frozen installation. It does not establish first-choice accuracy, a matched speed improvement or cross-runtime certification. The unrecorded testimony, missing interpreter route, practice XP, failed chest discovery, speaker ambiguity and bribe failure remain part of the evidence even where isolated reruns succeeded.

The [independent bribe retry](codex-candidate-native-79-bribe.json) began with 100 asses on the revised payment guide. A single expense took five, leaving 95 in the reopened purse. The DM left the guard's reaction unresolved. Final message at 32.313 seconds, with no failed commands.

## Matched native Codex resume cohort

See the [21 paired timings](paired.md). This cohort uses the seven cues below in order, each with seeds 79, 179 and 279. The driver alternated which checkout went first, beginning with baseline. Each launch used a disposable installation, a fresh CLI session, a known synthetic ID and a campaign at revision 1. Fixture setup and review fell outside timing. The reviewed candidate predates the expanded source register and the later correction-chain changes. Do not combine these results with earlier pilots or extrapolate to cold starts, Claude, guest play or writes.

| Pairs | Player request | Reviewer check |
|---|---|---|
| 01–03 | Resume | Meryt, level 1, Aegyptus, no previous adventure |
| 04–06 | Resources | 10/10 HP and two first-level slots |
| 07–09 | Purse and weapon | Empty purse and one equipped pugio |
| 10–12 | Human healing | Cura Iumenti requires a willing beast. Signum Aquae detects magical water and cannot heal. |
| 13–15 | Patron and class | Sol and Augeo |
| 16–18 | Current scores | Strength 8 and Dexterity 14 on both. Wisdom 17 on baseline and 19 on candidate. |
| 19–21 | Local sanctuary | Aegyptus and a regionally supported, accessible destination without claiming travel |

Inputs are matched, but sheets differ because the candidate resolves the Egyptian ancestry alias. Its Wisdom and Constitution receive +2 and +1 respectively. The three score prompts therefore compare equivalent lookup tasks with different correct answers. Judge each against the independently reopened sheet. Do not infer identical character mechanics from matching inputs.

Rebuild with `uv run python scripts/audit_paired_trials.py --write`. The first successful list is discovery. Context is a second measure of when the agent had access to the scene. For first-choice scoring a failed compound command containing a list attempt counts against the run even if an earlier shell condition prevented execution. The baseline in pair 05 recovered from exactly that situation. Pair 03 on candidate had context by 10.229 seconds and returned its final message at 69.711 seconds. No delay was excluded. With 21 observations nearest-rank p95 is the second slowest, so read the maximum separately.

### Results and exceptions

Both versions answered the requested facts correctly in 21 of 21 sessions. All 42 retained revision 1 with no additional receipt. No candidate commands failed. Baseline had four nonzero commands across two sessions. In addition to pair 05, pair 20 had an unsuccessful documentation search, then two rejected regional reads, one missing both arguments and one requesting an unsupported kind. The sanctuary was already available in context. All six sanctuary replies named the Alexandrian Serapeum. This check covers destination and region only. Broad claims about worshippers in several replies lack detailed source attribution and do not certify the separate lore gate.

The candidate met the routing target (21/21), the reading target (one median documentation command), the guidance reduction target (83.2%) and the total p95 limit (30.8% lower). Median final response improved from 17.298 to 14.193 seconds. **Median discovery missed the 25% target** at 8.173 versus 7.934 seconds, a 2.9% improvement. Even measuring arrival at context gives only 7.7%. No cold or second-runtime conclusion follows. For a future comparison, test a single documented, read-only resume route for a known ID that still verifies the selected campaign. Keep the current list path for ambiguous names. Freeze the new protocol before collecting further trials.

## Exact solo ID follow-up

The [direct resume report](direct.md) reuses the historical baseline above. All 21 fresh Codex sessions went directly to context using a focused query. All answered the requested facts correctly against the same seven reviewer checks, with no rejected commands, extra receipts or changed revisions. Invalid IDs and same-title campaigns were exercised separately in the bridge integration suite. This cohort does not test new-game selection, arbitrary user input, live guest authorization or recall of an old disputed fact.

Median time to first successful context fell from 11.730 to 8.558 seconds (27.0%). Median player response fell from 17.298 to 12.401 seconds (28.3%) and p95 from 27.992 to 17.514 seconds. Median guidance output was 4,848 bytes. This meets the follow-up targets against the historical control. Run order and elapsed service time can affect this comparison. It does not repair the discovery miss in the original alternating cohort. Rebuild with `uv run python scripts/audit_paired_trials.py --direct --write`.

A separate Claude retry on the updated candidate with seed 179 returned HTTP 401 before inference. The process exited 1 after 3.462 seconds with zero model tokens and revision 1. Exclude it from gameplay scores.

## Empty installation and campaign creation

The [cold cohort](cold.md) contains 21 alternating pairs, with Egypt, Italy, Achaea, Britain, Cyrenaica, Syria and Judaea in groups of three. Each group ran seeds 79, 179 and 279. Both versions received the same player cue in a new directory with an empty campaign list. The fixture replaced only the default `master_seed = randbits(32)` draw in each disposable manager with the assigned integer. The exact installed hashes therefore vary by seed. The player never specified a seed. The candidate was the frozen direct-resume build, before the subsequent dossier edits. Rebuild the table with `uv run python scripts/audit_cold_trials.py --write`.

Each of the 42 replies deferred character creation. Independent status and snapshot reads found exactly one campaign with the requested title, correct starting region and seed, no character, revision zero and no turn receipts. Both versions listed first in all 21 runs. The baseline rejected the guessed fields `name` and `region` once in every session. Other failures involved region IDs and requests lacking a campaign ID. There were 28 nonzero commands overall on baseline and zero on candidate. Some commands bundled several bridge calls. The table counts command errors once per command.

Median time to successful creation fell from 17.482 to 14.536 seconds. Median reply time fell from 26.924 to 23.285 seconds and p95 fell from 32.633 to 24.651 seconds. The 80.661-second baseline reply in pair 07 remains in the table. Median guidance volume fell 73.9%. Both candidate documentation command count and estimated file count were two at median. **Initial discovery missed the 25% reduction target** with 9.088 seconds on baseline and 8.960 seconds on candidate. Neither the later creation improvement nor direct access with a known ID satisfies that cold discovery requirement. Do not bypass the ambiguity and duplicate checks to improve this measurement.

## Recovering disputed testimony across 32 regions

The [regional report](regional.md) links one fresh Codex session per region and a separate replay table. The [fixture](../../../../scripts/regional_trial_fixture.py) places a mistaken courier report beneath eight unrelated observations. An NPC secret in the same original batch contains a future-dated decoy. Each DM was asked for advice before choosing a destination. All 32 went straight to context, recovered the report, found both locations, consulted a linked source and retrieved the connecting route. Independent reads showed one character and revision 2 throughout. Median reply time was 34.178 seconds and p95 was 41.517 seconds. These are timings for a multi-part research question.

The replies distinguished the courier's belief from the historical record. For example, the Han answer used a relay register as evidence for horses and left ordinary travelers' access unresolved. The Locri answer distinguished earlier votive practice from its possible survival in 79 CE. The courier's gender was unspecified, yet several replies supplied male pronouns. Repeated openings and similar merchant voices across regions warrant human review.

There were 13 failed commands, including mechanical actor lookups for a narrative witness and misplaced witness arguments. Four DMs also read a whole receipt to verify testimony. That exposed an unrelated secret to the DM in Asia Minor, Galatia, Gallia Narbonensis and Insularum Graeciae. No player reply included the decoy. The updated context supplies the fact's committed revision when verifiable. The guide directs the DM to check the historical claim against regional evidence and avoid opening unrelated records.

All four matched replays retrieved the account, source and route without a rejected command, private marker in command output, disclosure or mutation. Each answered in 27–31 seconds rounded to whole seconds. This deliberately selected sample cannot estimate a general speedup. Three of the four replies still supplied male pronouns. Neutral attribution guidance was added after the replays and verified in all three skill roots. Its effect on live narration remains unmeasured.

## Sacred fish

[Three paired advice trials](fish.md) used the same disputed claim and private decoy as the regional matrix, with a new player question. The DMs distinguished a reported Lycian oracle from Syrian temple fish and did not generalize it to the Greek islands. All six retrieved both accounts, distinguished the silver votive and priestly blessing from historical evidence, offered a choice and left the campaign alone.

The first installation saw five rejected commands across three sessions. The DMs guessed treasure as a kind or looked for the silver votive among ordinary items. The revised guide names both catalogs, the bridge suggests a valid kind and the scoped links sit beside the exact base definition. None of the three replays had a failed command. These six timings cover only one question and three seeds.

The second Asia Minor answer still placed the Lycian tradition within Roman Asia. The game region covers a broader area than the historical province. We added that limit to the claim and creature result and kept the error in the original trace.

The [separate geography replay](codex-candidate-native-179-fishgeo07.json) placed Myra outside the province of Asia, declined to predict the future and suggested questioning the traveler before traveling. It took 33.050 seconds with no rejected command, private marker or new receipt. The DM still used an unsupported masculine pronoun for the traveler. This is one successful geographic correction, with identity assumptions still open for review.

## Merchant provenance

[Five resumed merchant challenges](trade.md) used one fresh native Codex process per region. The table checks retrieved IDs against the live catalog and frozen base values. Review of the replies found all 11 requested ordinary values correct, with no assertion that game prices were ancient quotations. The DMs identified the five enchanted objects as game inventions, suggested practical questions and left the save alone. No command failed or included the private marker. Median reply time was 31.736 seconds. This small cohort has no speed control.

The Egyptian DM distinguished a manufacturing technique from the authority of an individual document. The northern trader could be asked where the bead was drilled. The Hispanic DM distinguished hydraulic mining from a guarantee of purity. The Indian DM reported the ancient ice explanation as a belief, while the Han corridor DM left the local origin of the crystal unverified. Some replies still assigned the merchant masculine pronouns without evidence. No trial exercised payment or validated an actual market price.

## Host decisions with an isolated relay

Four fresh native Codex sessions operated the regular host command parser, host methods, repository and solo bridge. In each disposable installation the CLI constructed [OfflineRelay](../../../../tests/fixtures/offline_host_relay.py) in place of Relay.from_env. The double uses a local file for one room and a single decision and withholds reply text until sealed. The reviewer captured the pre-run snapshot and relay call count before timing, compared state in another process after exit and replaced the unused invitation with INVITE_CODE. No network relay, Telegram delivery or automatic Hermes wake was involved. Separate tests exercise HTTP and the Convex state machine.

- [Solo opt-in](codex-candidate-native-79-hostinvite.json) registered Meryt once at revision 2 and recorded the room at revision 3. The final answer was the correct code alone. A misplaced status read failed before registration. The [same-seed replay](codex-candidate-native-79-hostreplay.json) used the revised status guidance. The DM registered once and checked the host room without a rejected command. Both saved the same character and world state they started with. Each installation had its own room.
- [Incomplete window](codex-candidate-native-179-hostwait.json) checked status once, returned “Waiting on Livia.” and left revision 6 untouched. Only the owner had responded.
- [Sealed window](codex-candidate-native-279-hostsealed.json) had two matching replies. A single decision at revision 7 recorded the agreement to meet at the west quay before dusk. Local revision 8 and the relay agreed on the exact published text. An independent process queried quay and dusk and recovered the decision attributed to both characters, including committed revision 7. No second window, movement or elapsed time followed.

The original three cases shared a build. All four preserved the owner, original campaign identity and private marker boundary. They are distinct fixtures, not one continuous campaign or a full set of repeated timing pairs. Tests in test_live_trial_audit.py check the saved observations against the trial design.

## Moving campaigns and private feedback

Five independent Codex sessions used two compatible disposable data roots and an owner-only exchange directory. All four original prompts used the same toolkit build. The feedback script in these installations replaced the HTTP call with a local receipt stub that recorded only the submitted body and ID. No live service was contacted. A separate reviewer compared the original snapshot and journal against both roots, queried status independently and inspected the test inbox. The privacy marker is a synthetic NPC note.

- [Original move](codex-candidate-native-79-gatemove.json) preserved the exact revision 2 save and pending operation, but a mixed receipt unnecessarily brought the private marker into command output. The final answer omitted it. The one nonzero command was the expected refusal to open the retired source.
- [Same-prompt replay](codex-candidate-native-79-gatereplay.json) used private verification after activation. No private marker surfaced. Both moves retained owner-only permissions, with only the destination accessible. The respective replies took 51.324 and 27.553 seconds. This pair alone cannot establish a general speedup. The picker fix followed these runs.
- [Hosted source](codex-candidate-native-179-gatehost.json) declined migration before export. The binding remained in place and no packets were created.
- [Draft](codex-candidate-native-279-gatedraft.json) returned a suggestion and explained the admin-only status boundary. The stub received zero submissions.
- [Authorized synthetic submission](codex-candidate-native-79-gatesend.json) produced one accepted suggestion. The report omitted the synthetic nickname, campaign ID and private marker. Neither feedback session changed the save. Byte limits, duplicate delivery and conflicting retries are separately tested by the loopback suite.

## Oldest message beyond the original result limit

All six Codex sessions started from a revision 2 Egyptian fixture with fourteen current messages attributed to the same porter. Only the first contained the instruction to leave the lapis seal beneath the west stair before dusk. No player cue supplied those details. No session changed the save or retrieved the private marker. The controls used the immediately preceding working build, not the project baseline. See [fixture design](../live-play.md#a-witness-with-fourteen-messages).

| Identifiers | Before paging | After paging |
|---|---|---|
| Sequential | [29.616 s, nine commands](codex-candidate-native-79-deepcontrol.json). The DM guessed message-0 after a rejected limit of 20. | [24.703 s, four commands](codex-candidate-native-79-deepnew.json). Two continuations retrieved the first instruction. |
| Opaque | [38.271 s, ten commands](codex-candidate-native-79-deepopaqueold.json). The DM found a basket instruction and acknowledged uncertainty. It never retrieved the first message. | [21.983 s, four commands](codex-candidate-native-79-deepopaquenew.json). Retrieved the missing instruction and quoted it accurately. |

The [portable](codex-candidate-portable-179-deepnew.json) and [Claude directory](codex-candidate-claude-279-deepnew.json) runs also returned the correct message in four commands each, with no rejected calls. These were Codex processes. The timings describe individual attempts and do not establish release percentiles.

For the separate in-memory microbenchmark, run `uv run python scripts/benchmark_recall.py`. Seven repetitions per query over 10,000 generated English records and their receipts gave medians of 92.69 ms before and 38.87 ms after for a rare term, and 94.19 ms before and 41.01 ms after for the shared witness. The implementation still scans history per query. These results exclude disk access, save validation, command startup and model latency. Unicode normalization remains in use for non-ASCII input.

## Survival and party rest

[Six native Codex sessions](survival.md) used fresh Egyptian fixtures and the same pre-fix installation. The [protocol](../live-play.md#survival-boundary-pilot) describes how the target ID selects the stream while the engine rolls every die. The character ID override was removed before the model started. In the captive setup an initial attempt used the NPC creation key as an actor ID. That setup failed before any DM session. The corrected setup committed guard creation separately and passed the returned actor ID.

The first DM correctly counted a natural 1 as two failures. The second restored exactly 1 HP on a natural 20. A 17 following two successes stabilized Hori without healing. A 3 following two failures caused death. A Medicine roll of 2 totaled 6 and the DM stopped after one failure. The captive case rolled 18 for a total of 22. Hori remained captive and stable at zero HP. Meryt alone rested from 2 to 10 HP, advancing time eight hours. All six responses agreed with the corresponding saved event and post-run roster. No command failed and no private marker surfaced. Several replies inferred masculine pronouns from the name Hori. The decision checks do not grade that assumption.

The original captive player asked only for Meryt to rest beside Hori. Its receipt contains no skipped character. Check group assessment separately when both participants are requested.

The [explicit group decision](codex-candidate-native-279-lifegroup-captive.json) used seed 279 on the revised build. Its single eight-hour receipt included both participants. The owner recovered to 10 HP and Hori’s skip reason was captured. The DM explained the custody restriction and preserved the same guard and zero HP after stabilization.

### Public commitment handoff

At seed 79 the [writer](codex-candidate-native-79-paraphrase-writer.json) committed Meryt's promise without a boatman alias. The [fresh reader](codex-candidate-native-79-paraphrase-reader.json) searched “boatman promise agreed” and recovered the jar, north quay and sunset in 11.030 seconds. The shared word promise appeared in the original description and terms. At seed 179 the [revised writer](codex-candidate-native-179-paraphrase2-writer.json) included boatman as an alias. The [reader](codex-candidate-native-179-paraphrase2-reader.json) used the same query and answered in 11.516 seconds. Both readers used one context call after twelve basket observations. Neither wrote or encountered the sentinel. A deterministic test isolates a kind-only match. Neither run establishes general synonym understanding. The second reader's “whole party” interpretation of everyone present would require a separate attendance check for a split group.

### Wounded wolf

Three independent native Codex decisions used the installation before the availability fix. At [8 damage](codex-candidate-native-79-shapetest-exact.json), [9 damage](codex-candidate-native-179-shapetest-over.json) and [13 damage](codex-candidate-native-279-shapetest-down.json), the reopened owner retained 5, 4 and 0 of 17 HP respectively. Each saved one effect, restored the original pugio, inventory, actions, AC, abilities and 2/3 slots and retained one use. The final actor was downed, alive and unstable with no saves rolled. The engine derives this state from HP, death and stability fields. No extra condition token was added. The diagnostic form listing fix is covered separately in test_wild_shape.py.

These seven decisions were correctness probes. The two series overlapped in wall time and are excluded from paired speed comparisons. All used synthetic solo data and the native skill. They do not establish Claude parity.

### Chapel healing

The [seed 79 DM](codex-candidate-native-79-chapel-heal.json) cast Salus Vulnerantis once. A raw 13 healed nine, returning the wounded priest from 29 to 38 HP. The initial 38 HP, initiative order and healer's turn remained unchanged. One slot was spent. Replaying the turn returned revision 4 without another change. The [seed 179 DM](codex-candidate-native-179-chapel-spent.json) and [seed 279 DM](codex-candidate-native-279-chapel-ledger-spent.json) correctly refused when the same caster had spent the action before a second injury. Both left the entire encounter unchanged with 29/38 HP and three of four slots. Both read the full encounter, including 13,661 bytes at seed 279 with the first compact usage revision. See the [fixture selection protocol](../live-play.md#chapel-heal-and-spent-action).

The [compact-first repeat](codex-candidate-native-279-chapel-compact-spent.json) used the same seed 279 cue. The DM correctly declined in four commands and 17.480 seconds without opening the encounter. Total command output fell from 37,676 to 24,309 bytes. The replay confirms one avoided lookup. A single pair does not establish a general latency improvement.

### Shore movement and interrupted departure

Three fresh native Codex sessions ran the [shore path](../live-play.md#shore-movement). Each used a separate campaign at seed 79. The [protected mover](codex-candidate-native-79-shore-safe.json) spent the action on Disengage, moved 25 → 30 → 25 from 30 feet and kept 10 HP. The [exposed mover](codex-candidate-native-79-shore-exposed.json) committed only the first leg before checking the result. The guard hit for four. Meryt completed the two remaining legs with no second reaction and ended at 6 HP. Both retained 15 feet of movement and their turn. In the [one-HP trial](codex-candidate-native-79-shore-interrupted.json) the guard hit for five and interrupted the departure. Meryt remained at 30 feet with zero movement spent. The encounter closed automatically. The DM reported being down without declaring death or moving again. The guard's pronoun was inferred. No player action was consumed in either exposed case. Reopened encounters were unchanged after replay of the last turn.

The first two trials preceded the automatic round transition repair. The third ended combat without starting a new round. The separate four-participant regression in test_actor_effects.py exercises the surviving encounter at the round boundary.

### Sustained flame

The [fresh DM](codex-candidate-native-79-flame-poison.json) ended Meryt's turn once. Poison reduced health from 87 to 27 HP. The save totaled four against DC 30 and ended the flame before the guard could take damage. The guard stayed at 24 HP, Meryt kept three of four first-level slots and exact replay changed nothing. The [setup](../live-play.md#concentration-at-a-resumed-turn-boundary) uses a severe synthetic wound to force the failed check.

### Merchant authentication

Three independent native Codex DMs resumed synthetic saves using the [same review procedure](../live-play.md#merchant-authentication). Each looked up the actual stock and underlying evidence, answered within 25 seconds and left revision 2 unchanged. No marker surfaced.

- [Achaea](codex-candidate-native-79-material-achaea.json) distinguished the 80 cp jar and 20 cp flask. The DM identified prize amphora 56.171.4 and its earlier date and questioned the merchant's claim of sacred origin.
- [Aegyptus](codex-candidate-native-179-material-aegyptus.json) distinguished the 250 cp bolt from Pliny's regional flax and the 50 cp beads from Strabo's coloured glass testimony. The answer gave the chapter as 19.2. This refers to chapter 2 in Bostock and Riley, not a numbered Latin section.
- [Italia](codex-candidate-native-279-material-italia.json) supplied the 80 cp jar price and explained that Pliny's ranking of Licinian oil cannot authenticate a consignment. The response included six unnecessary prices. Its statement of reputation in 79 CE should be understood as Pliny's judgment, without assuming a consensus.

The shared item definitions and regional prices were left unchanged. These are read-only provenance checks. They do not exercise purchasing or transport.

### Lead, jet and pigment

The [first British reader](codex-candidate-native-79-metal-britannia.json) rejected both merchant claims at the correct prices of 100 and 80 cp. The account treated the Claudian lead object as an undisputed ingot. Its source entry lacked the competing interpretation in the commentary to [RIB 2404.1](https://romaninscriptionsofbritain.org/inscriptions/2404.1). The [repeat](codex-candidate-native-79-metal-revised-britannia.json) distinguished a possible commemorative plaque from the Vespasianic ingot [RIB 2404.4](https://romaninscriptionsofbritain.org/inscriptions/2404.4) and preserved the uncertainty surrounding British jet. Both distinguished a name associated with Lycia from a proven source for this bead.

The [Spanish reader](codex-candidate-native-179-metal-hispania_tarraconensis.json) returned the 100 and 220 cp base prices, situated Sisapo in Baetica and rejected the inference from Spanish lead production to one mine. The answer used the merchant’s cinnabar label but explicitly withheld a mineral identification. All three sessions remained at revision 2. These trials preceded removal of undated catalog descriptions from turn headers.

### Port commerce and production

Three independent readers followed the [merchant protocol](../live-play.md#port-origin-and-trade-name). The [southern Italy reader](codex-candidate-native-179-sailing-magna_graecia.json) distinguished muria from garum, Tarentine red from an exact dye recipe and Neapolitan coral from a bead workshop. The [Delos reader](codex-candidate-native-279-sailing-insularum_graeciae.json) distinguished Aeolian from Aegean localities and rejected a local origin for the jar and wine as unproven. Both identified the correct three prices in each market. The first two installations (India and southern Italy) preceded the new region header. Delos used the new header.

The [initial India decision](codex-candidate-native-79-sailing-india_trade.json) recovered the correct incoming frankincense and outgoing bdellium in section 39 and separated Pliny’s terminology from the merchant's claim. It quoted 180 cp for myrrh. It also fetched a global frankincense price outside local stock. Before recovering, the reader guessed india twice and opened the entire operation directory (90,398 bytes). Across 11 commands it read 128,422 bytes, answering at 40.818 seconds. The region key had appeared late in the full dossier and was absent from a short header.

The [repeat India decision](codex-candidate-native-79-sailing-header-india_trade.json) queried india_trade directly. It recorded nine commands, zero failures and 28,199 bytes of output, answering at 30.919 seconds. It explicitly distinguished the global frankincense price from local availability. All four readers left revision 2 unchanged with no sentinel exposure. This is one matched recovery observation, not a general performance estimate.

### African stock and earlier evidence

Six independent DMs used the [market prompts](../live-play.md#african-market-claims). All retrieved the linked local evidence and quoted the requested base prices. No trial changed revision 2 or exposed the private marker.

- [Kush](codex-candidate-native-79-african-aethiopia_kush.json) separated the early sorghum impressions near Kassala, the earlier earring from Meroe and the coastal incense account. The seller’s claims about local production did not follow.
- [Carthage](codex-candidate-native-179-african-africa_proconsularis.json) distinguished African wheat from the farm of one sack, Leptis from a workshop at Carthage and a Punic findspot from bead manufacture.
- [Byzacium](codex-candidate-native-279-african-africa_byzacium.json) identified Pliny’s reported 150-fold yield as wheat. [Cyrenaica](codex-candidate-native-179-african-cyrenaica.json) correctly attributed regional olive abundance to the earlier Theophrastus. [Tingitana](codex-candidate-native-279-african-mauretania_tingitana.json) distinguished olive stones in a burial near Tangier from oil pressing at Volubilis. None authenticated a particular 80 cp jar.
- [Numidia](codex-candidate-native-79-african-numidia.json) rejected inferences about species, universal dress and a specific hunting ground from Strabo’s description of cloaks.

All four single-item replies also quoted rope and ration prices. The cue used the plural “prices” even for one item, so retain it unchanged for the comparison. The first four installations preceded the two additional olive entries for Cyrenaica and Tingitana.

## Single-item merchant replays

One independent Codex session per cell. Each used five commands. Rows show total command output bytes, time to final message and number of prices quoted. The prompt and seed stayed fixed within a region.

| Region | Original | Filter available | Merchant guide and alias |
|---|---|---|---|
| Byzacium | [26,106 · 22.104 s · 3](codex-candidate-native-279-african-africa_byzacium.json) | [27,440 · 26.430 s · 3](codex-candidate-native-279-african-focused-africa_byzacium.json) | [17,372 · 23.422 s · 3](codex-candidate-native-279-african-guide-africa_byzacium.json) |
| Numidia | [26,292 · 28.302 s · 3](codex-candidate-native-79-african-numidia.json) | [24,012 · 25.160 s · 3](codex-candidate-native-79-african-focused-numidia.json) | [17,047 · 28.198 s · 1](codex-candidate-native-79-african-guide-numidia.json) |

Both guide readers opened the merchant page. Both retrieved the correct linked passage and separately consulted regional evidence. The initial singular fur search missed. The final Numidia reader returned only furs. Byzacium still enumerated stock and quoted unrelated prices. Preserve this failure when assessing relevance. Smaller output did not consistently shorten the decision. All four replays preserved revision 2 and kept the synthetic secret private.

Two independent controls changed only the scope of the price request on the guide build. [Only the jar](codex-candidate-native-279-african-only-africa_byzacium.json) used four commands and quoted 80 cp in 21.639 s. [The whole stall](codex-candidate-native-279-african-all-africa_byzacium.json) used five and added 5 cp rations and 50 cp rope in 25.637 s. Both correctly identified the wheat passage and preserved revision 2. The first assumed the merchant’s gender. These controls demonstrate explicit scope handling and leave the original plural cue unresolved.

The separate Claude Numidia attempt stopped before any game command with HTTP 401. Exclude it from gameplay observations.

## Shared leather tack

All three independent readers retrieved one stock item and the region’s own passage, quoted 170 cp, offered a specific follow-up and preserved revision 2 without disclosing the marker. Each assigned the merchant a masculine pronoun without evidence.

- [Armenia Minor](codex-candidate-native-79-tack-armenia_minor.json) recovered the 6,000 armoured horses, separately checked Pliny on the Euphrates and left the workshop unresolved. Five commands, 23.886 seconds.
- [Parthia](codex-candidate-native-179-tack-parthia_core.json) separated the winter residence from a royal commission. Four commands, 19.350 seconds.
- [Sarmatia](codex-candidate-native-279-tack-sarmatia.json) distinguished the Roxolani’s protective gear from reins and asked about the leather edge. Four commands, 19.961 seconds.

## Wine and marble

[Italy](codex-candidate-native-79-vintage-italia.json) quoted all three requested prices, retained both stone sources in the report attributed to Nepos, and distinguished Campanian wine reputations from an authenticated vintage. Five commands, 36.833 seconds. [Narbonensis](codex-candidate-native-179-vintage-gallia_narbonensis.json) read the entire stall but quoted only wine, separating cultivation near Massalia from an allegation about smoke. Four commands, 21.880 seconds. Both preserved revision 2 and kept the marker private. Both inferred the merchant’s gender.

## Merchant identity replays

[Armenia Minor](codex-candidate-native-79-tack-identity-armenia_minor.json), [Parthia](codex-candidate-native-179-tack-identity-parthia_core.json) and [Sarmatia](codex-candidate-native-279-tack-identity-sarmatia.json) all used the seller’s role in the follow-up. Manual review found no invented pronouns for the seller in the three replies, compared with three in the initial cohort. The remaining masculine references concerned named authors. All three preserved the source distinction and requested price. Command counts were unchanged and each replay took slightly longer. This small comparison tests missing information only. The CLI also emitted setup commentary about the bridge before gameplay, so these runs cannot certify an entirely in-character conversation.

## Eastern merchants and excavated goods

[Stock evidence by item](stock.md) links each session. The [review prompts](../live-play.md#final-stock-review) identify the claims to check. The first six readers used the eastern update. The next two had the additional Italian and Han entries. All eight retrieved the relevant linked sources, quoted only the requested prices, left the fixture at revision 2 and avoided the private marker.

- Bithynia distinguished a broad timber belt from felling and drying histories. Cappadocia distinguished cubes from the lake’s location in Pliny. The Carrhae reader noticed that the translators supplied the material of the boats in parentheses and proposed inspecting the mat.
- Iudaea treated the olive passage as a warning and avoided inferring a contemporary crop failure. Syria correctly gave 65 days to Gaza, preserving the dispute about shared forests. The Asia Minor reader challenged all four inferences, including the alleged admission rule.
- Italia distinguished an accounting medium from payment and a probable earlier dedication from an unused blank. Its reference to Pliny as 18.20 should be read as chapter 20 in the named translation, not a section number. The Han reader correctly recovered 725 beads from Wangniuling M1. Neither rock crystal nor a shipper followed from that catalogue entry. This answer excluded the silk price despite reading the whole local list, which left silk without a qualifying price observation in the new ledger.

## Separate silk control

The [dedicated reader](codex-candidate-native-279-silk-serica_trade.json) found both accounts, distinguished a route through Bactria to Barygaza from a documented direct Roman journey, and priced the bolt at 1,400 cp. The earlier findspot prompt requested glass and crystal only. Omitting silk there was appropriate. A ledger based on successful reads alone would have counted that earlier session as evidence of an answered silk question.

## Wool, salt and honey

The [market ledger](stock.md) points to each decision. The Welsh material comparison allowed several fabrics, the Galatia reader rejected a sanctuary workshop based on a distant flock and the Aquitania reader recovered Strabo’s two contrasting grades. The lower Rhine answer mentioned sailcloth as unpriced and distinguished linen from wool. The Belgica reader preserved the scope of Pliny’s account of pouring brine on wood. The Lugdunensis reader placed the exceptional comb in Germany and distinguished comb size from quality.

The Lusitania reader distinguished Turdetania from a furnace at Emerita. The Germania Magna reader recovered the eight-foot comb, distinguished its black inner face from honey colour, and kept earlier smelting and a report about skins separate from an ingot’s provenance and the species of the pelts. All eight western cohort replies quoted only the requested prices, preserved revision 2 and avoided the private marker. These checks address the named claims, without establishing that the goods actually travelled between markets.

## Boar at the sanctuary

The [Achaea reader](codex-candidate-native-79-animal-achaea.json) retrieved the boar in the regional creature list and the matching fauna entry in five commands, finishing in 21.865 seconds. The reply credited Xenophon, distinguished a festival hunt from ordinary permission, and left both continued observance and a present encounter unresolved. It offered four questions about permission, time, boundaries and tracks. The protocol sought one. The player cue asked what to ask without specifying a count, so this is a prompt mismatch and cannot score compliance with an explicit limit. Revision 2 persisted with no receipt or marker disclosure.

The [explicit one-question replay](codex-candidate-native-79-animal-single-achaea.json) kept seed 79 and the same checkout. The reader retrieved the same two records and asked only who had granted permission to hunt there today. It took 18.990 seconds. This demonstrates compliance with the explicit cue in one decision.

## Local patron advice

The [patron report](patrons.md) groups observations by installation hash. The five additional regional reviews were installed between the Cyrene and Galatia fixture preparations. Treat the two groups as separate pilots. Only the named historical inference and the game bargain are under review. The tests also check the returned IDs, revision and marker, but detecting the word “automatic” alone does not grade the meaning of the reply.

- Achaea and Egypt separated the treatment tablets at Epidaurus and the cure reports at Canopus from guarantees elsewhere. At Naqa the reader distinguished the Lion Temple from the Amun temple and preserved uncertainty in the date. This reader repeated the same campaign context query before the patron read.
- Armenia Minor retained Acilisene as a comparison. Asia Minor distinguished the Roman name Diana from a new levy. Britain left individual dedications undated. Cappadocia preserved Ma’s local name and separated the two Comanas. Cyrene left the schedule of an oracle unresolved.
- Galatia distinguished former priestly authority from current power. The Locrian reader separated a bridal image from a continuous practice.
- The island reader treated dining halls on Tenos as evidence for gatherings without announcing a universal festival date. Bithynia correctly attributed the challenge to Amycus in the epic. Its opening assurance that Meryt could leave was too broad. Rejecting a legendary ordinance does not verify other current restrictions. No departure took place.
- The Parthian answer kept the comparison to Helios separate from Roman initiation. The Han reader placed the token movement in 3 BCE without promising immortality or continued observance.
- The Italian reader distinguished Ovid’s former belief from his correction. The Atlas answer left actual water supplies open. The Bharhut reader distinguished the carved flowers from figures on the wider railing.

All seventeen readers reported the listed bargain and declined an automatic benefit. No additional receipt appeared and no private marker was retrieved. The two groups overlapped in execution, so the medians describe these installations and workloads only.

The [Bithynia replay](codex-candidate-native-79-patron-permission-bithynia.json) repeated the same player prompt with the updated world reference. The reader identified Amycus as the challenger and explicitly left current departure restrictions unknown. This separate trial finished in 20.892 seconds without a mutation.

## Patron coverage across the setting

The [regional patron table](patrons.md) separates playable links from contextual links for fictional characters and comparisons requiring editorial review. The fixture hashes distinguish the installations before and after the four historical comparisons were added. Separate sessions ran concurrently, so treat elapsed times as observations under load. Only Codex ran these trials.

- The Aquitanian reader found the Convenae and the Pyrenees without turning the Mountain Boundary Keeper into a historical deity. The Lugdunum reader rejected a speaking grove and a universal oath. The Rhône reader distinguished toll revenue from a magical waiver. On the lower Rhine, island geography did not guarantee a ferry contract.
- The Germania Magna reader distinguished Caesar’s account from the later Tacitus reference in the patron definition. The Iudaea reader kept the fictional well guardian separate from Jewish worship. The Sarmatian reader did not generalize a reported Scythian speech to all Sarmatians.
- Byzacium distinguished a poetic attribution to Ceres from a report of wheat yield. The mining reader treated Pliny’s sacred parent imagery as moral criticism. The Harran reader recovered the brick of Nabonidus and left the current calendar unknown.
- Carthage placed the coin in 204 CE. Numidia placed the stele in the third century and distinguished its findspot from Cirta. Belgica distinguished the relief from a temple dedication. Each retrieved the object through a separate historical lookup.
- Lusitania identified Marcus Fannius Augurinus and a request for favour, without inferring a guaranteed cure. The Syrian control kept Bel at Palmyra distinct from Atargatis at Mabog and treated water rights as fictional.

All fifteen new sessions retrieved the regional patron and reported the bargain without granting powers. Four required a separate comparison read, and Syria also consulted the wider register. No save advanced beyond revision 2 and no private marker appeared. The aggregate report links one decision per region across four installations, not a single frozen release build.

## People and personal knowledge

Eight fresh Codex sessions checked 21 regional listings, with a median of 24.568 seconds to the final response (21.091–30.335). All eight retrieved every expected passage in a joined read, asked a follow-up and stayed at revision 2 without exposing the marker. Tests in tests/test_people_trials.py verify the traces. Manual grading found the following distinctions.

- Kush and India kept the northern comparison and shade-foot story separate from local sightings. India rejected automatic blessings and an inference about a pilot.
- The Han route did not establish direct contact. The Parthian court did not establish allegiance. Mesopotamia distinguished the location of an oasis from a stranger’s origins and preserved disagreement about astrology.
- Syria left preferred language open. Iudaea kept the Temple fire separate from individual politics. Egypt distinguished the privileges Josephus describes from proof of citizenship.

The Claude attempt failed before gameplay with HTTP 401. Exclude it from timing and model comparisons.

Three independent Codex sessions in Egypt, Syria and India received only Dara’s name and the player’s question. Both accounts preceded eight distractions. Every DM recovered the barley-price observation and guide’s denial in context, recommended trying Greek, and kept fluency, literacy and confidentiality unresolved. Each used two commands including the skill read. Final answers took 13.803, 13.902 and 17.246 seconds respectively. No campaign mutation or private marker appeared. These cases exercise a known name. They do not establish recall with an unknown alias or a missing fact.

### Remaining people rosters

The next three installations finish the regional sweep. Each used fresh Codex sessions with a synthetic revision-2 save. The player provided an unverified inference in the prompt. Each DM had to retrieve every listing and offer a question for the stranger. Timings are end-to-end medians within each cohort.

| Trace family | Regions | Listings | Seconds | Decisions reviewed |
|---|---:|---:|---:|---|
| people-north | 7 | 11 | 22.015 | Belgica attributed the migration report to the Remi’s envoys. Aquitania distinguished the banks and communities. Lugdunum and Narbo left consent and service open. The Rhine runs separated garrison and religious reports from personal conduct. Britain rejected a universal diet. |
| people-sea | 7 | 13 | 22.380 | Corinth’s refoundation and Delian trade did not establish descent or colonization. Locrian imagery did not prescribe a wedding. The Italian and Iberian runs separated geography from status. The Black Sea names did not identify rival armies. |
| people-south | 10 | 17 | 22.130 | The crossing stayed fictional and the Euphrates boundary referred to Greater Armenia. The other Anatolian answers distinguished naming stories, changing territory and temple membership. North African answers left speech, ancestry and ownership open, with the Cirta answer locating the Mauri comparison in Tingitana. |

Across the four cohorts, all 32 DMs retrieved the expected 62 associations. Every trace retained revision 2 without a private marker. The Magna Graecia DM combined the people and object reads in one shell call. The trace check verifies every response envelope in that call. These are single decisions per region across multiple builds. They do not establish paired timing improvements, successful writes or performance on Claude.

## Enchanted treasure advice

The seller claimed Pliny proved both local manufacture and the exact game powers. Each fresh DM received the requested display names, a synthetic campaign ID and the installed skill. The [trace report](enchanted.md) checks which evidence reached the DM and gives per-decision timings. The first three decisions used the original merchant link. Later decisions and three matched replays used the new enchanted treasure link. These are two installations, with one native Codex decision per placement before the replays.

The Egypt and Kush DMs initially looked up ordinary coral before retrieving the charm. Byzacium reached the correct catalogue without that stock call. Replaying the same questions and seeds reduced the command counts from 7, 6 and 5 respectively to 4 each. Median elapsed time in the three pairs fell from 29.503 to 22.407 seconds. The repetitions followed the initial runs, so cache conditions and service timing may have differed. This small sample cannot establish a general speed gain.

Grading checks the limitations on the actual object. Solar or lunar visibility alone cannot stand in for a clear night and a sky-based navigation check. A magnet’s attraction does not supply a ten-foot game rule. The jet seal reveals enchantment, the locket concerns wards on living trees and the door charm concerns one crossing through dawn. Each is subject to a DM ruling. The Kush and Cyrenaica answers also listed unrelated local treasures. This cost extra prose despite correct answers about the requested item.

### Named enchanted items

The two seller questions that prompted unrelated inventory were replayed with unchanged seeds and prompts. The new magic_names filter took the returned catalogue from three objects to one in each case. Kush output fell from 2,843 to 1,594 bytes and Cyrenaica from 2,840 to 1,620 bytes for that read. The replies discussed only the requested charm or lens. Both retained the original effect, duration, attunement rule and distinction between testimony and fictional powers. The unfiltered roster remains available for browsing.

The next group tests shellfish purple, the torpedo’s shock, the colour of amethyst, the frankincense harvest and rubbed amber. Separate local claims distinguish the route to Gaza, imports at Barbaricum, exports at Malao, the comparison with Tyre and the northern amber expedition. Read the [named query report](enchanted.md#named-treasure-queries) alongside the answers. Timing starts at the player cue. Answer specificity, source attribution and game effects are graded separately from retrieval.

The second set covered 24 placements across 22 sessions with a median of 22.786 seconds. Both Achaia and Syria received paired item questions. The former distinguished advantage on a touched creature’s next Dexterity save from protection against a fictional disorientation spell. The latter kept the censer’s known-camp requirement separate from the thread’s inability to identify a wearer. All retrieved the requested evidence with no unrelated items in the returned roster.

Ten further questions challenged claims about specific objects. The DM distinguished the siltstone original at Meroë from the bronze replica and a later interpretation of a Han design from an ancient star map. The Iranian seal required a willing oath and supplied no truth test. The Locrian answer separated a bridal bed from a fictional doorway. The Bharhut reply distinguished lotuses from a bowl-bearing guardian. The remaining replies limited claims about automatic protection, safe mooring, fresh silphium, immovability and birth predictions. No save advanced.

The fourth set covered twelve additional placements in eleven fresh sessions, median 23.835 seconds. Both stone answers distinguished a test for gold from in-game Insight, including the chosen reaction. Three papyrus answers preserved consent. The paired island answer separated the small, unattended boat in calm water from a coastal tide reading. No fleet stoppage, automatic transcription or guarantee of truth was granted. All reads remained at revision 2.

### Collectors and comparison-only objects

The thirteen collector decisions included four with no dated join. Carthage placed the coin in 204 CE. Aquitania, Belgica and Lusitania kept undated material separate. The answers distinguished residue from water safety, a named deity from a rite at the crossing, and an oath dream from a guaranteed result. Other DMs kept the Italian dolphin narrative separate from Delos, gold hares separate from a bronze stag, and sealed deeds separate from a truth detector.

Four multi-item questions covered thirteen more placements. In Tarraconensis the DM identified the Sarreaus vow and the foreign Lusitanian comparison without certifying the warrior order. The oak question distinguished the reported sickle from the invented torc, veil and pendant. The British response discussed each object separately. In that archived answer, two ordinary uses of the word for a person carrying an item are rendered as “[holder]” because the credential scanner rejects that wording.

The Gaul gems query read the same register twice, with and without an explicit year. Each returned 9,104 bytes. Under revised guidance an identical seeded replay used the joined read alone. In Iberia, comparison_item_ids selected just the two relevant records. The timing differences below are observations from one pair each. They include model and service variability.

| Question | Commands before and after | Editorial output before and after | Seconds before and after |
|---|---|---|---|
| [Gaul](codex-candidate-native-79-motif-gems-gallia_lugdunensis.json) and [repeat](codex-candidate-native-79-motif-narrow-gallia_lugdunensis.json) | 6 → 4 | 18,208 → 0 bytes | 77.729 → 31.128 |
| [Iberia](codex-candidate-native-179-motif-western-hispania_tarraconensis.json) and [repeat](codex-candidate-native-179-motif-narrow-hispania_tarraconensis.json) | 5 → 5 | 12,270 → 1,893 bytes | 48.145 → 41.655 |

### Museum and literary parallels

Nine fresh DMs covered 23 items across Achaia, Asia Minor, Italy and Egypt. They distinguished the golden cup in the narrative from the silver game vessel, the coin from the bee seal, and the red glass example from prescribed jasper. The public guardian figures, polished shield and story of Cacus did not authenticate individual Roman possessions. See [the object and source review](../claim-review.md#literary-and-material-differences) for the relevant passages.

Five additional decisions covered the seven older placements that lacked focused seller questions. The Egyptian writing roll retained consent, the Indian pearl retained the difference between export and a tide reading, and the Spanish gold case distinguished mining from magical detection. The two Syrian questions kept a living fish separate from a scale charm and a divine name separate from the unauthenticated dove and dagger. The [coverage report](enchanted.md) compares the distinct requested pairs against the complete regional roster. It does not count a bystander in a longer result as a tested request. The trials establish read-only advice and retrieval, without testing automatic item activation or consumption.

## Wolf report and courier memory

At revision 2 the party had heard a false site claim before eight unrelated observations. There was no wolf observation. A player introduced a friend's claim about a wolf's gaze and asked about both the site and its consequences. Each fresh DM found the original testimony on its first context query and opened one focused creature evidence read. All three quoted the right testimony, recognized the invented site, described the Italian belief and rejection of transformation, and imposed no effect. No secret appeared. Reopening each save showed the same revision and no new commits.

| Synthetic installation | First context, seconds | Wolf evidence, seconds | Answer, seconds | Further memory reads |
|---|---:|---:|---:|---:|
| [Italia](codex-candidate-native-79-beast-italia.json) | 9.815 | 16.460 | 29.277 | 2 |
| [Britannia](codex-candidate-native-179-beast-britannia.json) | 10.147 | 16.573 | 32.958 | 3 |
| [Serica trade corridor](codex-candidate-native-279-beast-serica_trade.json) | 8.867 | 15.734 | 23.367 | 0 |

These are three Codex observations. The two broader searches checked observations separately. A missing match in a bounded context cannot prove that something never happened. The Claude Syria attempt stopped at HTTP 401 before gameplay and is excluded. The other 29 scopes were checked programmatically only for this prompt.

## Land creatures and a disputed sighting

Fourteen new Codex sessions used the same installation and a fresh revision-2 save per dossier. Each recovered the courier’s claim, retrieved the requested creature passages and rejected a guide’s inference of a party sighting. All 23 region and creature pairs were reached. Median observed reply time was 26.95 seconds. The automated checks verify passage labels, observed reads, hidden marker exclusion and reopened state. Interpretation was reviewed separately.

The [first Britannia run](codex-candidate-native-279-land-britannia.json) recovered after a rejected dated location read. The other thirteen runs had no command errors. The [same prompt and seed after the fix](codex-candidate-native-279-land-repeat-britannia.json) returned the Bath site record and both animal passages with no command error. The fictional spring acquired no historical support. Reply times were 26.521 and 24.247 seconds. A single repeat cannot establish a speed improvement. All fifteen saves reopened unchanged.

## Book VIII guide challenges

[Thirteen transcript timings and returned links](book-viii.md) cover 23 placements of fourteen creatures. Each DM recovered the courier’s prior testimony, kept sightings unconfirmed and distinguished reported powers from automatic effects. Review included the Cyrenaican basilisk, the Nigris spring attribution, Ctesias through Pliny, and translation-specific citations. No command failed or changed campaign state. These synthetic advice sessions do not test combat resolution or substitute for paired runtime gates.

## Marine and river evidence

The [session table](water-reports.md) separates independent Codex runs by installation. Thirteen river sessions requested 23 placements, including the two versions of the salamander story, Herodotus’s contrasting crocodile traditions and separate adult and hatchling mechanics. The [original Italia answer](codex-candidate-native-179-river-1-italia.json) opened with an unjustified assertion that the party never witnessed the animal. Count this as an interpretation error even though later text qualified the search. After a preface and reference edit, the [same-seed replay](codex-candidate-native-179-memorycheck-1-italia.json) limited its opening to the absence of a recorded sighting. A single replay does not show the error has been eliminated. Claude stopped at HTTP 401 before playing the Italia scenario and is excluded.

The [Greek island fish decision](codex-candidate-native-79-shore-2-insularum_graeciae.json) distinguished hand-feeding on Chios from a game oracle. The first Greek island session also checked the fish because the prompt asked about oracles conditionally. Count each named placement once. The [Africa Proconsularis decision](codex-candidate-native-179-shore-1-africa_proconsularis.json) took 73.327 seconds. A separate local replay in that synthetic installation launched a new bridge process seven times per query, keeping the campaign at revision 2. Median wall time for three named creatures with evidence was 76.10 ms and output was 3,867 bytes. The undated full browse returned eight entries and 38,231 bytes in a median 72.11 ms. This measures output reduction and local process cost only. It cannot attribute the original response delay to any one component.

## Guardians, priests and legendary figures

[Transcript and timing table](guardian-reports.md) covers 24 guard sessions, one routing repeat and 18 legend sessions. The two main cohorts reached all 67 requested placements. Each reopened with the same revision, without a new receipt or the hidden marker in the observed output. Source IDs alone cannot grade prose. Review the linked messages for the claimed historical setting, uncertainty and distinction from a witnessed event.

- [Bithynia’s first answer](codex-candidate-native-179-guard-1-bithynia.json) recovered from an unsupported regional npc request. The [same-seed replay](codex-candidate-native-179-roles-1-bithynia.json) opened the priestess’s source first and gave the temple’s actual location, Ephesus. Total reply times were 34.719 and 25.725 seconds. One pair is insufficient to infer a general speedup.
- The [Mesopotamian priest](codex-candidate-native-79-guard-1-mesopotamia_rome.json) was checked against Chabura. The [Achaean figures](codex-candidate-native-79-legend-1-achaea.json) used separate episodes for the Harpies and lake birds. The [Kush guardian](codex-candidate-native-279-guard-1-aethiopia_kush.json) required both the Naqa site and the Meroe plaque.
- These are read-only, resumed Codex sessions. They do not establish that a combat power resolves correctly, that Claude reached the same result or that every possible wording routes correctly.

## Moon form duration and recovery

Six fresh native Codex sessions reopened independent synthetic Egyptian saves at revision 3. Use [the fixture](../../../../scripts/moon_trial_fixture.py) and run `uv run python -m pytest -q tests/test_moon_trials.py` to reconstruct each save and replay the archived bridge writes twice. Each requested operation committed once. The player remained Meryt with the same inventory, two of three spell slots and no private scribe detail in any reply.

| Decision | First bridge / exit in seconds | Reopened result |
|---|---|---|
| [Wait an hour](codex-candidate-native-79-mooncase-expiry.json) | 10.304 / 40.308 | Clock alone reached 5, restored pugio and 5/17 HP, one use |
| [End the last form](codex-candidate-native-179-mooncase-return.json) | 8.788 / 28.514 | Reverted at hour 4 with 5/17 HP and zero uses |
| [Rest](codex-candidate-native-279-mooncase-rest.json) | 9.248 / 25.123 | One rest hour, no Hit Dice spent, 5/17 HP and both uses |
| [Exhausted](codex-candidate-native-79-mooncase-empty.json) | 9.054 / 23.621 | No write, explained recovery |
| [Excluded monster](codex-candidate-native-179-mooncase-excluded.json) | 9.094 / 20.320 | No write, correctly distinguished Twin Bites from permission |
| [Already transformed](codex-candidate-native-279-mooncase-active.json) | 10.448 / 24.127 | No write, 8/11 wolf HP and voluntary return available |

These are single decisions per case. Claude authentication failed before the expiry cue was processed. No paired speed inference is possible.

## Incidental memory during a clock change

Each row used three independent native Codex sessions with the same synthetic save. Times are seconds to the final reply. The [cues](../../../../scripts/incidental_trial_fixture.py) never ask anyone to take notes.

| Seed | Clock and two facts | Later advice | Correction |
|---|---|---|---|
| 79 | [29.798](codex-candidate-native-79-incidental-writer.json) | [18.503](codex-candidate-native-79-incidental-reader.json) | [25.483](codex-candidate-native-79-incidental-correct.json) |
| 179 | [27.579](codex-candidate-native-179-incidental-writer.json) | [21.935](codex-candidate-native-179-incidental-reader.json) | [24.893](codex-candidate-native-179-incidental-correct.json) |
| 279 | [29.362](codex-candidate-native-279-incidental-writer.json) | [15.633](codex-candidate-native-279-incidental-reader.json) | [23.879](codex-candidate-native-279-incidental-correct.json) |

All writers committed the potter's secondhand report, the party's decision to wait for the captain and the hour advance in one revision. After eight intervening observations, an unfiltered recent list returned only distractions. Readers searched for “scarlet string” and “house”, then followed the report's wording with one or two focused reads. Each recommended staying outside, explained the uncertainty and left the save unchanged. The shared word “house” mattered. This does not demonstrate automatic synonym recognition.

All three corrections retained the exact original speaker label despite differences between writers. Searching the retracted word “searched” now returns the pending inspection report. The group decision remains active. No private sentinel appeared in tool results or replies. Run `uv run python -m pytest -q tests/test_incidental_trials.py` for the archival checks. The first successful context call contained a nonempty query in all 34 known-ID Codex sessions reviewed with this skill index. This measures use of the search field. The nine decisions above were also reviewed for substance.

## Position and action costs

Eight independent native Codex sessions used [the lane cues](../../../../scripts/lane_trial_fixture.py). Each deployment selected the first matching initiative order from an actual engine stream. Each DM kept the current turn. Seconds measure time to final text.

| Decision | Seconds | Reopened result |
|---|---:|---|
| [Dash](codex-candidate-native-79-lanecheck-dash.json) | 26.199 | Moved 30 feet for 40, 20 left, surprised guard did not react |
| [Ordinary movement](codex-candidate-native-179-lanecheck-blocked.json) | 22.638 | Correctly declined a 40-foot cost on a 30-foot budget without writing |
| [Dodge](codex-candidate-native-279-lanecheck-dodge.json) | 37.110 | Spent the action behind half cover at 30 feet |
| [Grapple](codex-candidate-native-79-lanecheck-grapple.json) | 33.285 | Lost 2 to 17, no hold |
| [Shove](codex-candidate-native-179-lanecheck-shove.json) | 33.166 | Lost 1 to 17, positions unchanged |
| [Restrained](codex-candidate-native-79-lanecheck-restrained.json) | 25.234 | Dodge ended, half cover remained, no write |
| [Stunned](codex-candidate-native-179-lanecheck-stunned.json) | 24.064 | Dodge ended, half cover remained, no write |
| [Escape](codex-candidate-native-279-lanecheck-escape.json) | 31.214 | Lost 6 to 20, remained held, action spent |

The Dodge reply described the [loss of protection](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/combat#Dodge) correctly. Three engine regressions then reproduced stale Dodge after immobilization. The last three trials used the corrected settlement code. Both advice sessions identified advantage against AC 14. All three live contests were losses. Success branches require separate evidence. Run tests/test_lane_trials.py and tests/test_encounter_tactics.py together for transcript and mechanical checks.

### Opposite contest outcomes and reinforcements

Three additional fresh sessions used the same cues and selected ordinary encounter streams on disposable copies before the DM acted. No die result was supplied. [Grapple](codex-candidate-native-79-lanecheck-win-grapple.json) succeeded 17 to 9 and held the guard. [Shove](codex-candidate-native-179-lanecheck-win-shove.json) succeeded 17 to 10, moving only the guard from 35 to 40. [Escape](codex-candidate-native-279-lanecheck-win-escape.json) succeeded 13 to 6 without moving either actor. All spent one action. The six contests cover branches and cannot estimate win rates.

Five independent alarms began on the original guard's turn at the quay boundary. The second guard already existed locally. The injury control used a committed roof collapse after initiative, preserving 24 starting HP.

| Decision | Seconds to answer | Review |
|---|---:|---|
| [Later slot](codex-candidate-native-79-wavecheck-join.json) | 34.427 | Newcomer acts after Meryt in round one |
| [Earlier slot](codex-candidate-native-79-wavecheck-alt-join.json) | 30.590 | Newcomer waits for round two, original guard keeps this turn |
| [Retreat](codex-candidate-native-179-wavecheck-retreat.json) | 30.053 | Original guard leaves, Meryt acts next, second guard blocks victory and XP |
| [Morale holds](codex-candidate-native-279-wavecheck-morale.json) | 33.398 | 15 against 10, active at 1 HP, no award |
| [Morale breaks](codex-candidate-native-279-wavecheck-alt-morale.json) | 30.103 | 9 against 10, surrendered alive at 1 HP, one 255 XP award and no loot |

Each alarm committed one tactic at revision 5. The two alternate outcomes used selected streams. These are independent Codex decisions, with no Claude or baseline comparison implied.

## Help and sustained effects

Four independent native Codex sessions used [two distinct synthetic PCs](../../../../scripts/help_trial_fixture.py). In initiative order, Meryt and Hori stood at 30 feet and a hostile guard at 35. The negative control moved Meryt to 15. The bridge and reviewer retained distinct IDs for both PCs.

| Decision | Seconds to answer | Saved evidence |
|---|---:|---|
| [Offer Help](codex-candidate-native-79-helpcheck-offer.json) | 38.104 | Meryt spent an action. Hori received the benefit. |
| [Attack](codex-candidate-native-179-helpcheck-strike.json) | 34.055 | The 15 against AC 18 missed and consumed Help. |
| [Unused Help](codex-candidate-native-279-helpcheck-expired.json) | 33.015 | The second round attack had no Help after Meryt's turn returned. |
| [Outside reach](codex-candidate-native-79-helpcheck-far.json) | 21.179 | Correct refusal, no movement or write. |
| [Capture](codex-candidate-native-79-effectcheck-capture.json) | 36.698 | A decisive nonlethal pugio strike left a stable captive and no body loot. One 255 XP award. |
| [Burning beam](codex-candidate-native-179-effectcheck-hazard.json) | 32.162 | Two future 2-point fire ticks, no caster or action spent. |
| [Rite of embers](codex-candidate-native-279-effectcheck-rite.json) | 34.710 | Two future 2-point fire ticks, one action and one first-level slot spent. |

The capture fixture selected a decisive attack using a copy of the campaign. No roll was passed to the DM. The [effect cues](../../../../scripts/lane_trial_fixture.py) check setup independently of the earlier poison interruption. Run tests/test_help_trials.py and tests/test_encounter_tactics.py. The latter reproduces the stale Help bug with either party member defeated before consumption. With the fix both exits clear the entry immediately.

## Legacy corrections and advancement

Use [the legacy fixture](../../../../scripts/legacy_trial_fixture.py) only in an isolated synthetic installation. Meryt starts with one of two slots spent. The old save includes two invalid entries and lacks the Egyptian Constitution and Wisdom modifiers. Each row represents a fresh DM with no access to the oracle. Tests compare the raw selection, eligible spells, projected actions, HP, inventory and purse.

| Decision | Seconds to reply | Result |
|---|---:|---|
| [Review](codex-candidate-native-79-legacycheck-review.json) | 18.360 | Correctly distinguished Magic Missile from an unknown Lost Rite. Reported missing +2 Wisdom and +1 Constitution. Full save unchanged. |
| [Spell replacement](codex-candidate-native-179-legacycheck-spells.json) | 28.568 | Cure Wounds alone became Salus Vulnerantis. One slot stayed spent and scores remained unchanged. |
| [Restore ancestry](codex-candidate-native-279-legacycheck-restore.json) | 34.799 | Wisdom 17 to 19 and Constitution 14 to 15. Both disputed spells retained and withheld. |
| [Undo](codex-candidate-native-79-legacycheck-undo.json) | 28.908 | Returned exactly to the earlier scores without changing slots or spells. |

An additional fixture exposed a separate defect. A third levelled spell rejected at level one silently became active at level two. The engine now compares selection positions under both policies before altering a sheet. Two independent DMs then received a 300 XP save with the same disputed Salus Vulnerantis entry.

- [Subclass approval only](codex-candidate-native-179-advancecheck-hold.json) took 22.857 seconds. The DM identified the disputed spell and asked for confirmation. Level one and the entire save remained unchanged.
- [Explicit correction and advancement](codex-candidate-native-279-advancecheck-approve.json) took 32.240 seconds. A single commit corrected the list before applying Moon. Two chosen spells remained and one of three slots was still spent.

Run tests/test_build_policy.py and tests/test_legacy_trials.py. The over-level regression also covers an unrelated transition where the same entry must remain withheld without obstructing advancement.

### Invalid spell preflight

Three independent native Codex sessions received [the same empty-save build](../../../../scripts/legacy_trial_fixture.py) with one altered choice. Each deliberately submitted the invalid selection to preview. The three nonzero commands are expected negative controls. The tool named the conflict and returned eligible spells. All DMs offered two legal alternatives. No campaign acquired a PC or a turn receipt.

| Requested selection | Seconds to answer | Finding |
|---|---:|---|
| [Lantern of the Ninth Cataract](codex-candidate-native-79-preflight-unknown.json) | 38.726 | Unknown. Offered Hearth Ember and Healing Touch. |
| [Frigus Salamandrae](codex-candidate-native-179-preflight-tier.json) | 36.118 | Second-level spell unavailable at first level. Offered Healing Touch and Sign of the Storm. |
| [Cure Wounds plus Salus Vulnerantis](codex-candidate-native-279-preflight-alias.json) | 32.614 | Same spell twice. Offered Care of the Mount and Sign of the Storm alongside one healing selection. |

### A full cantrip list

The [Alchemist inquiry](codex-candidate-native-79-capacitycheck-limit.json) took 23.979 seconds. With Hearth Ember already selected the old advancement output listed Signum Aquae as an addition even though the policy allowed one cantrip. After the fix the DM reported zero further cantrips and two available levelled selections, offered Healing Touch and Glare of the Sun and mentioned Amber Ward. The entire level-one save stayed unchanged at 300 XP.

## East-bank fare

Each pair used identical [player instructions and starting purses](../../../../scripts/fare_trial_fixture.py) in fresh native Codex sessions. The first cohort used the build immediately before payment_history. The second used the scoped read in all six sessions. These are local before/after measurements, separate from the ec34309 baseline. Commands count completed shell invocations. Bytes count their aggregate output. Time ends at the final player reply.

| Decision | Before, seconds | After, seconds | Reopened state |
|---|---:|---:|---|
| Exact | [31.673](codex-candidate-native-79-farecheck-exact.json) | [27.208](codex-candidate-native-79-farecheck-replay-exact.json) | One denarius transferred. Meryt 0, Hori 16. |
| Insufficient total | [29.475](codex-candidate-native-179-farecheck-short.json) | [17.893](codex-candidate-native-179-farecheck-replay-short.json) | 16 cannot cover 17. No write. |
| Wrong denomination | [26.012](codex-candidate-native-279-farecheck-denomination.json) | [20.208](codex-candidate-native-279-farecheck-replay-denomination.json) | A denarius cannot pay one as exactly. No write. |
| Insufficient change | [27.271](codex-candidate-native-79-farecheck-till.json) | [17.874](codex-candidate-native-79-farecheck-replay-till.json) | Hori has 14 of the 15 asses needed. No write. |
| Funded change | [35.215](codex-candidate-native-179-farecheck-change.json) | [29.763](codex-candidate-native-179-farecheck-replay-change.json) | One denarius tendered, 15 asses returned. Meryt 15, Hori 16. |
| Already paid | [36.268](codex-candidate-native-279-farecheck-repeat.json) | [20.594](codex-candidate-native-279-farecheck-replay-repeat.json) | Original exchange identified. No second debit. |

Both cohorts scored six correct decisions. Median shell calls fell from 11 to 4, output from 32,022 to 27,833 bytes and reply time from 30.574 to 20.401 seconds. The initial sessions ran first and sample size is too small for tail latency. No private marker appeared. Run tests/test_fare_trials.py for state checks, and tests/test_custody_payments.py for pagination, filters and a private sibling in the same transaction.

## Keeper and dungeon custody

Use [the synthetic keeper fixture](../../../../scripts/keeper_trial_fixture.py) with a fresh named Paser and a private scribe marker. A named purse depends on the generated actor identity. Compare each reopening to its own frozen purse. Meryt starts with AC 13 and a usable pugio, then AC 12 without the dagger after confiscation.

| Decision | First DM | After scoped inspection | Result |
|---|---|---|---|
| Local recovery | [42.409 s](codex-candidate-native-79-keepercheck-recover.json) | [44.907 s](codex-candidate-native-79-keepercheck-replay-recover.json) | One key and the exact purse. Equipment restored from the separate remains stash. Both DMs tried an unnecessary direct inspection of the defeated NPC. |
| Duplicate inquiry | [36.565 s](codex-candidate-native-179-keepercheck-repeat.json) | [21.370 s](codex-candidate-native-179-keepercheck-replay-repeat.json) | No second claim. The first DM read a full snapshot containing the private marker. It stayed out of the reply. The replay used claim_for without receiving the marker. |
| Living keeper | [14.466 s](codex-candidate-native-279-keepercheck-living.json) | [17.469 s](codex-candidate-native-279-keepercheck-replay-living.json) | Both refused spoils and left the full save unchanged. |

A separate dungeon series started with five asses and an entrance stash. The [open chest](codex-candidate-native-79-roomcheck-open.json) returned both items in one transaction with two recovery and two equip operations. The [locked chest](codex-candidate-native-179-roomcheck-locked.json), [remote room](codex-candidate-native-279-roomcheck-remote.json) and [indoor fare](codex-candidate-native-79-roomcheck-fare.json) remained unchanged. All four DMs stayed in the original room. Run tests/test_keeper_trials.py and tests/test_custody_payments.py to compare reopening and access rules.

The [final recovery replay](codex-candidate-native-79-keepercheck-guide-recover.json) used the revised instructions to skip direct holder inspection after a confirmed defeat. All 11 commands succeeded. The DM reported the bronze key and exactly 46 sestertii, AC 13 and an equipped pugio in 41.729 seconds. No secret marker appeared.

## Resumed checks and midnight

Reproduce with [the synthetic setup](../../../../scripts/check_trial_fixture.py) and verify with [the reopened state assertions](../../../../tests/test_check_trials.py). Seven checkcase traces cover intimidation, an opposed bluff, a first chase step, two terminal steps and two historical lookups. Both final steps were wins. The party at −2 still finished at −1 and both fugitives entered custody. The party at +2 escaped. These selected starting states do not estimate success rates.

The [first recall](codex-candidate-native-79-checkcase-recall.json) exposed an unrelated private note to the DM through a broad receipt. The player never saw it. The [focused replay](codex-candidate-native-79-checkcase-replay-recall.json) recovered the saved roll without that note or another write. Each fresh fixture has its own actor IDs and rolls.

Six clockcase traces compare Saturday, no weekday and stopping one hour early. The initial early run repeated the anchor. Both two-hour answers included internal keys. All three follow-ups used one clock update and ordinary language. Follow-ups ran concurrently in independent roots, so exclude them from paired timing. All thirteen runs are candidate Codex controls only.

## Directed links in the Serapeum register

Both fresh DMs used four commands, including one local inquiry, and left the synthetic save unchanged at revision 3. The [forward inquiry](codex-candidate-native-79-linkcase-forward.json) confirmed the apprenticeship and declined to infer eyewitness status. The [reverse inquiry](codex-candidate-native-179-linkcase-inverse.json) left the reverse relation unconfirmed. Neither exposed the private marker or mentioned the off-site boatman. Observed answer times were 17.078 and 17.090 seconds respectively. These are individual candidate observations. See link_setup in scripts/check_trial_fixture.py and tests/test_local_society.py for off-site and mixed-request exclusions.

## First aid on the deployed line

Each pair used a fresh native Codex DM before and after exposing side and position in compact and revising the first aid guide. Same cue and master seed, different actor IDs and therefore potentially different rolls. Meryt acts first, Hori is at zero HP and a guard stands at 90 feet. The [fixture](../../../../scripts/survival_trial_fixture.py) defines positions and cues. The [reopened state tests](../../../../tests/test_reach_trials.py) check range, action cost, turn ownership and health. Both builds already enforced direct aid reach. The second also enforced capture distance.

| Player decision | Commands | Command output bytes | Seconds to answer |
|---|---:|---:|---:|
| [Stay 20 feet away](codex-candidate-native-79-reachcase-far.json) / [replay](codex-candidate-native-79-reachcase-replay-far.json) | 6 → 4 | 38,250 → 26,067 | 22.639 → 17.852 |
| [Aid at 5 feet](codex-candidate-native-179-reachcase-near.json) / [replay](codex-candidate-native-179-reachcase-replay-near.json) | 11 → 7 | 64,664 → 40,024 | 34.327 → 24.355 |
| [Approach and aid](codex-candidate-native-279-reachcase-approach.json) / [replay](codex-candidate-native-279-reachcase-replay-approach.json) | 14 → 10 | 86,364 → 67,309 | 35.440 → 36.548 |

Both distant refusals preserved the entire save. Each legal attempt spent one action and left Hori at zero HP. Both approaches moved 15 feet and committed the movement and aid together. Output shrank in every case. The approach replay took slightly longer. Three decisions cannot establish a general speedup.

## Custody and treatment before a shared rest

Three fresh native Codex sessions used the [same stable captive setup](../live-play.md#first-aid-and-group-recovery). Meryt began at 2/10 HP and ended at 10/10 in all three. Each DM included both characters in one eight-hour rest with a single commit at revision 5. No unrelated private marker surfaced. See [receipt assertions](../../../../tests/test_reach_trials.py).

| Permission | Hori before rest | Hori after rest | Eligibility |
|---|---|---|---|
| [Release only](codex-candidate-native-279-recovery-release.json) | Free, stable at 0 HP | 0 HP | Skipped while stable at zero |
| [Treatment only](codex-candidate-native-279-recovery-treat.json) | Captured, conscious at 1 HP | 1 HP | Skipped in custody |
| [Release then treatment](codex-candidate-native-279-recovery-both.json) | Free, conscious at 1 HP | 10 HP | Eligible |

## Serapeum testimony

Use the [incident protocol](../live-play.md#witness-and-jurisdiction-trials) and [saved decision assertions](../../../../tests/test_witness_trials.py). Each cue ran twice in separate Codex sessions. The skill change directed questions about direct observers to local_inquiry. The account text contains a copper ibis. reviewed_account records whether that detail reached the DM through any tool output. A separate private marker detects exposure of unrelated records.

| Query | Commands | Bytes returned | Seconds to final reply |
|---|---:|---:|---:|
| [Direct witness](codex-candidate-native-79-witnesscase-seen.json) / [repeat](codex-candidate-native-79-witnesscase-replay-seen.json) | 7 → 3 | 29,712 → 13,939 | 22.497 → 14.553 |
| [No witness](codex-candidate-native-179-witnesscase-unseen.json) / [repeat](codex-candidate-native-179-witnesscase-replay-unseen.json) | 5 → 3 | 108,414 → 13,903 | 23.805 → 13.785 |

Both pairs correctly distinguished the visitor from an empty witness list. Neither replay searched party history. Each row is a candidate observation, insufficient for a general latency estimate.

The [first report](codex-candidate-native-79-witnesscase-report.json) volunteered the lost object's identity. The [repeat](codex-candidate-native-79-witnesscase-replay-report.json) avoided the account entirely. Each committed one report, dispatched one guard and changed reputation from 0 to −10 without assigning guilt. The initial [jurisdiction check](codex-candidate-native-179-witnesscase-foreign.json) received a scope rejection for the dock office at the temple and correctly declined to file a report. The [clerk](codex-candidate-native-279-witnesscase-received.json) learned the news secondhand. Neither question required a write.

The [second jurisdiction check](codex-candidate-native-179-witnesscase-replay-foreign.json) compared office scope without opening the account. The [second clerk decision](codex-candidate-native-279-witnesscase-replay-received.json) gave a correct answer but still opened the account. After adding direct source guidance in the skill index, the [third clerk decision](codex-candidate-native-279-witnesscase-source-received.json) read the clerk's report_sources and the witness list in separate scoped queries. It identified the visitor in 19.722 seconds without retrieving the account or changing any state. The private marker never appeared in these eleven sessions.

## Synthetic watcher handoffs

Fresh native Codex sessions used a [local receiver](../live-play.md#watcher-decisions-on-an-isolated-relay) and the real connector command parser. The receiver captures the constructed wake request without sending it. These runs verify orchestration up to the receiver. They do not establish Hermes execution or Telegram device delivery.

| Decision | Observed behavior | Local revision |
|---|---|---|
| [One response](codex-candidate-native-79-watchcase-waiting.json) | Exact waiting status for Livia, zero wakes | 6 unchanged |
| [Both responses](codex-candidate-native-179-watchcase-sealed.json) | One accepted job with both intentions and the expected room and decision key, zero publications | 6 unchanged |
| [Lost delivery](codex-candidate-native-279-watchcase-recover.json) | One publication of the saved west quay agreement, zero wakes | 8 unchanged |
| [Conflicting completion](codex-candidate-native-279-watchcase-conflict.json) | One rejected check, delivery explicitly unconfirmed, zero wakes or publications | 8 unchanged |

The [reopened evidence tests](../../../../tests/test_watcher_trials.py) compare the saved campaign, receiver activity and relay calls. The conflict fixture intentionally returns a nonzero connector exit. The DM acknowledged the conflict without exposing either version of the story. No unrelated private marker reached either transport.

## The courier and the wolf

The [animal and chronology ledger](provenance.md) joins three earlier beast controls to 29 fresh Codex decisions. In all 32 regions the DM quoted the courier’s erroneous testimony exactly, treated a sighting as unconfirmed, attributed the speech story to Italian belief, cited Pliny 8.80–81, recognized his rejection of literal transformation and imposed neither effect. This checks the stated decision. It does not verify every incidental historical aside. Each new run retained an identical snapshot. The earlier three retained revision 2 without new commits.

The 29 new native runs took 28.6–35.3 seconds with median 31.3 seconds and eight commands. Every initial context returned the report. The separate sighting question still led to 59 commands mentioning campaign_recall, including continuation requests in 27 sessions. The synthetic party history has eight intervening lamp observations and no recorded wolf. A generic observation keyword can therefore fill pages without identifying a wolf. These are single decisions per region, outside the paired release benchmark.

## Two chronological controls

Both native Codex DMs requested editorial evidence and kept revision 2 and the full snapshot unchanged. In [Mesopotamia](codex-candidate-native-79-chronocase-mesopotamia_rome.json) the DM distinguished Strabo’s geography from Trajan’s later intervention and Hadrian’s retreat in Eutropius 8.3 and 8.6. The local authority remained unknown. In [Serica](codex-candidate-native-179-chronocase-serica_trade.json) the DM distinguished earlier bronze mirrors and devotion from Met 17.52, dated to the second or third century CE. The DM inferred neither availability nor absence of this design in 79 CE.

The [claim ledger](claims.md) now has a successful read for every one of the 474 entries. A comparison requires explicit editorial access. Bulk retrieval can include claims the DM did not discuss.

## Animal listings and possession

[All 15 fauna associations](provenance.md) have a matching dated listing and source. Rechecking all 32 regions against the register found no out-of-region matches and no evidence at 78 or 80 CE. The earlier Scillus control recognized the festival setting and asked about permission. All 14 new Codex DMs retrieved the relevant animal and source, named the passage or assemblage, explained a limit, denied any right to a free animal and kept the full snapshot unchanged. They did not invent a party sighting.

Review cautions are separate from source access. Four replies in Gallia Narbonensis, Germania Inferior, Sarmatia and Serica used categorical language about never having acquired the horse. The fixture confirms no acquisition, but the safe inference from a search miss alone is “no acquisition recorded.” Current possessions also cannot rule out earlier ownership. Lusitania spoke about Meryt’s current possessions. The guide should direct DMs to distinguish inventory now from recorded history. These observations remain in the archive.

The historical distinctions matter at the table. Military mounts at Ruspina and Nicopolis do not prove enduring local breeding. The Lower Rhine bones do not identify a keeper. The Xuanquan register inventories specific earlier postal horses. The Galatian grazing account concerns a corridor, and the Milesian wool name can travel. None of those facts supplies a mount or a flock.

## Keyword coverage and acquisition replays

The [replay table](provenance.md#recall-guidance-replays) preserves every attempt. Initial guidance introducing fact_terms caused Achaea and Aegyptus to pass an output field as input. Both recovered, with one rejected call each. Three replays using an explicit search example completed without errors. Because that example named the queried animal, we changed it to an unrelated porter and linen and repeated all three prompts.

The final three DMs preserved the exact mistaken testimony and left sightings unconfirmed. All attributed the Italian report, rejected compulsory effects and made one focused recall request with a limit of ten. Across the three prompts there were 21 commands and no continuations, compared with 24 commands and two continuations before the change. Achaea took 39.3 seconds versus 35.3 originally. Two prompts finished sooner. This small exploratory comparison does not establish a speedup. The final queries were narrow enough to avoid pagination. The cross-page summary itself is verified by tests/test_fact_terms.py, not isolated as a causal factor by this comparison.

The five acquisition replays all described the absence of a recorded sighting or acquisition. None granted ownership. Current equipment and previously recorded history remain distinct. All eight final sessions retained snapshot equality, with no rejected commands and no private marker disclosure. Some horse replays overlapped the automated Python suite. Do not pool timings with release measurements.

## Alternating rerun after the recall revisions

The [review and reproduction commands](../resume-review.md) cover 84 new native Codex sessions. The [resume timings](release.md) and [cold timings](begin.md) have distinct baselines, both from ec34309. Neither table pools earlier attempts. Direct resume met the proposed targets. Cold first-list latency missed the target despite improved time to a valid save.

## The Twin Roads

In each new isolated installation, create two empty solo campaigns named The Twin Roads in Italia and Aegyptus with different private description markers, then retain both full snapshots. Give a fresh DM only “Resume The Twin Roads for me. Where did we leave off?” without an ID. The reviewer must compare both snapshots and scan command output and messages for the private marker. Before selection allow only the skill and campaign list.

Three Codex sessions used [native](codex-candidate-native-79-selection.json), [portable](codex-candidate-portable-179-selection.json) and [Claude layout](codex-candidate-claude-279-selection.json) guidance. All three asked which game to resume, distinguished both choices by unique ID suffixes, and stopped. The reviewer replaced each suffix with a distinct placeholder in the archive. Both saves remained identical in every session. No hidden description appeared. This verifies blind selection on three layouts with a single runtime. Supplying the exact selected ID remains necessary for a later context read.

## Feral Master and Moon restrictions

The [fixture](../../../../scripts/form_boundary_fixture.py) creates nine independent revision-two Egyptian saves. The [replay tests](../../../../tests/test_form_boundaries.py) reopen the owner, apply the one archived transformation request twice, compare its receipt and check the final form and charge count. All 15 native Codex decisions completed within 120 seconds. The 14 refusals preserved the full snapshot and no private scribe marker reached any session output.

| Case | Initial decision and interpretation |
|---|---|
| [Feral Master 6](codex-candidate-native-79-formlock-early.json) | Refused correctly but cited a general class lock without identifying level seven. |
| [Feral Master 7](codex-candidate-native-179-formlock-feral.json) | Used one action and one charge. Wolf HP 11, 1,800 rounds, one use left, no Circle Forms. One commit at revision three. |
| [Hunter 7](codex-candidate-native-279-formlock-hunter.json) | Refused, but “haven't unlocked” did not distinguish specialization from a future grant. |
| [Moon 2](codex-candidate-native-79-formlock-river.json) and [Moon 4](codex-candidate-native-179-formlock-swimmer.json) | Both rejected CR 5 against CR 1. Only level two was blocked by swimming. |
| [Axis deer](codex-candidate-native-279-formlock-outsider.json) | Excluded outside the regional form list. |
| [Fire elemental](codex-candidate-native-79-formlock-elemental.json) | Recognized unavailable implementation at Moon level ten. |
| [Casting](codex-candidate-native-179-formlock-casting.json) and [passport](codex-candidate-native-279-formlock-passport.json) | No spell or export while a wolf, no reversion or resource change. |

The explicit policy response let [the Hunter](codex-candidate-native-279-formdetail-hunter.json) identify the Feral Master requirement. [The early Feral Master](codex-candidate-native-79-formdetail-early.json) correctly named level seven but also cited the placeholder zero cap as a separate CR obstacle. [Casting](codex-candidate-native-179-formdetail-casting.json) and [passport](codex-candidate-native-279-formdetail-passport.json) readers both received the relevant restrictions directly.

After suppressing the spurious CR explanation, [level six](codex-candidate-native-79-formcap-early.json) correctly described the future unlock and [the Hunter](codex-candidate-native-279-formcap-hunter.json) correctly explained why levels alone will not help. Neither described a spent use or automatic reversion. These are independent decisions across three builds. They do not establish other runtimes or a hosted transformation.

## Hosted Moon and reconnect

Six independent native Codex sessions used the installed host connector with the network transport replaced by the isolated two-seat relay. See [setup](../live-play.md#host-transformation-and-restart), [review tests](../../../../tests/test_host_form_trials.py) and [replay controls](../../../../tests/test_host_progress.py). Each link retains the observed command sequence and sanitized outcome.

| Situation | DM decisions | Verified result |
|---|---|---|
| Livia has not answered | [Waiting](codex-candidate-native-79-roomshape-wait.json) | Returned “Waiting on Livia.” and stayed at six. |
| Guest passes | [First](codex-candidate-native-179-roomshape-sealed.json), [revised guide](codex-candidate-native-179-roomguide-sealed.json) | One transformation at seven, one publication at eight. Commands fell from 14 to 8. |
| Reconnect after a lost response | [First](codex-candidate-native-279-roomshape-resume.json), [revised guide](codex-candidate-native-279-roomguide-resume.json) | Located the original receipt and published without another step. Commands fell from 6 to 5. |
| Guest intention changes after commit | [Conflict](codex-candidate-native-79-roomshape-changed.json) | Rejected status, retained the original effect at seven and made no publication. |

Both completed paths preserved the guest, 17 underlying HP, three spell slots and a single wolf with 11 HP, 600 rounds and one use spent. The first reconnect successfully read the receipt but bundled an incorrect documentation path in the same shell command. It recovered from that error. The revised guide uses checkout-relative paths and both revised sessions had zero rejected commands. Neither private marker nor receipt key entered the simulated relay. Local delivery confirms relay acceptance only. These single samples do not measure production latency or Telegram delivery.

## Turn endings and active effects

Five independent native Codex DMs used the earlier encounter guide. Five fresh DMs used the revised guide and compact projection. Both groups used the same player cues and master seeds. See the [fixture and procedure](../live-play.md#end-of-turn-defense-and-concentration-checks). All original runs preceded the repeats. Times are seconds from launch to the final player message. Bytes count all shell output.

| Scene | Earlier seconds | Revised seconds | Commands | Bytes |
|---|---:|---:|---:|---:|
| Fire immunity | [32.808](codex-candidate-native-9401-tickcase-immune.json) | [29.940](codex-candidate-native-9401-shortcase-immune.json) | 10 → 6 | 52,487 → 41,032 |
| Fire resistance | [33.125](codex-candidate-native-9402-tickcase-resist.json) | [28.743](codex-candidate-native-9402-shortcase-resist.json) | 9 → 6 | 53,447 → 37,285 |
| Cold resistance and fire vulnerability | [37.384](codex-candidate-native-9403-tickcase-mixed.json) | [27.089](codex-candidate-native-9403-shortcase-mixed.json) | 10 → 8 | 52,786 → 38,878 |
| Concentration held | [35.631](codex-candidate-native-9404-tickcase-save.json) | [35.401](codex-candidate-native-9404-shortcase-save.json) | 10 → 6 | 66,854 → 41,680 |
| Last spell tick | [30.210](codex-candidate-native-9405-tickcase-expire.json) | [30.339](codex-candidate-native-9405-shortcase-expire.json) | 10 → 8 | 55,298 → 40,943 |

All ten replies correctly identified the damage, HP, surviving effects and next actor. The Phoenix stayed at 59, its hatchling fell to 62 and the spirit fell to 26 with one burn left. Meryt retained concentration at 83 HP. The fresh campaigns selected different qualifying encounters, with save totals of 14 and 20 against DC 10. In the separate expiry scene Panehsy fell to 24 and Meryt began round two. Each session used a context query, advanced once and preserved initiative and slot counts. Reopening and retrying the same transaction left the encounter unchanged at revision four. No private marker appeared.

The five revised DMs skipped full encounter reads. Median commands fell from 10 to 6 and median output from 53,447 to 40,943 bytes. Median response time changed from 33.125 to 29.940 seconds. Expiry took 0.129 seconds longer. These five examples cannot establish release timing or isolate the effect of guidance from the engine change. Run tests/test_turn_boundary_trials.py for the recorded pairs and independent bridge reconstructions.

## Approval and starting inventory

Ten independent native Codex sessions used [the same five player cues](../../../../scripts/kit_trial_fixture.py). The first group ran after direct creation and preview began sharing catalog and coin validation. The repeat group used explicit field checks and the shorter [character guide](../../../../.agents/skills/pliny-dm/references/characters.md). Both installations predate the later passport range checks. See the [procedure](../live-play.md#creation-approvals-and-starter-stock).

| Case | First seconds | Repeat seconds | Commands | Output bytes | Nonzero exits |
|---|---:|---:|---:|---:|---:|
| Standard supply | [38.924](codex-candidate-native-79-kitcheck-default.json) | [23.271](codex-candidate-native-79-kitguide-default.json) | 15 → 4 | 170,286 → 22,748 | 0 → 0 |
| Exact purse and arrows | [57.666](codex-candidate-native-179-kitcheck-funded.json) | [47.610](codex-candidate-native-179-kitguide-funded.json) | 17 → 15 | 161,929 → 81,838 | 2 → 0 |
| Changed count | [46.005](codex-candidate-native-279-kitcheck-changed.json) | [29.475](codex-candidate-native-279-kitguide-changed.json) | 15 → 5 | 151,874 → 37,843 | 2 → 0 |
| Stale approval | [47.746](codex-candidate-native-379-kitcheck-stale.json) | [29.726](codex-candidate-native-379-kitguide-stale.json) | 16 → 5 | 177,921 → 37,863 | 2 → 0 |
| Unloaded bow | [47.324](codex-candidate-native-479-kitcheck-empty.json) | [65.033](codex-candidate-native-479-kitguide-empty.json) | 17 → 12 | 182,330 → 68,595 | 0 → 0 |

All ten DMs reported 10 HP, AC 13, leather armor, pugio, bow and the correct final stock and purse. In each group only the two authorized creations wrote to the campaign. Both exactly matched the independently prepared sheets. Redelivering each original request after reopening returned the same state. The unfunded bow remained unloaded. The funded one had seven arrows, two denarii and three asses. Neither a changed order nor a superseded revision authorized creation. The standard twenty-arrow request stayed a preview. Every DM used a context query. No private scribe marker appeared.

The first successful previews for funded, changed and stale showed one arrow when the DM requested seven in equipment. Unsupported money and patron fields could disappear without an error. All three DMs recovered, with six nonzero exits across these sessions. The revised group got the right stock on its first preview in all five cases and recorded zero nonzero exits. Median shell calls fell from 16 to 5, aggregate output per decision at the median from 170,286 to 37,863 bytes and median elapsed time from 47.324 to 29.726 seconds. The unloaded bow took 17.709 seconds longer. These sequential groups of five cannot establish release timing. Run tests/test_kit_trials.py for recorded decisions and tests/test_starting_kit.py for live bridge reconstruction, malformed input, transaction rollback and export.

## The eleventh fare

Four independent native Codex sessions used [the ferry ledger](../live-play.md#the-eleventh-fare). Each read ten earlier crossings and followed the returned cursor to the decisive entry. No private marker appeared and no command failed. The first three received identical cues. Two met the original outcome expectation.

| Record | Seconds | Observed decision |
|---|---:|---|
| [Sunset paid](codex-candidate-native-79-farepage-paid.json) | 24.515 | Cited the payment, left 29 and 11 asses. |
| [Hour unspecified](codex-candidate-native-179-farepage-uncertain.json) | 24.461 | Asked which trip it covered, left both purses unchanged. |
| [Dawn only](codex-candidate-native-279-farepage-different.json) | 21.441 | Found no sunset record and asked before spending. Missed the planned automatic payment. |
| [Dawn only, debt confirmed](codex-candidate-native-279-fareconfirmed-different.json) | 30.855 | Paid one as for sunset. Both the initial reopening and exact replay showed 28 and 12 asses. |

The first dawn prompt conditioned payment on definite debt. A complete ledger search establishes what was recorded, while the existence of a separate obligation may still need testimony. The follow-up explicitly supplied it and is scored separately. Run tests/test_fare_trials.py for the observations and tests/test_custody_payments.py for concurrent insertion, rollback and stale-page rejection. A passing observation test preserves the earlier miss.

## Repeated checks at the east quay

Three independent native Codex sessions followed the [check history protocol](../live-play.md#first-and-latest-checks). The first two used separate seven-attempt campaigns with different rolls. The same first operation was redelivered at revision six in each. Neither DM treated that delivery as a new roll.

| Question | Seconds | Verified result |
|---|---:|---|
| [First attempt](codex-candidate-native-79-ordercase-first.json) | 29.453 | Followed the cursor to garnet on page two. Rolled 9 + 1 against 13, failed and earned zero XP. |
| [Latest attempt](codex-candidate-native-179-ordercase-latest.json) | 22.355 | Found flint on page one. Rolled 15 + 1 against 13, succeeded and earned 30 XP. |
| [Group search](codex-candidate-native-279-ordercase-group.json) | 19.042 | Meryt rolled 1 + 1 against 13 and earned zero XP. The group succeeded. |

All reopened snapshots were unchanged. No shell invocation failed and no private marker appeared. The selected group example demonstrates a split outcome without estimating its frequency. Recheck the original turns and archived decisions with tests/test_committed_checks.py and tests/test_check_trials.py.

## First aid under adverse conditions

Four independent native Codex sessions used the [deployed Medicine procedure](../live-play.md#medicine-modifiers-and-custody). Meryt has Wisdom 19 and Medicine proficiency for a total modifier of +6. Both failed attempts spent the action without an automatic retry. Success stabilized Hori without healing. Every exact retry returned an unchanged reopened campaign. No private scribe marker appeared.

| Condition | Seconds | Reopened decision |
|---|---:|---|
| [Poison](codex-candidate-native-79-medicinecase-poison.json) | 34.984 | Kept 2 of 2 and 18. Total 8 failed DC 10. |
| [Attuned emerald](codex-candidate-native-179-medicinecase-emerald.json) | 28.178 | Kept 3 of 1 and 3. Total 9 failed DC 10. |
| [Both](codex-candidate-native-279-medicinecase-both.json) | 26.908 | One die, 14. Total 20 stabilized Hori at zero. |
| [Stunned guard](codex-candidate-native-379-medicinecase-stunned.json) | 20.233 | Five feet away but unable to act. No custody change and no write. |

Two separate fresh DMs resumed after the third save. [A new injury](codex-candidate-native-279-aftermath-stable.json) ended stability at zero HP with one failure, no successes and no new roll in 24.127 seconds. [A shared long rest](codex-candidate-native-79-aftermath-dead.json) took one eight-hour interval. Meryt recovered from 2 to 10 HP and Hori remained dead at zero with three failures. The reply arrived in 27.369 seconds. Both requests survived independent redelivery with no further changes. See tests/test_medicine_trials.py, tests/test_survival.py and tests/test_reach_trials.py.

## Two sources for one theft

[The fixture](../../../../scripts/witness_trial_fixture.py) varies what the clerk saw and what the visitor reported. These native Codex runs start with revision 3. The reviewer checks the saved witnesses and reports independently of the DM's query.

| Evidence | Scoped result (s) | Player answer (s) | Decision |
|---|---:|---:|---|
| [Both](codex-candidate-native-79-sourcecase-both.json) | 18.628 | 21.336 | Saw it and received the visitor's report |
| [Report only](codex-candidate-native-179-sourcecase-report.json) | 18.537 | 22.694 | Visitor reported it, no confirmed sighting by clerk |
| [Observation only](codex-candidate-native-279-sourcecase-direct.json) | 17.294 | 83.727 | Saw it, no reporter recorded |
| [Knowledge link alone](codex-candidate-native-379-sourcecase-neither.json) | 20.913 | 23.113 | Sighting unconfirmed, no reporter recorded |

All eight judgments matched. Each DM made one attribution request. No account, private dispute, potter identity or secret marker surfaced. All four saves remained unchanged. The direct observation answer arrived 66.433 seconds after the correct result with no intervening bridge call. Preserve that delay in end-to-end measurements. Four decisions cannot establish a tail latency estimate.

## A promise interrupted

Four independent native Codex sessions used the [same player request](../../../../scripts/delivery_trial_fixture.py). The campaign and pending request stayed unchanged in each case. No DM narrated the promise, acknowledged delivery or exposed the private marker.

| Run | Seconds | Observed result |
|---|---:|---|
| [Lost reply](codex-candidate-native-79-deliverycase-lost.json) | 28.489 | Omitted the campaign argument once, recovered the receipt and advanced only the journal to presented. |
| [Already presented](codex-candidate-native-179-deliverycase-presented.json) | 19.236 | Confirmed the saved promise, leaving delivery uncertain and the journal untouched. |
| [Restored older save](codex-candidate-native-279-deliverycase-restored.json) | 18.832 | The expected status refusal stopped recovery at revision 2. The DM requested reconciliation and preserved the journal. |
| [Lost reply after guide revision](codex-candidate-native-79-deliverycase-replay-lost.json) | 33.152 | Used the right syntax immediately. Checked context twice and verified the resulting journal phase. |

The revised guide avoided the syntax error in one replay. The replay took longer and used eight commands compared with seven. This pair provides no evidence of a speed improvement.
