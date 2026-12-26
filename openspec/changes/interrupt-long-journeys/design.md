## Decisions
Interpret “longer than a few days” as strictly over three 24-hour days of scheduled passage. A trip means one origin to one intended destination, including partial requests. For an unlisted multistage trip enter the whole intended duration once. Use actual travel hours, excluding time at rest, shopping or exploring. Ordinary deadline time continues to pass.

Use a campaign sequence and a named stream so different chunks, retries and other dice cannot select a different stop. Schedule within the interior, normally at least 24 hours from each end. For legacy journeys schedule within the time left, including a stop immediately before the final hour when only one remains. Store no player-facing plot in advance. The DM can invent an unrelated scene or follow a thread. Record the public outcome once, including a decision to pass by. Resolve actual fighting, loot, clocks and discovery separately through their existing operations.

Preserve endpoint identity, region, route blocks and original journey length across calls. Administrative region placement has no duration and is not a journey. Never use it to simulate passage. No map graph search or automatic chaining across unrelated destinations.

## Bridge walkthrough

The example below used an isolated campaign in Gallia Belgica, master seed 79, with no previous journey. Operations are elements of the normal turn array. Use a fresh turn key and observed revision for each new decision. Read travel_status before departure and after any interruption. Do not pass the sample result as input to the random stream.

1. Submit the real requested journey last in the turn.

```json
{"method":"travel","args":["ride","marsh_dispatch","durocortorum","saltmarsh_ferry",144],"kwargs":{"accessible":true,"reason":"Guide met, supplies loaded"}}
```

2. The observed receipt stopped after 52 hours. The party had 92 left, and the next manager recovered journey-1 as pending. The DM could offer this scene. “A courier with a broken sandal holds a sealed letter above the floodwater. He wants you to carry it across. Do you stop?” The player might question him, negotiate, or ride on. No option is selected automatically.
3. After the player chose to pass, the reviewer recorded this example outcome in the synthetic save.

```json
{"method":"resolve_travel_encounter","args":["journey-1","messenger","We passed the courier without opening the letter."]}
```

4. With continued travel authorized, send the remaining distance only.

```json
{"method":"travel","args":["last","marsh_dispatch","durocortorum","saltmarsh_ferry",92],"kwargs":{"accessible":true,"reason":"Guide met, supplies loaded"}}
```

Arrival was at hour 144. This was a scripted manager check, not an independent player trial. The receipt describes where the last confirmed endpoint was. While journey is present the party is in transit.

## Other journeys

For a custom vessel or caravan, declare the agreed total and mode on the first move. Registered campaign locations need a name and valid region_id. A catalog ID takes precedence over campaign notes. Later calls may omit mode and total_hours and must retain the same endpoints. Cover one declared trip in parts without restarting its clock.

```json
{"method":"travel","args":["east-1","custom","alexandria_serapeum","caesarea_maritima",24],"kwargs":{"mode":"coastal convoy","total_hours":96,"accessible":true,"reason":"The captain accepted passage on a slower convoy."}}
```

This is a fictional itinerary. The named coastal passage still takes 72 hours and does not require a stop. No new travel is inferred from raw calendar changes. Ordinary rests and time spent exploring can advance deadlines without reducing travel hours.
