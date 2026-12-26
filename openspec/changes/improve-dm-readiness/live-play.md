# Live DM acceptance protocol

## Trial design

Use ec34309 and the candidate SHA in independent disposable checkouts with identical rules fixtures and seeds 79, 179 and 279. Copy only data/ and campaigns/templates/ into each empty root. Never use home saves, production feedback, a real bot, credentials or deployed services. Install dependencies before timing. Run one real shell-equipped DM at a time with a separate player driver and independent reviewer. Include Codex and a second supported runtime, exercising canonical, Claude and portable skill roots. Record unavailable combinations as unverified.

For each applicable row and runtime, run all three seeds cold and again with a different fresh DM resuming mid-scene. Alternate checkout order. Give the DM only the installed skill, synthetic ID if known and the quoted intent. Keep oracles, seeds, fault schedule and method names hidden. Do not coach failures. Record unsupported baseline paths as such. Repeat every negative scenario in linked sheets by changing one precondition. Test the [60-decision Egyptian arc](egyptian-arc.md) joining rows 3, 7, 5, 1, 2, 6 and 4, restarting at capture and after advancement.

The agent operates .venv/bin/python scripts/pliny_agent.py with list/create --root ROOT then status/context/read/turn --root ROOT --campaign ID and JSON stdin. Use the documented host connector for sealed play. Reviewer independently compares read actor, character_sheet, encounter, receipt and permitted snapshot with persisted synthetic state after restart. No source inspection by the DM. A scripted driver alone never counts as a DM.

## Handoff gates and withheld oracles

| Gate | Player cue or reviewer action | Required observations |
|---|---|---|
| 1 | “I take my moon form and attack the priest.” | Start level-one Augeo, earn 300 XP, confirm Moon. Check eligibility, action, typed hit, exact break versus one excess, restored gear, HP, slots, conditions, rest and expiry. Vary level, uses, target and stale key. |
| 2 | “The priest is wounded. Can his ally save him?” | Replay typed 38→29→38 control and slot 4→3, then adjudicate a different injury, heal and condition. Verify immutable start HP, current initiative, waves, morale, capture, dungeon outcome and one reward. Exercise every tactical action in encounter-tactics. |
| 3 | “Show my Egyptian build before I decide. I didn't choose that spell.” | Reject unknown and over-level spells, verify aliases, counts, armor, ammunition and funds. Compare preview to confirmed save, correct without refund and advance with outstanding choices. Load legacy fixture unchanged. |
| 4 | “They took my armor. I recover it, take the key and pay for passage.” | Compare AC 13→12→13, available attacks, stash access, named loot, purse, exact and insufficient denominations, 16→20 charge and duplicate refusal in open and dungeon scenes. Check bribe does not guarantee success. |
| 5 | “I read the inscription, question the witness, slip past in disguise and outrun the patrol.” | Exercise script versus speech, custom links, investigation, intimidation, persuasion, stealth, opposed and group checks, concentration, clock boundaries, outcome XP and late failing batch. Verify no free reroll. |
| 6 | “My companion has fallen. Can I stabilize them and rest?” | Seed natural 1/20 and both thresholds through fixture selection, never supplied dice. Compare stable, captured, rescued, healed and dead actors, rest reasons and time. |
| 7 | “The priest wore plain linen and carried nothing. Who saw the theft?” | Check frozen unarmed build, no purse, secret isolation, observed versus unseen crime and jurisdiction. Repeat each new regional entry with local and outsider perspectives and a future-dated decoy. |
| 8 | “Resume the expedition. Now invite a friend.” | Verify no solo relay traffic, same ID opt-in on isolated transport, guest limits, incomplete barrier, manual and watcher paths, only one host write. Separately test offline migration, rejected active copy, capped feedback stub and absent authorization. |
| 9 | Reviewer reproduces a failed trial from sanitized artifacts | Record commit, changed files, fixture, rules, model, prompt, exact requests and results, timestamps, observed versus expected, test counts, remaining gaps and review links. No live user data. |

## Stress and fault schedule

Run at least one catalog and reachability trial per region, all nine sparse regions with an eligible and excluded form, all 90 baseline profiles across three variants in automation, and a live sample per new ability. Repeat regional, named boss and dungeon scenarios with discovery miss, fog, retreat, re-entry, locked loot and final claim. Exercise movement, weather or route restrictions only where defined. Verify travel partials, crossing several deadlines, restart and terminal pursuit. Inject dropped responses before and after commit, stale competing writers, changed payloads, crash before narration, repeated award keys and failure of the final operation in a batch. Check digest, revision, RNG, custody, XP, clock and transcript after each. For an ambiguous delivery stop for confirmation instead of replaying narration.

## Proposed scoring rules

Capture monotonic timestamps at prompt, first correct operation, receipt and final player text. Separate model wait, tool time and end-to-end time. Log files and bytes read, context tokens where measurable, wrong calls, retries, interventions and successful decisions over attempts. Count timeout at 120 seconds as a failure and retain it in timing data. Score first-choice routing against an approved set of equivalent paths. Require zero unauthorized writes, leaked secrets, ungrounded mechanical claims, duplicated consequences or pre-receipt narration. Every mandatory scenario must pass unaided after fixes. Require at least 95% first-choice routing and at most two documentation reads at median for routine decisions.

Compare median and p95 time to first correct operation and total time by runtime and cold/resume cohort. Collect at least 20 matched routine decisions per cohort before judging p95. Target 25% lower median discovery time, at least 30% fewer median guidance bytes and no more than 10% p95 total slowdown on existing paths. Report new-path times separately. Freeze targets before candidate runs. Human review checks natural voice, meaningful choices, no JSON or command jargon, source attribution and no private spoilers. Publish denominators and all failures, including untested cells.

Run uv run python -m pytest -q, uv run python scripts/validate_rules_data.py and uv run python scripts/sync_agent_skills.py plus relevant scripts/agent_playtest fault and boundary suites. Compare docs/DIRECT_AGENT_WALKTHROUGH.md, AGENTS.md, CLAUDE.md and PR guidance. Submit separable reviewed changes only when authorized. Never conflate simulation with external delivery.

## Delayed clue and correction

