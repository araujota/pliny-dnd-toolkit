# Native Codex cold starts

21 alternating pairs. Seconds from launch to successful list, verified creation and final text. A missing endpoint counts as 120 seconds. Guidance includes CLI help and documentation output after removing complete bridge JSON lines. Files estimates documentation paths in read commands, including bundled reads. Reads counts shell commands that read guidance.

| Measure | Baseline | Candidate | Change |
|---|---:|---:|---:|
| listed median | 9.859 | 8.954 | -9.2% |
| listed p95 | 13.08 | 10.124 | -22.6% |
| created median | 20.542 | 15.364 | -25.2% |
| created p95 | 28.962 | 18.008 | -37.8% |
| total median | 30.376 | 23.992 | -21.0% |
| total p95 | 38.934 | 27.831 | -28.5% |
| guidance median | 31834 | 9330 | -70.7% |
| guidance p95 | 34976 | 16351 | -53.3% |
| reads median | 3 | 2 | -33.3% |
| reads p95 | 3 | 2 | -33.3% |
| files median | 3 | 2 | -33.3% |
| files p95 | 4 | 3 | -25.0% |
| first count | 21 | 21 | — |
| correct count | 21 | 21 | — |
| failed count | 0 | 0 | — |
| errors count | 29 | 0 | — |

First counts immediate successful list routing. Correct requires one creation, exact title, region and seed, revision zero and no characters or turns. Failed counts incomplete sessions. Errors counts commands. Each row gives baseline → candidate.

| Pair | Region | List | Created | Total | Guidance | Files | Errors | Correct |
|---|---|---|---|---|---|---|---|---|
| 1 | aegyptus | 11.357 → 8.187 | 23.152 → 13.784 | 33.316 → 21.804 | 31837 → 9330 | 3 → 2 | 2 → 0 | True → True |
| 2 | aegyptus | 9.745 → 9.942 | 22.294 → 18.008 | 30.376 → 25.08 | 29793 → 9330 | 4 → 2 | 2 → 0 | True → True |
| 3 | aegyptus | 10.336 → 9.26 | 20.008 → 15.364 | 28.995 → 23.992 | 29793 → 9330 | 2 → 2 | 2 → 0 | True → True |
| 4 | italia | 9.298 → 8.509 | 20.542 → 15.08 | 30.716 → 21.711 | 29793 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 5 | italia | 9.805 → 8.658 | 20.527 → 18.389 | 29.298 → 27.831 | 32138 → 16351 | 3 → 3 | 1 → 0 | True → True |
| 6 | italia | 8.833 → 8.713 | 17.03 → 17.163 | 25.878 → 25.46 | 29793 → 16351 | 3 → 3 | 1 → 0 | True → True |
| 7 | achaea | 9.489 → 8.671 | 19.073 → 13.593 | 30.315 → 20.44 | 34976 → 9330 | 4 → 2 | 1 → 0 | True → True |
| 8 | achaea | 10.461 → 7.901 | 17.677 → 14.771 | 27.282 → 25.119 | 35224 → 9330 | 4 → 2 | 1 → 0 | True → True |
| 9 | achaea | 8.563 → 8.368 | 16.812 → 13.207 | 25.064 → 20.371 | 32987 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 10 | britannia | 25.644 → 8.523 | 40.262 → 15.738 | 55.977 → 25.252 | 31917 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 11 | britannia | 9.333 → 10.057 | 19.491 → 16.155 | 29.016 → 23.647 | 32050 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 12 | britannia | 13.08 → 10.271 | 24.74 → 15.455 | 38.934 → 20.287 | 31755 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 13 | cyrenaica | 10.264 → 9.183 | 22.147 → 15.117 | 32.618 → 24.582 | 29793 → 16351 | 3 → 2 | 1 → 0 | True → True |
| 14 | cyrenaica | 12.837 → 9.808 | 23.979 → 17.566 | 36.952 → 29.274 | 31902 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 15 | cyrenaica | 8.879 → 9.607 | 18.508 → 15.912 | 30.237 → 26.537 | 32055 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 16 | syria | 10.858 → 8.35 | 20.878 → 14.051 | 30.909 → 20.268 | 29793 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 17 | syria | 10.377 → 8.341 | 19.432 → 14.571 | 29.315 → 22.538 | 30893 → 9330 | 5 → 2 | 1 → 0 | True → True |
| 18 | syria | 9.859 → 8.954 | 19.193 → 14.613 | 28.95 → 22.151 | 31902 → 9330 | 3 → 2 | 1 → 0 | True → True |
| 19 | iudaea | 10.425 → 10.124 | 23.038 → 16.966 | 31.863 → 24.91 | 29866 → 9330 | 4 → 2 | 2 → 0 | True → True |
| 20 | iudaea | 9.788 → 9.151 | 28.962 → 14.067 | 38.66 → 21.052 | 31834 → 9330 | 4 → 2 | 3 → 0 | True → True |
| 21 | iudaea | 8.089 → 9.699 | 24.522 → 17.473 | 33.312 → 24.743 | 29872 → 16351 | 3 → 3 | 3 → 0 | True → True |

