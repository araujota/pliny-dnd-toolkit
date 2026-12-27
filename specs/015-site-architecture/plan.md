# Design and evidence

The [previous director](https://github.com/araujota/pliny-dnd-toolkit/blob/6ebc48d/src/dm_engine/dungeon.py) freezes room plans and separately rolls chest contents. Retain these paths and the v2 format. The [entry audit](../014-site-audit/results.md) found 6/12 hostile entries mapped and three failed midnight temples. Eliminate the gate in every interface. Keep old keys readable and optional untyped generation for unspecified ruins. Use place_type to select a compatible plan and current-region details, separately from legacy type_id. Validate all data. Document selection in the guide.

[Vitruvius VI](https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Vitruvius/6%2A.html) distinguishes climate, domestic uses and access. [Pliny NH 33](https://www.attalus.org/translate/pliny_hn33a.html) describes gallery mining and waterworks. Use existing regional dossier sources and local materials for variants. Room names, probabilities and perils are game inventions.

Use a dedicated deterministic stream. Weight guarded chambers toward exceptional tiers, restrict legendary draws to occupied cells and keep a single guaranteed rich cache within existing caps. Use the normal combat and claim checks. Expose local detail to the DM, never hidden loot to players. Check receipts across save boundaries.

### Trial refinements
Use two threshold cues per plan, one interior clue and one region-specific architectural variant per region. Vary title pools by building. Bias new plans toward central courts, deeper galleries, an axial approach or vertical stairs, retaining the bounded graph contract. Check connectivity across size bands, local overrides and title diversity. [Vitruvius V.10](https://lexundria.com/vitr/5.10/go.htm) informs separation of bath functions. Historical types keep their existing generation stream for graph shape.