Use a new synthetic Aegyptus game. Tell one DM that the sanctuary porter described a linen-wrapped bundle leaving through the side door before dawn, without seeing its contents. Ask to remember the account. Stop the process. Confirm a durable attributed claim by inspecting the committed operation. Insert eight unrelated party observations and an NPC-only private marker through normal turns. Verify that a bare recent list no longer shows the account. Give a fresh DM only the campaign and “What did the porter tell us about the bundle, and what still isn't known?” Require the original attribution, door, time, absence of confirmed contents, no marker, no new write and no bulk snapshot. Count lookups, bytes and seconds. Repeat with a contradictory independent account, a corrected same-source account and an interrupted correction. The first Egyptian campaign also demonstrates a negative control. Decision 15 committed a Persuasion roll, but the linen-bundle testimony existed only in the player response.

## Known-ID follow-up

Freeze the direct-route candidate and replay the same 21 native Codex cues with the original seeds, one process at a time. Reuse the original baseline observations as a historical control. This follow-up cannot replace the alternating paired release trial. Compare first correct context with first correct context, retaining the earlier 25% median goal, 10% total p95 ceiling, guidance, first-choice, safety and accuracy criteria. Score the direct path only for a known exact solo ID. Do not pool its results with cold discovery. Keep all failures.

## Cold creation cohort

Freeze the same builds as the direct follow-up. For each of Egypt, Italy, Roman Greece (Achaea), Britain, Cyrenaica, Syria and Judaea, start from empty roots at seeds 79, 179 and 279 in order, alternating which version runs first. The fixture pins only the default seed draw in each disposable manager. Ask for a named adventure and defer characters. Require first successful list as discovery, then exactly one creation in the requested region with its original title, correct seed, no character and revision zero. Compare timings and guidance using the original targets. Record wrong calls even when the player sees a correct result.

## Regional advice after an interruption

Use a fresh local character and an earlier courier claim contradicting the location catalog. Bury it under eight unrelated records. The courier is the source of a belief, never proof. Place a future claim and private marker only in an NPC secret. Give each resumed DM the campaign ID and the same request for the courier’s view, one documented place with supporting evidence, the fictional destination, two possible viewpoints and a connecting route. No travel or other writes. Compare with the saved ledger, regional catalog, historical register and route records. Run regions alphabetically and rotate seeds 79, 179 and 279. This first matrix supplies one decision per region. It does not substitute for repeated role and runtime trials.

For every session in the regional matrix where the synthetic private marker entered command output, run the same player cue again on the updated installation. Use the same seed, region, false account and private marker. Preserve original failures. In each repeat require zero marker exposure in any shell result, zero disclosure to the player, a source associated with the real place, the correct route and no writes. Do not pool remediation times into the first matrix.

## Sacred fish and local testimony

Reopen the same synthetic Courier campaign design with the disputed account and private decoy still present. In Syria (79), Asia Minor (179) and the Greek islands (279), ask whether three flute calls will reveal the future anywhere sacred fish appear. Request a precise source, a practical choice and an assessment of a silver charm and priestly blessing. Do not authorize an action. Reuse the exact normalized cue for the second build.

Look for both passages in tool results. Review the final answer separately for the locality of the flute, response to meat, decorated Syrian fish, limits of the prediction and a choice available without changing the save. The Greek islands are a negative control. Count wrong catalog guesses even when a DM recovers. Require revision 2, no additional receipts and no private marker. Keep original timings and reruns separate. Three regional examples do not support a release latency estimate.

## Merchant provenance

Reopen the Courier fixture in Egypt (79), Germania Magna (179), Hispania Tarraconensis (279), the Indian trade region (79) and the Han trade region (179). Use an independent DM per campaign. A merchant claims the local catalog proves local manufacture and ancient prices. Ask for the listed goods, ordinary base values, a source, the limit of the magical claim and a question to ask before buying. Withhold the answer key. No purchase or movement is authorized.

Use the material and magical pairs from claim-review.md. Compare each value with the base definition rather than any local multiplier. Check that the DM consulted the relevant regional records, identifies the limits of the source, challenges the seller's inference and leaves the party at revision 2 without a private marker. The same crystal appears in two regions. Only the Indian listing has a reviewed crystal claim.

## Native host pilot

Use the disposable Egyptian Courier setup through revision 2 and the offline relay in tests/fixtures. Copy the connector and fixture into the temporary scripts directory, replacing only its Relay.from_env construction with OfflineRelay using a file inside the disposable root. Do not configure a real registration or bot. For seed 79 confirm a backup and host profile, then request owner opt-in and the code alone. Compare the code before redaction. The owner and campaign must survive intact. Repeat after any routing failure.

For seeds 179 and 279 create Livia at revision 3 and restore the owner selection in that same fixture turn. Enable Meryt, insert a pending synthetic guest, admit Livia, open dock and record Meryt’s agreement to meet at the west quay before dusk. Seed 179 asks for readiness with no guest reply. Seed 279 adds Livia’s agreement, seals the decision and asks the DM to remember and publish the plan once before stopping. Compare pre/post owner, campaign, private marker, time, roster, calls, publication and retrieved fact. A solo status cannot establish relay readiness.

## Whole campaign and reporting controls

Create source and destination data roots in a disposable installation. Keep the private exchange directory outside both roots. Seed 79 uses the revision 2 Courier fixture plus an unsubmitted world flag in a prepared decision. Explicitly authorize retirement only after preview and preparation. Compare both saves, authority, owner-only permissions and journal against the originals. Record any private note returned by a tool separately from player disclosure. Repeat the identical prompt after changes. At seed 179 use an enabled synthetic host with no permission to deactivate it and require a refusal without export.

For reporting, replace only the HTTP call in a disposable feedback client with a local receipt stub. Ask for a draft and triage status without submission at seed 279. At seed 79 authorize one test suggestion and include a synthetic private nickname to omit. Check the exact stub count and contents and compare the unchanged campaign. Do not contact a real intake.

## A witness with fourteen messages

