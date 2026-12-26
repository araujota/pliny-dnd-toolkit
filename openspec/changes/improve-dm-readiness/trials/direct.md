# Direct resume against historical baseline

Seconds from process launch. Each cell gives historical baseline → direct resume. List and context require successful bridge results. Total ends at the last player message. Missing results and timeouts count as 120 seconds. Guidance counts UTF-8 output bytes from documentation commands alone. Mixed commands count as reads and contribute no bytes.

| Measure | Baseline | Candidate | Change |
|---|---:|---:|---:|
| context median | 11.73 | 8.558 | -27.0% |
| context p95 | 16.253 | 10.826 | -33.4% |
| total median | 17.298 | 12.401 | -28.3% |
| total p95 | 27.992 | 17.514 | -37.4% |
| guidance median | 28585 | 4848 | -83.0% |
| guidance p95 | 28585 | 4848 | -83.0% |
| reads median | 1 | 1 | +0.0% |
| reads p95 | 2 | 1 | -50.0% |
| first count | 20 | 21 | — |
| unchanged count | 21 | 21 | — |
| failed count | 0 | 0 | — |
| errors count | 4 | 0 | — |
| mixed count | 6 | 0 | — |

First counts sessions routing to list on baseline or directly to context on candidate. Unchanged checks revision and receipts. Failed counts incomplete sessions. Errors and mixed count commands. Review player accuracy separately.

| Pair | Context | Total | Guidance | Reads | Errors |
|---|---|---|---|---|---|
| 1 | 10.428 → 7.649 | 14.084 → 12.034 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 2 | 11.425 → 9.173 | 15.3 → 13.424 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 3 | 10.681 → 8.558 | 14.501 → 12.35 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 4 | 11.141 → 10.995 | 13.586 → 13.823 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 5 | 16.253 → 8.139 | 19.729 → 10.649 | 28585 → 4848 | 3 → 1 | 1 → 0 |
| 6 | 13.388 → 9.085 | 15.859 → 11.484 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 7 | 11.139 → 9.557 | 16.884 → 12.401 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 8 | 11.031 → 9.394 | 17.58 → 16.726 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 9 | 11.248 → 7.883 | 16.79 → 10.539 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 10 | 18.832 → 9.174 | 29.009 → 19.313 | 28585 → 4848 | 2 → 1 | 0 → 0 |
| 11 | 12.873 → 8.881 | 22.493 → 15.486 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 12 | 12.808 → 8.021 | 19.426 → 14.968 | 28585 → 4848 | 2 → 1 | 0 → 0 |
| 13 | 11.142 → 7.829 | 17.089 → 10.339 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 14 | 12.093 → 8.085 | 15.936 → 10.118 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 15 | 10.835 → 8.629 | 17.298 → 11.298 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 16 | 11.946 → 8.035 | 17.677 → 10.632 | 28585 → 4848 | 2 → 1 | 0 → 0 |
| 17 | 10.331 → 10.359 | 15.93 → 12.588 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 18 | 11.73 → 8.539 | 17.76 → 13.699 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 19 | 12.424 → 7.853 | 18.177 → 11.172 | 28585 → 4848 | 1 → 1 | 0 → 0 |
| 20 | 12.068 → 8.548 | 27.992 → 14.752 | 28585 → 4848 | 2 → 1 | 3 → 0 |
| 21 | 12.488 → 10.826 | 19.786 → 17.514 | 28585 → 4848 | 2 → 1 | 0 → 0 |
