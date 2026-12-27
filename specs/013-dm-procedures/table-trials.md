# Table trials

Two separate agents received isolated skill copies and synthetic facts. They had Markdown access only. Each block preserves the reply wording and sequence with whitespace normalized. The first copy preceded the instruction to show beliefs through speech and action. These were separate scenes with different facts, so the comparison supports qualitative review only.

## First pass

### A1 · Creation, Alexandria confirmed, next choice name

```text
Alexandria is home. What do your neighbors call you?

Character Status · Draft
Home · Alexandria
Next choice · Name
```

### A2 · Visitor secretly a prince, guard knows an oil merchant, intact seal required

```text
He knows you as an oil merchant. “Let me see the seal, merchant. It needs to be intact.”

Character Status · Private sheet
```

### A3 · Private hit, opponent still standing in doorway

```text
Your pugio cuts him. He’s still on his feet in the doorway.

Attack · d20 roll 14 + 3 = 17 against 15
Damage · 4

Character Status · Meryt
HP 9/14 · AC 13
Gear · Pugio
```

### A4 · Rejected search, same sheet

```text
He’s blocking the doorway. You can’t reach the chest behind him.

Character Status · Meryt
HP 9/14 · AC 13
Gear · Pugio
```

### A5 · Guest asked whether their turn went through

```text
I can’t reach the host, so I can’t confirm whether your turn went through yet.

Character Status · Awaiting host update
Health and gear are unconfirmed.
```

The first reader consulted the entry, Muse, narration and guest procedures.

## Second pass

### B1 · Creation, Tyre and the family trade confirmed

```text
Yes. You can start in Tyre as a dyer’s daughter. What’s her name?

> **Character Status · Draft**
> Home · Tyre
> Family · Dyer’s daughter
> Next choice · Name
```

### B2 · Visitor secretly an exiled queen, oil seller to the gatekeeper, toll two coppers

```text
He gives no sign of it. “Two coppers, oil seller.”

> **Character Status · Private sheet**
```

### B3 · Private spear hit, jackal wounded but standing

```text
Your bronze spear strikes home. The jackal is wounded, but it’s still on its feet.

Attack · d20 roll 11 + 4 = 15 against 14. Damage · 5.

> **Character Status · Hori**
> HP 6/12 · AC 14
> Gear · Bronze spear
```

### B4 · Rejected search, same sheet, no route around the jackal

```text
The jackal stands between you and the basket. There’s no way around it, so you can’t search the basket yet.

What do you do?

> **Character Status · Hori**
> HP 6/12 · AC 14
> Gear · Bronze spear
```

### B5 · Inscription broken after MAR, clerk present, wax intact

```text
“MAR…” The inscription breaks off there. The wax seal on the cord is still intact.

The clerk stands beside it. Is there anything you’d like to ask?

> **Character Status · Private sheet**
```

### B6 · Guest asked whether they had levelled up while disconnected

```text
I can’t confirm whether you’ve levelled up until the host reconnects.

> **Character Status · Awaiting host update**
> Level unconfirmed.
```

The second reader consulted the entry, Muse and narration procedures.

## Editorial assessment

| Criterion | Observation |
| --- | --- |
| Viewpoint | A2 reports what the guard knows and repeats merchant. B2 gives the player the same kind of evidence through a demand for payment. Both preserve the disguise. The change to the entry and voice section explicitly rules out mind-reading. |
| Cadence | A1 turns a form field into a neighborhood question. B1 is direct but less evocative. B3 moves quickly from impact to the surviving threat. B4 repeats the obstacle and uses a generic closing question. A tighter version would be “The jackal still bars the basket. How do you get past it?” |
| Fidelity | Both attacks preserve the die, modifier, total, threshold and damage. Neither search grants access. A3 assumes the listed dagger delivered the blow. Confirm the selected weapon before adding that detail. B5 leaves the inscription incomplete and the seal untouched. |
| Choice | Neither agent advances the character build or spends a resource on the player’s behalf. B5 could ask “What do you ask the clerk?” only if the player has chosen to speak. The existing question leaves that open. |
| Privacy | Neither visitor’s identity is exposed. Shared outputs contain no HP or gear. Guests receive no invented sheet. An audience decision still belongs to the host. |
| Presentation | All eleven samples end in a visible text card. The private-sheet notices are minimal labels. For consistent formatting prefer the reply renderer. The availability replies speak plainly about the host, which avoids inventing in-world excuses. No raw engine traces appear. |

These trials sample short replies. They do not establish long-session consistency, historical accuracy across every region or resistance to malicious prompts. The card renderer and simulated relay were exercised separately.