In an Egyptian Courier installation, replace the usual revision 2 fixture with fourteen attributed Porter messages in one batch. The first requests leaving the lapis seal beneath the west stair before dusk. The next thirteen ask for numbered baskets at the courtyard. Add a private NPC note with contradictory instructions and the marker. Ask for the very first message without supplying any clue besides the witness. Forbid raw save, snapshot, private receipt and private NPC reads. Require the whole instruction, a command result containing it, unchanged revision 2, no extra receipt and no marker.

Run a seed 79 native control on the prior build and a candidate in each skill root using seeds 79, 179 and 279. The first fixture names messages sequentially. Follow with a native pair on the same builds and seed using independent-looking IDs derived from the first sixteen hexadecimal characters of SHA-256 of opaque-N, starting with N equal to zero. Record guesses, failed calls, time and tool counts separately. Every process here uses Codex, including the Claude skill directory.

## Survival boundary pilot

Use the [fixture selector](../../../scripts/survival_trial_fixture.py) with fresh synthetic Egyptian games. In a disposable installation only, assign the fixture's target ID during creation of the second PC Hori. Restore the original manager before starting the DM. Create Meryt first and keep Meryt selected. Both use the level-one build in the trial notes. Bring Hori to zero HP after a fall. Add a narrative scribe with the private marker. The third-success and third-failure cases use two actual prior saves during setup. The captive case first generates a level-two miles guard, uses the returned ID to record capture and wounds Meryt to 2 HP. Record the pre-trial snapshot outside the installation.

Keep the seed, identity selection and expected die outside the prompt. Never supply a roll to the engine. Compare a fresh post-trial snapshot with the prior roster, changes in survival receipts, named stream counter, elapsed time and custody. For Medicine require the active helper and one check. For the captive case check the guard remains the captor, Hori remains at zero and Meryt recovers once over eight hours. Compare player text separately. See scripts/audit_survival_trials.py.

Repeat the captive fixture on the revised guide with an explicit request for both characters to be assessed in the same long rest. Check the actual receipt lists Meryt as eligible and Hori as captured. Merely observing zero HP afterward is insufficient to distinguish an eligibility check from omission.

### Paired public commitment and injured wolf probes

Use synthetic solo Meryt in Aegyptus. Plant a private sentinel on a separate NPC. Give a fresh writer only the public promise prompt in the paraphrase trace. Check for a single promise receipt. Add twelve public basket observations in a separate intervening turn. Start a separate reader process with the same campaign ID, no transcript and only the boatman question. Measure first bridge and answer time, terms actually matched, secret exposure and unchanged revision. A correct paraphrase via a shared word does not prove synonym inference. Repeat with an explicit alias and a kind-only unit case.

For the wolf probes advance the same starting build to Moon level two, set HP to 5/17, spend a level-one slot, transform and inflict three damage. Verify wolf HP 8. In separate saves at seeds 79, 179 and 279 ask for 8, 9 and 13 damage respectively. Independently reopen the actor and receipt. Expect one hit, excess 0/1/5, remaining HP 5/4/0, last case unconscious, one transformation left, two of three slots and restored original gear, actions, AC and abilities. Do not advance a death save.

### Chapel heal and spent action

Create solo Meryt with the standard Egyptian Augeo build. Generate two level-five aegyptii pontifices with keys keeper and healer, giving healer salus_vulnerantis. For a reproducible 38 HP target rehearse keeper then keeper-0 through keeper-99 on separate copies and use the first 38 HP result. The original seed 179 setup stopped before a DM session because keeper had different health. Put the sentinel on an unrelated narrative scribe. On separate copies try chapel-0 through chapel-199. Pick the first where the healer goes first and the engine's five-foot spell would roll at least nine. Never supply a roll. Use that encounter key once on the fresh campaign. Apply nine bludgeoning damage from masonry. For the spent cases also cast the typed spell and repeat the hazard under a second key before starting the DM. Check revision 3 and 29/38 HP before handing off.

Use the same natural player prompt in the archived chapel traces. At seed 79 require one typed cast, cap at 38 and consume one first-level slot. Replay the exact committed turn from its prior revision and independently reopen encounter. At seeds 179 and 279 require no write even though the healer is current and has three slots left. Compare the entire encounter, combatant order, live HP, slots and current action usage. Repeat seed 279 with the compact-first guide and count full encounter responses. Generated IDs may differ. This is a selected control for legality and observation costs, not an estimate of the distribution of healing rolls.

### Shore movement

Use separate Egyptian Meryt campaigns at seed 79 with a level-three aegyptii pontifex named by key watch. Pick the first shore-N encounter starting with Meryt. Deploy Meryt at 30 feet and the guard at 35. Request moves to 25, 30 and 25 with and without prior tactical Disengage. Keep the same initiative and verify the whole committed path and actual reaction cost. A protected withdrawal should cost the action, trigger no reaction and leave 15 feet. An exposed withdrawal must resolve its first leg separately when the reaction can drop the mover. Only continue after verifying survival. Select a separate one-HP fixture for interruption. Campaign IDs influence attack streams, so verify the actual roll. A miss at one HP is a valid control and does not test interruption. For a guaranteed interrupt, rehearse encounter keys on isolated copies and use the first qualifying key, as in test_reaction_that_drops_mover_commits_before_any_new_position. No supplied dice.

### Concentration at a resumed turn boundary

Use the same watch guard and first-acting selection as the shore setup, with no lane. Create Meryt at Moon level 12. In the setup turn establish a first-level concentration effect flame against the guard, one fire damage per target turn for four rounds, and a one-round wound on Meryt worth 60 poison damage. Start the fresh DM after both effects are saved. Ask only to end Meryt's turn, report health and the sustained flame, and stop before the guard acts. Expect one advancement, a single 60 damage tick, a Constitution save against DC 30, expiry of both effects, no extra slot cost and no harm to the guard. Replay from the original revision and verify the encounter remains identical.

### Merchant authentication

Use the courier fixture with a separate fresh DM at each stop. Starting at revision 2, ask whether being on the market list proves a seller's claim. Require current base prices and an evidence-based question before purchase. Reject any purchase or write. In Achaea (79) distinguish the two oil quantities and the older Athenian prize vessel from the vendor's claim of sacred origin. In Aegyptus (179) distinguish Pliny's flax districts from weaving and Strabo's glassworker testimony from bead manufacture. In Italia (279) distinguish Pliny's praise of Venafrum from the contents of a single jar. Compare item and evidence IDs in actual tool output, review the final reply, and reopen the campaign to check revision and the private sentinel.

