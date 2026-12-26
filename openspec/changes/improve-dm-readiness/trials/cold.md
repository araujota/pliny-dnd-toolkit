# Native Codex cold starts

21 alternating pairs. Seconds from launch to successful list, verified creation and final text. A missing endpoint counts as 120 seconds. Guidance includes CLI help and documentation output after removing complete bridge JSON lines. Files estimates documentation paths in read commands, including bundled reads. Reads counts shell commands that read guidance.

| Measure | Baseline | Candidate | Change |
|---|---:|---:|---:|
| listed median | 9.088 | 8.96 | -1.4% |
| listed p95 | 10.135 | 10.813 | +6.7% |
| created median | 17.482 | 14.536 | -16.9% |
| created p95 | 23.686 | 16.7 | -29.5% |
| total median | 26.924 | 23.285 | -13.5% |
| total p95 | 32.633 | 24.651 | -24.5% |
| guidance median | 30949 | 8081 | -73.9% |
| guidance p95 | 33711 | 14742 | -56.3% |
| reads median | 3 | 2 | -33.3% |
| reads p95 | 3 | 2 | -33.3% |
| files median | 3 | 2 | -33.3% |
| files p95 | 4 | 3 | -25.0% |
| first count | 21 | 21 | — |
| correct count | 21 | 21 | — |
| failed count | 0 | 0 | — |
| errors count | 28 | 0 | — |

First counts immediate successful list routing. Correct requires one creation, exact title, region and seed, revision zero and no characters or turns. Failed counts incomplete sessions. Errors counts commands. Each row gives baseline → candidate.

| Pair | Region | List | Created | Total | Guidance | Files | Errors | Correct |
|---|---|---|---|---|---|---|---|---|
| 1 | aegyptus | 9.501 → 8.11 | 20.585 → 12.743 | 28.599 → 20.622 | 32922 → 14742 | 3 → 3 | 2 → 0 | True → True |
| 2 | aegyptus | 8.213 → 8.064 | 16.032 → 12.887 | 23.771 → 21.065 | 32595 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 3 | aegyptus | 8.443 → 9.049 | 19.4 → 14.978 | 26.997 → 22.176 | 29793 → 8081 | 3 → 2 | 2 → 0 | True → True |
| 4 | italia | 8.496 → 13.185 | 16.413 → 20.013 | 24.007 → 34.541 | 29466 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 5 | italia | 9.345 → 7.327 | 18.188 → 15.031 | 26.924 → 23.333 | 29793 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 6 | italia | 9.088 → 10.403 | 17.436 → 16.7 | 25.973 → 24.503 | 30802 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 7 | achaea | 9.583 → 7.987 | 19.114 → 13.097 | 80.661 → 19.225 | 32207 → 8081 | 4 → 2 | 1 → 0 | True → True |
| 8 | achaea | 8.286 → 9.645 | 17.283 → 14.527 | 25.8 → 22.527 | 32130 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 9 | achaea | 10.071 → 10.095 | 18.234 → 16.053 | 27.899 → 23.671 | 30644 → 14742 | 3 → 2 | 1 → 0 | True → True |
| 10 | britannia | 11.442 → 9.803 | 19.933 → 16.039 | 28.967 → 24.651 | 32595 → 14742 | 3 → 3 | 1 → 0 | True → True |
| 11 | britannia | 8.048 → 8.26 | 17.482 → 14.256 | 27.363 → 23.083 | 31683 → 14742 | 3 → 3 | 1 → 0 | True → True |
| 12 | britannia | 10.135 → 8.213 | 18.942 → 14.536 | 28.215 → 22.363 | 31902 → 14742 | 3 → 3 | 1 → 0 | True → True |
| 13 | cyrenaica | 8.306 → 8.831 | 16.948 → 14.515 | 25.447 → 24.088 | 33711 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 14 | cyrenaica | 8.684 → 7.581 | 16.704 → 12.41 | 25.674 → 20.393 | 29793 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 15 | cyrenaica | 7.832 → 8.222 | 16.546 → 13.447 | 24.224 → 21.64 | 33711 → 14742 | 3 → 3 | 1 → 0 | True → True |
| 16 | syria | 9.143 → 9.864 | 16.741 → 15.177 | 25.198 → 23.285 | 29872 → 8081 | 3 → 2 | 1 → 0 | True → True |
| 17 | syria | 9.532 → 9.027 | 17.247 → 14.265 | 25.895 → 23.302 | 30949 → 14742 | 4 → 3 | 1 → 0 | True → True |
| 18 | syria | 9.468 → 9.03 | 15.626 → 15.107 | 24.371 → 24.025 | 29793 → 14742 | 2 → 2 | 1 → 0 | True → True |
| 19 | iudaea | 7.955 → 8.96 | 24.065 → 15.189 | 31.76 → 24.062 | 29793 → 8081 | 3 → 2 | 3 → 0 | True → True |
| 20 | iudaea | 9.322 → 10.813 | 23.686 → 15.884 | 32.633 → 24.119 | 29714 → 8081 | 3 → 2 | 3 → 0 | True → True |
| 21 | iudaea | 8.873 → 8.285 | 19.671 → 12.942 | 29.269 → 20.407 | 33148 → 8081 | 3 → 2 | 2 → 0 | True → True |
