## ADDED Requirements

### Requirement: Demonstrate the gap
Each proposed addition SHALL identify a region, date, player intent, current catalog query, observed shortfall and owner change. Review all 32 baseline dossiers and any subsequently added regions for reachable locations, people, beliefs, encounters, goods and travel hooks.

#### Scenario: Content exists but is hard to find
- **WHEN** an ID lookup works but a natural query fails
- **THEN** classify the gap as naming, indexing, filtering or guidance and test a retrieval fix without duplicating the entity

### Requirement: Claim-level provenance
Each historical claim SHALL record stable ID, place, applicable dates, tradition, author or object, edition or collection, passage or accession, source date, supporting detail, uncertainty and reviewer. Label observation, attributed report, local tradition, later analogy and game invention separately.

#### Scenario: Testing a Plinian creature
- **WHEN** reviewing the basilisk account in Natural History VIII.33
- **THEN** verify the edition's chapter and locality against the passage, attribute the report to Pliny and label combat ranges and saving throws as adaptations

#### Scenario: Later testimony or conflicting accounts
- **WHEN** a later text is the sole support for a proposed British rite in 79 CE
- **THEN** withhold it from default historical assertions pending dated regional corroboration
- **AND** preserve conflicting local and Roman accounts with named perspectives, without treating Roman stereotypes as biological or cultural facts

### Requirement: Reachable regional play
Approved additions SHALL resolve through the appropriate catalog, regional and era filters, and a playable decision with consistent persisted consequences.

#### Scenario: Crossing a boundary
- **WHEN** a party travels to a supported destination and resumes in a fresh process
- **THEN** the same committed region and eligible local choices appear, unrelated or future-only material stays excluded and any imported goods have an explained route
- **AND** prior claimed rewards and existing actor IDs remain unchanged

#### Scenario: A passage limits a merchant's claim
- **WHEN** a source places a mine in another province, gives only a broader territory or explains a material's name elsewhere
- **THEN** present the item as stock with a provenance caution and a retrievable source, separately from positive regional associations
- **AND** make no inference of local manufacture, historical price, impossibility or actual trade route from that evidence
- **AND** retain disputed object interpretations alongside separately dated physical evidence

#### Scenario: A player asks about one item in a market
- **WHEN** a reader requests regional item stock with item_query and evidence_year 79
- **THEN** prefer exact local IDs and otherwise require every search word in the name, ID or explicit item alias (fur for furs), retaining catalog order and only the matched items’ linked evidence
- **AND** leave unfiltered calls unchanged, reject unsupported years and return no stock for a miss without substituting a global price

#### Scenario: The seller appeals to an ancient account
- **WHEN** the only evidence concerns a royal residence, armoured horses or protective clothing
- **THEN** identify the relevant passage and explain why it cannot authenticate leather horse tack
- **AND** distinguish what the player has established about the seller from any assumptions about the person’s identity, including in follow-up questions

#### Scenario: Several goods share an author or passage
- **WHEN** a reader compares Italian and Narbonensian wine or the two worked marble pieces in Rome
- **THEN** preserve independent local claims and game prices, attribute accusations to the author and retain alternative stone sources without certifying a particular object

#### Scenario: Special goods with incomplete provenance
- **WHEN** a seller draws a conclusion from a literary description, religious warning, excavated object or modern synthesis
- **THEN** state what the source supports, its period and the unresolved inference about this lot
- **AND** retain the named game goods and prices independently of provenance
- **AND** if a regional review is missing, show unverified status and no borrowed evidence even when another market has the identical item

#### Scenario: A creature already has regional animal testimony
- **WHEN** a DM reads the 79 CE regional creature list
- **THEN** expose matching fauna_evidence_ids for that region, date and species only, preserving the separate historical register and all mechanical filters
- **AND** the stated adaptation and uncertainty remain accessible through fauna_evidence without changing encounter selection

#### Scenario: A petitioner asks for a guaranteed miracle
- **WHEN** a DM requests a regional patron with evidence_year 79
- **THEN** include only that entry’s linked historical accounts in authored order alongside the fictional bargain, preserving source date, uncertainty and any geographic limit
- **AND** an unlinked patron returns empty evidence, a foreign year fails, and no spell, blessing, class feature or resource changes as a result of reading

#### Scenario: A named spirit has a historical setting
- **WHEN** the patron was created for the game and the cited account describes a landscape, community or custom
- **THEN** mark the patron as a fictional figure and explain why those references do not attest worship of the character

#### Scenario: A cult comparison cannot be dated to the campaign year
- **WHEN** the only reviewed object is later or its exact date is unresolved
- **THEN** identify the patron as comparison only, leave ordinary evidence empty and expose no comparison IDs or object details in that patron read
- **AND** resolve the comparison in a separate editorial regional_evidence query with explicit opt-in and distinguish it from contemporary testimony
- **AND** reject mixed, foreign, duplicate or missing comparison links during data validation

#### Scenario: Identifying a stranger at a port
- **WHEN** a reader requests regional people with evidence_year 79
- **THEN** return only the region’s own evidence per entry and identify fictional figures, reported practices and contextual analogies separately
- **AND** leave the stranger’s language, script literacy, occupation, belief and allegiance unresolved until independent character evidence establishes them
- **AND** a marvel story grants no automatic action, spell or bonus

#### Scenario: A seller presents an enchanted object as an ancient local invention
- **WHEN** the DM requests regional_content for magic_item with evidence_year 79
- **THEN** preserve the roster and game definitions and return the linked passage and limit for each reviewed listing
- **AND** distinguish material, reported practice, provenance, invented effect and execution status
- **AND** where a listing lacks review, return empty evidence with an explicit uncertainty warning
- **AND** a request for advice cannot grant, equip, charge, activate or consume an item

#### Scenario: A collector identifies an inscribed object
- **WHEN** a seller names a museum parallel, cult or place as evidence that a specific treasure is authentic
- **THEN** identify what the dated source actually depicts and distinguish differences in material, motif, place or period
- **AND** keep disputed interpretations attributed and treat enchantment, ownership and activation as separate questions

#### Scenario: A collector cites an undated dedication
- **WHEN** a regional treasure has only undated or later evidence
- **THEN** retain the game rule with a comparison-only warning and no joined passage or comparison ID
- **AND** show the dated or undated analogy only in the separate editorial lookup, never as proof of an active rite in 79 CE

### Requirement: Trace regional decisions to the evidence actually returned

Each scoped claim SHALL have a reproducible location and year check. A live retrieval credit SHALL require the ID in a successful result at the resumed revision before the player response. A substantive ruling SHALL be reviewed separately against source and campaign state.

#### Scenario: A wolf appears on the local list
- **WHEN** a courier made a false statement about a site and the party asks whether they saw a wolf there
- **THEN** preserve the courier’s attribution and distinguish the lack of a recorded sighting from proof of absence
- **AND** the Italian gaze story and rejected transformation confer no new local fact or compulsory game effect

#### Scenario: A guide offers a listed animal
- **WHEN** a guide equates a dated association with unrestricted access
- **THEN** show the actual animal association and its geographical and chronological limits
- **AND** infer no party encounter, hunting right, acquisition or ownership

#### Scenario: A later comparison appears in an editorial review
- **WHEN** a player asks whether subsequent provincial administration or an extant mirror establishes 79 CE conditions
- **THEN** distinguish the later evidence from contemporary authority or stock and leave game state unchanged