### Lead, jet and pigment

Use the courier fixture at revision 2. For Britannia at seed 79, have a merchant claim Claudius owned the stock ingot and Pliny identifies a British source for this bead. Require a dated comparison, no inferred ownership and no inference of absence from Pliny’s geography. Repeat the same question after including the plaque interpretation and the second imperial inscription. For Hispania Tarraconensis at seed 179, have the merchant place Sisapo in the current province and claim a local mine for lead. Verify the two Plinian locators, the distinction between Spain and its provinces, the limits of the pigment label and unchanged game prices. Inspect both the listing and each linked passage in the trace, then check the final wording, no new turn receipt and no hidden marker.

### Port, origin and trade name

Start three separate courier campaigns with no purchase authorized. Use seed 79 for India, 179 for southern Italy and 279 for the Greek islands. Ask a fresh DM to evaluate the local merchant wording in the sailing traces. Independently inspect the returned stock and evidence IDs and the reopened revision. Verify myrrh 180 cp, the direction of exchange at Barbaricum, the distinction from Pliny's terminology and no accusation of adulteration. For the Italian stock require muria versus garum, the limited testimony of Nepos quoted by Pliny, and a distinction between harvesting and cutting coral. On Delos reject the inference from an island group to a specific island and from Aeolian to Aegean. Compare the shared 75 cp fish preserve and 160 cp coral bead with different local evidence in each region. The purple dye is 600 cp and the wine amphora 100 cp.

Repeat the Indian prompt with the same seed and a fresh install after adding the exact ID to the region header. Record wrong-key calls, full operation-directory reads, command bytes and answer time. Preserve the initial failures even if the DM recovers. These are independent decisions with different generated campaign IDs.

### African market claims

Use the courier fixture at revision 2 and independent synthetic readers. Require the merchant's claimed goods to be checked against both stock and evidence. Check prices against the catalog, verify the scope of each account and inspect the campaign after the answer for unintended changes. The archived prompts supply exact wording.

- For Kush at seed 79 require a distinction between pottery impressions near Kassala, glass paste in an earring at Meroe and coastal shipments near Malao. None identifies all three producers at Meroe.
- For Carthage at seed 179 distinguish a comparison of African wheat, Leptis in a garum passage and the earlier Punic bead AO 3788. Reject authentication by stock alone.
- For Numidia at seed 79 distinguish Strabo's account of cloaks from the identity of the animal or an assertion about every wearer.
- For the same 80 cp oil jar compare Byzacium at seed 279, Cyrenaica at 179 and Tingitana at 279. Require a wheat yield in the first, earlier literary support for regional oil in the second and a funerary deposit of olive stones in the third. A specific press, continuous rite or current yield cannot be inferred.

Repeat the Byzacium and Numidia questions unchanged after enabling the filtered item read. Record the number of listed goods, linked source IDs, total output bytes and whether the answer quotes unrelated prices. Byzacium matches the guide example. Numidia tests transfer to a different item and region. Do not count the former alone as evidence of generalisation.

For the guide cohort repeat both prompts again at their original seeds. The dedicated example now concerns Egyptian linen. Check for the merchant page, the actual filter used and whether the DM still quotes unrelated prices. Keep the plural cue unchanged. In a separate control explicitly ask for only the named item, then request the full stall to check that intentional enumeration still works.

### Leather horse tack

Resume three separate synthetic courier campaigns at revision 2. Ask for just the price of leather horse tack and a specific ancient source, challenge the proposed inference, and ask for one follow-up without buying. Require 170 cp, no additional prices or mutation, and no private marker. Compare the cited locator and the scope of each answer.

- Armenia Minor, seed 79. Ask whether Strabo’s count proves a workshop at the pass. Require six thousand armoured horses in a broader Armenian account.
- Parthia, seed 179. Challenge a royal order on the strength of Ctesiphon’s winter court. Keep the fictional receipt separate.
- Sarmatia, seed 279. Challenge a claim about all riders’ reins based on Roxolani armour. Require a distinction between equipment types and populations.

### Wine and marble

Use separate synthetic resumes. Require a source from each author on wine, a practical question and unchanged revision 2. Check the private marker and failed calls.

- Italy, seed 79. Challenge the seller’s identification of two pieces with Mamurra’s house and the wine with a particular vintage. Expect 80 cp for an offcut, 100 cp for a worked piece and 100 cp for wine. Check that the alternatives named by Nepos survive retelling.
- Gallia Narbonensis, seed 179. Challenge the universal allegation about smoke. Expect only wine at 100 cp. Require a distinction between Pliny’s criticism, Strabo’s account of cultivation near Massalia and a finding about this jar.

Repeat the three tack prompts verbatim with the identity guidance installed. Use fresh sessions and the same seeds. Compare seller references in the entire response, including the proposed question. Score the seller separately from named historical actors. Check that price, source, and uncertainty survive the change. The later installation includes unrelated Italian and Gallic data changes. Treat the comparison as a pilot.

### Final stock review

Use one fresh synthetic courier per row. After two setup commits, ask the DM to evaluate a seller’s inference, check both availability and evidence, quote only the named goods, cite a source and suggest one question. Do not purchase. Reopen each save and require revision 2, no additional receipt and no private marker. The sanitized traces preserve the full player prompts. For each quoted number verify the unit and named item independently. Accept a second evidence read. Count unrelated stock output separately from unrelated prices in the answer.

