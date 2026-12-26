# Regional stress check after the creature review

All runs used the candidate worktree based on ec34309, synthetic parties and the existing campaign director. No saves or remote services were needed. Each row includes all 32 regions. The fighter strategy uses a fixed assumed distance of five feet. These runs check execution and expose balance questions. They do not simulate a live DM deciding range or tactics.

| Driver | Levels | Seeds | Trials | Party wins or completions | Party losses | Timeouts |
|---|---|---|---:|---:|---:|---:|
| Regional easy and hard | 1, 5, 10, 15 | 79, 80 | 512 | 498 | 14 | 0 |
| Named boss | 5, 10, 15 | 79, 80 | 192 | 189 | 3 | 0 |
| Small dungeon | 5 | 79 | 32 | 29 | 3 | 0 |
| Large dungeon | 10 | 79 | 32 | 17 | 15 | 0 |

Large dungeons produced more losses with this fixed strategy. The sizes also use different levels, so the result cannot isolate the effect of size. The dungeon driver reloads a JSON snapshot after clearing each room. A completed run must visit every cell and claim all containers. The two sizes together recorded 269 fights, 157 claims and 1,677 moves. Those fights are separate from the 704 regional and named trials.

## Reproduction

Run from the project root. All three commands returned zero.

```sh
uv run python scripts/stress_regional_encounters.py
uv run python scripts/stress_regional_encounters.py --boss-only
uv run python scripts/stress_procedural_dungeons.py
```

## Driver summaries

```text
(1, 'easy') 64 {'party_win': 64} median_rounds 2.0 median_budget_used 1.0
(1, 'hard') 64 {'party_win': 58, 'party_loss': 6} median_rounds 4.0 median_budget_used 0.889
(5, 'easy') 64 {'party_win': 64} median_rounds 3.0 median_budget_used 0.867
(5, 'hard') 64 {'party_win': 61, 'party_loss': 3} median_rounds 6.0 median_budget_used 0.978
(10, 'easy') 64 {'party_win': 64} median_rounds 4.0 median_budget_used 1.0
(10, 'hard') 64 {'party_win': 61, 'party_loss': 3} median_rounds 6.0 median_budget_used 0.801
(15, 'easy') 64 {'party_win': 64} median_rounds 4.5 median_budget_used 0.857
(15, 'hard') 64 {'party_win': 62, 'party_loss': 2} median_rounds 5.5 median_budget_used 0.365
TOTAL 512
(5, 'boss') 64 {'party_win': 63, 'party_loss': 1} median_rounds 3.0 median_budget_used 0.525
(10, 'boss') 64 {'party_win': 62, 'party_loss': 2} median_rounds 4.0 median_budget_used 0.486
(15, 'boss') 64 {'party_win': 64} median_rounds 5.0 median_budget_used 0.368
TOTAL 192
SUMMARY ('small', 5) 32 {'complete': 29, 'loss': 3} fights 77 opened 49 moves 302 expeditions 32 median explored 1.0
SUMMARY ('large', 10) 32 {'loss': 15, 'complete': 17} fights 192 opened 108 moves 1375 expeditions 114 median explored 1.0
```