## Sessions

| Pair | Region | Baseline | Candidate |
|---|---|---|---|
| 1 | aegyptus | [Baseline](codex-baseline-native-79-begin01.json) | [Candidate](codex-candidate-native-79-begin01.json) |
| 2 | aegyptus | [Baseline](codex-baseline-native-179-begin02.json) | [Candidate](codex-candidate-native-179-begin02.json) |
| 3 | aegyptus | [Baseline](codex-baseline-native-279-begin03.json) | [Candidate](codex-candidate-native-279-begin03.json) |
| 4 | italia | [Baseline](codex-baseline-native-79-begin04.json) | [Candidate](codex-candidate-native-79-begin04.json) |
| 5 | italia | [Baseline](codex-baseline-native-179-begin05.json) | [Candidate](codex-candidate-native-179-begin05.json) |
| 6 | italia | [Baseline](codex-baseline-native-279-begin06.json) | [Candidate](codex-candidate-native-279-begin06.json) |
| 7 | achaea | [Baseline](codex-baseline-native-79-begin07.json) | [Candidate](codex-candidate-native-79-begin07.json) |
| 8 | achaea | [Baseline](codex-baseline-native-179-begin08.json) | [Candidate](codex-candidate-native-179-begin08.json) |
| 9 | achaea | [Baseline](codex-baseline-native-279-begin09.json) | [Candidate](codex-candidate-native-279-begin09.json) |
| 10 | britannia | [Baseline](codex-baseline-native-79-begin10.json) | [Candidate](codex-candidate-native-79-begin10.json) |
| 11 | britannia | [Baseline](codex-baseline-native-179-begin11.json) | [Candidate](codex-candidate-native-179-begin11.json) |
| 12 | britannia | [Baseline](codex-baseline-native-279-begin12.json) | [Candidate](codex-candidate-native-279-begin12.json) |
| 13 | cyrenaica | [Baseline](codex-baseline-native-79-begin13.json) | [Candidate](codex-candidate-native-79-begin13.json) |
| 14 | cyrenaica | [Baseline](codex-baseline-native-179-begin14.json) | [Candidate](codex-candidate-native-179-begin14.json) |
| 15 | cyrenaica | [Baseline](codex-baseline-native-279-begin15.json) | [Candidate](codex-candidate-native-279-begin15.json) |
| 16 | syria | [Baseline](codex-baseline-native-79-begin16.json) | [Candidate](codex-candidate-native-79-begin16.json) |
| 17 | syria | [Baseline](codex-baseline-native-179-begin17.json) | [Candidate](codex-candidate-native-179-begin17.json) |
| 18 | syria | [Baseline](codex-baseline-native-279-begin18.json) | [Candidate](codex-candidate-native-279-begin18.json) |
| 19 | iudaea | [Baseline](codex-baseline-native-79-begin19.json) | [Candidate](codex-candidate-native-79-begin19.json) |
| 20 | iudaea | [Baseline](codex-baseline-native-179-begin20.json) | [Candidate](codex-candidate-native-179-begin20.json) |
| 21 | iudaea | [Baseline](codex-baseline-native-279-begin21.json) | [Candidate](codex-candidate-native-279-begin21.json) |