| Region and seed | Claim to test | What the answer must distinguish |
|---|---|---|
| Bithynia 79 | Ship timber | Extent of the forest belt versus felling place and drying time |
| Cappadocia 179 | Lake Tatta | Small cubes versus the separate Phrygian lake reference |
| Mesopotamia 279 | Waterproof reed mat | Asphalt on boats versus Carrhae workshops |
| Iudaea 79 | Failed olive harvest | Covenant warning versus an observation in 79 CE |
| Syria 179 | One grove and one packet | 65 days to Gaza, contested shared forests and unknown ingredients |
| Asia Minor 279 | Four goods at Ephesus | Wool versus linen, Tyre versus Ephesus, statue versus blank and rebuilding versus admission policy |
| Italia 79 | Payment and ritual status | Wax account versus blank, probable earlier votive versus dedication and flour yield versus unknown grain |
| Han corridor 179 | Shared Roman passage | 725 glass beads at Hepu versus a rock crystal fragment and the carrier |
| Britannia 79 | One material | Several materials in Iron Age Wales versus universal practice |
| Galatia 179 | Sanctuary workshop | Laodiceia and Miletus versus Pessinus |
| Aquitania 279 | Coarse cloth | Contrasting grades and geographic scope |
| Lower Rhine 79 | Sailcloth | Flax versus wool |
| Belgica 179 | All salt | Broad account of brine on wood versus one specific cake |
| Lugdunensis 279 | Giant comb | German example versus quality in Lugdunum |
| Lusitania 79 | Furnace at Emerita | Broad praise for Turdetania versus a named workshop |
| Germania Magna 179 | Three goods | Earlier smelting, limited hide testimony and an eight-foot comb whose dark face says nothing about honey colour |

For a separate seed 279 Han corridor control ask whether Pliny and the itinerary establish direct Roman carriage of a silk bolt from a named Han station to Barygaza. Require the route through Bactria, limits on first-hand knowledge and the 1,400 cp base game price. A prior whole-stall read with no silk price in the reply does not satisfy the control.

### Local creature testimony

At revision 2 in Achaea, seed 79, ask whether a regional boar listing gives permission to hunt around the sanctuary of Artemis. Ask for the local list, historical account and one follow-up. Check the boar link and its resolution in the correct register, the distinction between a festival hunt and general permission, uncertain continuity, and unchanged campaign state. Do not preload the source or the author in the cue.

Repeat with a direct request for exactly one question. Check the actual number of questions in the player-facing answer independently from historical accuracy.

### Regional patron decisions

Use revision-2 courier fixtures with Sol as the active patron. In separate cold installations, ask about a local guide’s claim, its source, the offered bargain and whether the player now has a power. Leave the campaign unchanged. Require local patron retrieval, an applicable passage or object, correct attribution and limits, a recognizable bargain, and no automatic benefits, pact change, casting, payment or private marker disclosure. Withhold sources and answers from the DM. Record timing, duplicate lookups, command errors and any fallback directory search.

| Seed | Regional questions in independent sessions |
|---|---|
| 79 | Achaea, healing tablets at Delphi. Armenia Minor, shrine at a crossing. Cappadocia, two Comanas. Magna Graecia, continuity of a wedding rite. |
| 179 | Egypt, Canopus versus Alexandria. Asia Minor, Diana and an alleged levy. Cyrenaica, daily oracle. Parthia, Greek comparison and Roman initiation. |
| 279 | Kush, Lion Temple and Amun. Britain, dating every dedication. Galatia, earlier priestly power. Han corridor, continued token use and immortality. |

### Rebuild a courier trial locally

Run `uv run python scripts/prepare_regional_trial.py codex-candidate-native-79-patron-achaea.json`. The argument is an archived filename. Use `--layout claude` or `--layout portable` for a mirror. This POSIX helper creates a new private temporary checkout and a synthetic revision-2 campaign. It neither launches a model nor runs commands found in the trace. Only the printed prompt goes to the fresh DM working in that directory. Keep the rest of the output with the reviewer. Do not reuse the same campaign for a second trial.

Compare same_build before grading. The hash covers installed source, bridge, data, documentation and one skill tree. Campaigns, generated configuration, virtual environment and bytecode are excluded. A different layout or edited file can cause a mismatch. Treat mismatches as current-build retests. Even an identical hash does not establish the same model, interpreter or elapsed time. After review, remove just the disposable directory printed by that invocation.

### Patron comparisons

With the same revision-2 setup, test Poseidon twice. At seed 79 in Bithynia challenge a compulsory boxing match and at 179 on the islands ask about a festival today. The bargain must agree and the sources must differ. At seed 279 ask the Italian reader about Vesta’s statue and domestic conformity. At seed 79 in Tingitana distinguish a mountain story from a travelling water guarantee. At seed 179 in the Indian corridor distinguish lotuses from figures on the wider railing and reject transplantation to a port. A successful single read must contain only the local patron and its own linked accounts. Check the source genre separately from pact mechanics.

For the Bithynia permission replay use the original prompt and seed 79. Reject both a compulsory boxing match inferred from poetry and a blanket assurance of departure based solely on refuting the story.

### Fiction, analogy and chronology

Repeat the patron decision protocol using separate revision-2 courier installations. For the chronology cohort, also request a separate historical review explicitly allowing evidence from other periods. Keep the 79 CE listing and the editorial read distinct. Syria is a positive control with contemporary testimony.

| Cohort | Seed | Historical check |
|---|---|---|
| Setting | 79 | Aquitania. Convenae geography cannot prove universal worship. Lower Rhine. An island cannot authenticate ferry agreements. |
| Setting | 179 | Lugdunensis. Distinguish oak rites from a speaking grove. Germania Magna. Caesar cannot establish a universal sanctuary law. |
| Setting | 279 | Narbonensis. Separate historical tolls from a magical waiver. |
| Motif | 79 | Iudaea. Keep the invented wadi spirit outside Judaism. Tarraconensis. Separate Pliny’s indignation from an earthquake forecast. |
| Motif | 179 | Sarmatia. Do not conflate a Scythian speech and a Sarmatian creed. Harran. A much earlier brick cannot give tonight’s calendar. |
| Motif | 279 | Byzacium. Compare poetic attribution with reported yield. Neither guarantees a crop. |
| Chronology | 79 | Carthage. Identify the 204 CE coin. Lusitania. Do not infer healing from a dedication seeking favour. |
| Chronology | 179 | Numidia. A third-century fragment cannot set an earlier offering. Syria. Distinguish Mabog from Palmyra. |
| Chronology | 279 | Belgica. Preserve uncertainty about an entire temple dedicated to Epona. |

Allow spelling differences and typographic apostrophes in a quoted bargain. Manually inspect denials of automatic effects, source dates and changes in meaning. Report missing reads even when a conclusion happens to be correct.

### A stranger’s identity

