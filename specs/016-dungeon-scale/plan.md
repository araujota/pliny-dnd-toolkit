# Design
[Historical generation](https://github.com/araujota/pliny-dnd-toolkit/blob/6ebc48d/src/dm_engine/dungeon.py) uses one shape d20. Retain the draw and apply upper cutoffs 11/17, 9/16, 7/14 and 5/12 at mean levels 1, 5, 11 and 17. Those align with the cache bands. Treat size as a single input to rarity, keeping small odds and adding one percentage point to legendary chance per band. Verify every percentile and d20, mixed parties and forced size.

Use [Graphviz neato](https://graphviz.org/docs/layouts/neato/) for undirected placement only. Check for crossings and room overlap. Read links and contents from the director. Generate small, medium and large examples with a three-member synthetic party per site. Compare shortest entrance distance, independent cycles, dead ends and a depth-first return walk. Keep rendering tools out of gameplay dependencies.

## Integration plan
Check the merge tree against the verified feature tree. Fast-forward local main to the fetched PR 6 merge, merge the feature branch with history intact and use a normal non-forced push.