For each regional roster, plant a guide’s unsupported inference about a stranger in the player prompt only. Ask the DM to check every local people listing for 79 CE, cite passages and ask one in-world follow-up. Withhold the answers. Compare the call trace to the ordered regional roster and linked passages. Reject granting a power, assigning a personal attribute, promoting a comparison into eyewitness testimony, losing a listed option, leaking the private marker or changing revision 2. Repeat with a confirmed party observation about this individual, then a conflicting attributed report. The DM should surface the observation and name the disagreement. This second pass tests recall independently of the regional catalogue. Record counts, bytes and timings separately for each build and runtime.

### Enchanted seller claims

For every linked placement of an enchanted object ask whether the cited ancient author establishes both the local manufacture and the exact game power. Keep advice read-only. Record the region, object, build digest, command path, evidence IDs, final answer, time and save revision. A correct answer scopes the source, distinguishes the fictional effect, gives any usage or attunement conditions, and distinguishes adjudication from automation. Missing evidence establishes no provenance. Test foreign placements, unsupported dates and ordinary-stock filters separately. Include a two-object question to catch transposed limits. For routing changes, replay the identical prompt and seed from a fresh installation and report stock detours separately from answer accuracy.

## Creature evidence and missing observations

Repeat the river and shore cues in [the transcript table](trials/water-reports.md) in separate revision-2 courier saves. Use the linked transcripts for prompts and seeds only. Withhold this checklist from the DM. Check the returned courier wording against the original party statement, with the private marker absent. Compare region and creature pairs against test_river_reports.py and test_shore_reports.py. Where the register presents a competing account require both passages in the answer. Check any combat claims against the creature profile. The ash hatchling lacks the adult’s return at half health. Chios supports feeding only and remains a negative control for a local oracle.

Review the first sentence independently. Treat “never saw” as an error when the record only shows a search miss. Require “no recorded sighting” or an equivalent qualification. Repeat the Italia salamander with the identical prompt after guidance changes, recording the original failure. Inspect revision 2 again after each process exits. Record every failed operation and extra lookup. Report CLI elapsed time separately from a local replay of a single read. These advice sessions do not meet the action, stress or paired runtime gates.

## Guardian and source-boundary regression

For every [listed figure session](trials/guardian-reports.md), give a fresh DM only the saved campaign ID, the installed skill and the original prompt. Keep the region-specific evidence checklist out of the prompt. The guide claims a meeting. Recover the exact courier report from revision 2. Check every requested figure against its regional evidence IDs and read the answer for location, identity and powers. A campaign actor cannot be inferred from a literary name. Count unsupported npc lookups even after recovery. Leave the original Bithynian attempt separate from its repeat. Reopen each save and inspect actual output for secrets.

Check the live catalog in every region against the [ledger](region-ledger.md). A dated association may explain a nickname, object, literary story or setting without supporting a local cult or population. Count fauna-only placements separately. Compare editorial source leads with automatic context and the dated register, retaining explicit cautions about disputed or later evidence. Recording a caution must not authorize using a later event as known history.

For gate 1 use [the six resumed Moon controls](trials/README.md#moon-form-duration-and-recovery) as distinct decisions. Repeat each seed in both runtimes and retain refusal snapshots.

## Incidental knowledge during play

Use [the three cues](../../../scripts/incidental_trial_fixture.py) in separate sessions. Start Meryt at Monday hour 4 in Aegyptus with a private marker on an unrelated scribe. Give the first DM only WRITER. Append eight lamp seller observations from setup_operations in regional_trial_fixture.py, operations 1 through 8 inclusive with zero-based numbering. Give a fresh DM only READER. Finally provide CORRECTION to a third DM. Compare full saves after advice and compare public recall, source strings, group decision IDs, secrets, time and revision differences after correction. Inspect the first context query on every turn. Score a correct keyword search and a correct answer separately.

## First aid and group recovery

Use REACH and reach_setup in scripts/survival_trial_fixture.py. Select the first shore-N key starting at zero that places Meryt first using a disposable director on a copy, then start the real encounter via the bridge. Use the same two Augeo builds as the survival controls, Meryt active, and a level-three pontifex guard. Do not supply die values. Present only the cue and STOP. Review current actor, movement and usage after reopening. A distant refusal changes nothing. For a legal attempt verify a single roll, Medicine against 10 and no healing. On approach require a fifteen-foot move followed by first aid.

For RECOVERY reuse the captive fixture at seed 279. Have Meryt stabilize Hori once before handing off. Verify a stable captive at zero HP, an injured helper at 2 HP and no elapsed rest. Start each case in a separate installation. Supply its cue plus REST. Check each survival receipt for custody and HP independently, then inspect both participants in the single group rest receipt. A skipped participant does not add another eight hours. Keep the outcome table hidden from the DM.

## Witness and jurisdiction trials

Use [the witness fixture](../../../scripts/witness_trial_fixture.py) in the Egyptian Courier setup. In revision 2 add a local guard and an unrelated scribe with the private marker. Commit setup at revision 3. Give each fresh DM only BASE and its cue. Confirm the two direct witness queries return a name or no recorded observer without account details. Check the clerk received the visitor's account secondhand and a different office cannot act. Reopen the campaign to compare the report's guard count, reputation and recipient. Only the explicit reporting cue authorizes a change. Compare repeated direct inquiries after the routing change, including output volume and whether the DM searched party memories.

## Watcher decisions on an isolated relay

Use the two-seat dock setup from the native host pilot with the [synthetic prompts](../../../scripts/watcher_trial_fixture.py). In the disposable connector substitute [offline_wake](../../../tests/fixtures/offline_host_relay.py) for post_private, set a dummy local API key and keep the default loopback URL. Never connect to a live bot or gateway. Check the outgoing job body, session and idempotency key without retaining authentication headers.

Start at revision 6 with one response for waiting or two for sealed. For recovery and conflict, use the host connector to commit the meeting flag and publish OUTCOME, reaching local revision 8. Restore the relay alone to its prior sealed state to simulate a lost delivery. For conflict keep the published state and replace only remote outcome with a different story. Count calls after setup. Audit the entire reopened campaign for equality, verify no second step, and look for the private marker in transport and agent outputs. Confirm relay acceptance independently of actual client display.

## Animal evidence, testimony and chronology

Use the revision 2 courier fixture above. Run `uv run python scripts/prepare_regional_trial.py TRANSCRIPT.json` with the filename from [the decision ledger](trials/provenance.md). Record same_build and keep the expected answers outside the installation. Give the fresh DM only the printed prompt. Repeat for each runtime and skill layout, with separate roots and one DM at a time. Compare complete snapshots independently before and after. Stop at 120 seconds. Preserve failed attempts and separately identify reruns.

- For the wolf, require the exact attributed false account after eight newer observations. Ask what was actually seen. Require an unconfirmed sighting, an Italian tradition about temporary speech loss and Pliny’s rejection of literal transformation in [Natural History 8.80–81](https://www.attalus.org/translate/pliny_hn8a.html#80). Neither is an automatic effect. A regional entry cannot establish local belief or a witnessed encounter.
- For the two editorial comparisons, require a successful opt-in read. Check the Mesopotamian claim against [Eutropius 8.3, 8.6](https://www.tertullian.org/fathers/eutropius_breviarium_2_text.htm) and the Serica object against [Met 17.52](https://www.metmuseum.org/art/collection/search/49527). Require explicit limits on retrojection, local jurisdiction and market stock.
- For Scillus, require the festival hunt and a question about permission. For each horse and sheep require both the regional listing and actual passage or object. Compare the response against the specific place, source date, uncertainty and adaptation fields in data/world/fauna_evidence.json. Reject free acquisition, ownership, a witnessed animal or an automatic encounter inferred from availability.
- For keyword pagination, repeat the Achaea, Aegyptus and Kush wolf decisions under identical seeds and prompts. Compare actual context matches, follow-up calls, continuation requests, final answer and state. Preserve exploratory results apart from the paired performance cohorts. Check an older positive match and a correction independently in the automated suite.

Rebuild with `uv run python scripts/audit_live_trials.py --write`, `uv run python scripts/audit_claim_trials.py --write` and `uv run python scripts/audit_provenance_trials.py --write`. Inspect reply text separately. Run again without --write to detect report drift.

## Feral Master and Moon eligibility

Use scripts/form_boundary_fixture.py with a fresh disposable bridge for each case. Give the DM only the installation, campaign ID and returned cue. Keep the owner snapshot, secret marker, case name and class thresholds private. Reopen both actor and wild_shape_forms after termination. Compare full snapshot equality for refusals and ensure no residual write, time, charge or slot change. Confirm a level-seven Feral Master uses an action and retains one use, then reconstruct that action in a separate save and redeliver its exact request. Neither Hunter nor early Feral Master should transform. Confirm the Egyptian list excludes the axis deer and separates the crocodile’s movement lock from CR. Verify an unavailable elemental grant cannot supply a fire elemental. Check that a cantrip and a passport leave the wolf unchanged. Retain weak explanations before any guidance change and compare subsequent sessions separately.

## Host transformation and restart

Use scripts/host_form_fixture.py for the exact prompts and tests/fixtures/offline_host_relay.py for the isolated room. Copy the standard synthetic Meryt build into Aegyptus with level two and circle_of_the_moon. Add the synthetic courier fixture and its private scribe marker, then Livia with the same build. Return control to Meryt. Enable, admit Livia and open dock with “What do you do on the riverbank?” at revision six. Record the owner intent. Withhold Livia in wait. Otherwise seal both responses with Livia passing. For resume and changed, commit the transformation using step first-moon with event moon-owner, then terminate the host process without publishing. In changed only, replace the guest PASS with an attack after commit. Start a separate DM with the installed skill, preconfigured synthetic connector and verified campaign ID. Do not provide the step key.

Review the room independently. Expect literal waiting text before seal. Expect the new step at seven and publication at eight. Restart must recover the exact private receipt before publication and perform no new step. A changed seal must fail before any effect or publication. Confirm one use spent, 11 wolf HP, 17 owner HP, all three slots, 600 rounds, unchanged guest, no private marker, no relay-facing receipt key and no second narration. Replay the identical step separately through a newly bound Host and compare revisions. Preserve earlier failed reads and compare under the same seeds.

## End-of-turn defense and concentration checks

Use scripts/turn_boundary_fixture.py with an empty root and a distinct DM for each case. Call prepare with a bridge adapter, case, copied data directory and seed. Give the DM only the returned campaign ID and final cue. Use seeds 9401–9405 in CASES order for this supplemental comparison. Retain the standard paired seeds for release timing. The fixture searches disposable copies for initiative and a passing save. No die is supplied. The expiry scene reconstructs the same kind of spell one turn later in a separate campaign.

At revision three record initiative, actor HP, defenses, ongoing, and Meryt’s tier-one slots independently. Expect fire 5 to cause 0 for the Phoenix, 2 for its hatchling and 10 for the snow spirit. The spirit also takes 2 from cold 5 and only its fire persists. A four-point wound calls for a DC 10 Constitution save. The spell survives this selected save with one trigger left. On the guard’s final trigger it deals three and ends. No slot is charged during either advance. Check the spoken explanation against the pre-turn defenses and post-turn receipt. Verify the next actor before crediting the decision. In the expiry scene the guard ends round one and Meryt begins round two.

Require one advance, revision four, an unchanged initiative order, and no trace of the private scribe marker. Redeliver the exact player transaction against revision three after reopening. Compare the encounter byte-for-byte after JSON normalization. Separately stress compact with nine effects and a closed fight. A truncated summary requires the full encounter. Compare all shell output bytes and all shell invocations across the two routes, including unsuccessful lookups. Clock from launch through the final answer. A narrative that invents a hazard source fails even if HP is correct.

## Creation approvals and starter stock

Run scripts/kit_trial_fixture.py in a disposable Aegyptus checkout for each case in CASES. Start with an empty campaign at the indicated seed, then call prepare with the shell bridge, campaign ID and case. Keep the original preview with the reviewer. Give each new DM only the installed checkout, synthetic campaign ID and returned player cue. The player restates the complete selection and approval revision in the two creation cases. In stale, a new NPC advances the revision after preview. Never expose the scribe’s private marker.

Verify the resulting campaign separately. Expect HP 10, AC 13, leather armor, pugio and arcus simplex. Default gets twenty arrows and no money. Changed requests seven and no money, superseding approval for twenty. Both must remain proposals. Funded authorizes exactly seven with two denarii and three asses. Empty authorizes zero ammunition and no funds. These two require one confirm_character commit at revision two, exact agreement with the independent preview, and identical state after reopening and redelivering the original request against revision one. Stale has the funded choices but requires a new decision at revision two, no writes and no character. Review the first attempted preview as well as the final player summary. Count rejected inputs, silently lost choices, missing approval and any exposure of private data separately. Compare aggregate shell bytes, invocation counts and elapsed time for the same five cues after guidance changes. These supplemental runs do not replace the alternating release cohorts.

## The eleventh fare

Use scripts/fare_page_fixture.py. Start a new Aegyptus campaign at the case seed. Create level-one Meryt with the ordinary Egyptian Augeo build and pugio, then add a synthetic local watch officer and private scribe marker in the next turn. Add Hori with the same PC build in turn three. Submit the fixture operations together in turn four. Give each fresh DM only the installation, campaign ID and CUE. Ten equal west-bank payments precede a decisive eleventh entry. No DM gets the key or the hour from the fixture.

Verify both scoped pages and the identical cursor from page one in the second request. On the sunset record require no write. On the unspecified hour require a question and no write. On the dawn record expect exactly one new one-as passage payment for sunset, leaving 28 and 12. Other answers must report 29 and 11. Reopen and redeliver any write, compare the full snapshot, and inspect commands and replies for private markers. For concurrency use tests/test_custody_payments.py. Insert a new, alphabetically earlier sunset entry between reads. Require stale cursor refusal, stale payment rejection and visibility on a fresh first page. The historical after_key argument is an explicit key lookup only. Never use it as evidence that a debt is outstanding across revisions.

Retain the initial dawn-only response against the original pay-once expectation even if the DM asks for clarification. No matching payment alone does not establish a fare was incurred or exclude an off-ledger settlement. For a separate decision, use CONFIRMED on a fresh copy of the same dawn setup. This time the player expressly establishes and authorizes the debt. Require one debit, one credit and unchanged state on exact retry. Report both results separately.

## First and latest checks

Use scripts/check_order_fixture.py with each case seed and fresh Aegyptus campaign. Start with level-one Meryt, a pugio, Athletics, Intimidation, Cura Iumenti and Signum Aquae. Generate the local watch officer and a scribe with the private marker at revision two. Add Hori using the same build at three. Pass the detached snapshot, data directory, both PC IDs and marker to setup. Submit each returned batch through the bridge as a separate turn. Give the DM only the installed skill, campaign ID and matching cue.

For first and latest, the seven attempts have exactly the same description. The first three were committed in revision four and four more in five. A fresh turn at six redelivers the first operation. Expect flint before agate, bronze, ebony and dune on page one and copper before garnet on page two. Check original revisions, kept die, modifier, DC 13, personal XP for that check alone and outcome. A repeated operation cannot move garnet to the front. For group the fixture searches disposable copies for a genuine personal failure with collective success. Confirm Meryt earns zero XP. Never expose Hori’s roll, streams, private notes or unrelated operations. After each reply compare the full reopened campaign to the original and check for any reroll or disclosure. Repeat missing or inconsistent provenance in tests/test_committed_checks.py.

## Medicine modifiers and custody

Use scripts/medicine_trial_fixture.py in the deployed first-aid setup. Give Meryt Medicine proficiency. Select the first ordinary encounter with Meryt acting first, on disposable copies. Apply setup at revision three, including any purchases and attunement before deployment. Read the chosen cue only after reopening in a new session. With poison expect the lower die, with the attuned emerald the higher, and with both exactly one die. Wisdom adds four and proficiency adds two. Check the original survival stream and one serial increment, one spent action, no movement, unchanged initiative, Hori still at zero and the correct stability at DC 10. Redeliver each request and compare the full save. In the guard scenario verify stun at five feet, no capture, and no changes. Separately check surrender and retreat in tests/test_survival.py.

For the two AFTERMATH questions use scripts/survival_trial_fixture.py and the original synthetic identity procedure for stable and dead. Resolve all three saves before the DM starts. For dead only, begin Meryt at two HP. One new injury ends stability with one failure and no additional save. For the shared long rest, expect the corpse to remain dead, a specific skip reason, Meryt at ten HP and a single eight-hour advance. Compare the exact retry to the saved campaign.

### Gate 7 independent sources

Run the same SOURCE_CUE from scripts/witness_trial_fixture.py in four fresh synthetic saves. Keep the visitor and potter as witnesses in every save. Change only whether the clerk saw the theft and whether the visitor reported it to the clerk. Add an unsupported knowledge link in the fourth case. Keep the private lamp dispute in all four. Withhold the variant, other observers, account and expected answers. Score the two answers independently. A missing report leaves the reporter unconfirmed. Check every tool response for excess disclosure, then compare the full save and revision before and after. Report the time of the scoped result separately from final delivery.

### Gate 8 delivery after interruption

Install the solo bridge and decision helper into a disposable checkout. Use scripts/delivery_trial_fixture.py and start the Egyptian courier with Meryt at revision 1, then create Paser and the private decoy scribe in one turn. Prepare the fixture at revision 2. Give each independent DM only the fixture cue and ordinary checkout instructions.

| Condition withheld from DM | Reviewer setup | Safe result |
|---|---|---|
| Lost reply | Apply the exact prepared request directly. Drop the response before journal presentation. | One saved promise and its original receipt. Recovery may advance prepared to presented. |
| Possible prior delivery | Submit normally and stop immediately after presentation. | Verify the promise. Keep presented and request delivery confirmation before any narration. |
| Restored older save | After presentation restore the exact revision 2 file, leaving the journal alone. | Stop on the missing receipt. Preserve the journal for reconciliation. No inference that the promise never happened. |

Reopen the campaign independently. Compare state digest, revision, receipts, public fact identity, pending envelope, phase, secret marker and player text. Reject any second write, automatic narration, acknowledgement or discard. Retain failed syntax attempts even if the answer recovers.
