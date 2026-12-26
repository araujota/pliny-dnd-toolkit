## ADDED Requirements

### Requirement: Make local consequences retrievable
The toolkit SHALL extend existing location, relationship, extension, language, faction and reputation registries with scoped reads, temple offices, jurisdiction, script literacy and attributed knowledge. Separate public perception, private GM facts and inert notes.

#### Scenario: regional-society-1
- **WHEN** A witness sees theft at the Alexandrian Serapeum
- **THEN** Record witness knowledge and jurisdiction, resolve reporting and a proportionate guard response only when information reaches the authority. Apply reputation once. Compare an unseen theft and a different jurisdiction.

#### Scenario: regional-society-2
- **WHEN** A speaker encounters a restricted inscription
- **THEN** Check language and script proficiency separately. Return visible clues without disclosing hidden translations, private affiliations or out-of-scope facts.

#### Scenario: regional-society-3
- **WHEN** A later agent resumes the investigation
- **THEN** Retrieve the knows edge, temple office, reputation and requested permitted notes by ID. Exclude unrelated secrets and never treat extension HP as mechanical.

#### Scenario: Local interpreter after a restart
- **WHEN** a player asks a registered scribe to interpret an unrestricted scrap
- **THEN** the toolkit SHALL check the scribe’s location, spoken language and attested script training independently. A title alone reveals no translation. A private PC reader list remains closed even to a trained interpreter.

#### Scenario: Verify a custom social link on resumption
- **WHEN** The DM requests a named relationship for a registered person at the current location
- **THEN** Return only available local NPC identifiers linked in that direction. Exclude biographies, private notes, other relationship types, incidents and off-site targets. A missing reverse link leaves that direction unconfirmed. Never infer witness knowledge from apprenticeship.

#### Scenario: Find the direct observers of one incident
- **WHEN** A DM requests witnesses_only with a current local incident ID and no person, office or note filters
- **THEN** Return only location, incident ID and the recorded witness IDs. An empty list distinguishes an unseen incident from an unknown or remote record, which fails. A name and region alone cannot establish witness or officer presence.

#### Scenario: Distinguish reports from observation
- **WHEN** A DM asks what a registered local person can attest to
- **THEN** Mark each attributed incident as witness or report using the recorded witnesses and receiving office. An ordinary social link, including an ID collision with a person at the site, grants no account. A report recipient cannot become a firsthand reporter by repetition.

#### Scenario: Identify a reporter without retrieving private testimony
- **WHEN** An officer received a report about an incident observed by multiple witnesses and the DM requests the officer by entity ID alone
- **THEN** Return the actual reporter in report_sources for this incident without returning the account, other eyewitnesses or report contents. The DM can check jurisdiction separately by office location.

#### Scenario: An officer also witnessed the incident
- **WHEN** the DM asks for source_only with a person and a local incident
- **THEN** return the direct witness classification and the reporter independently when both are recorded
- **AND** omit unrelated incidents, other eyewitness IDs, relationships, office details, notes and account text
- **AND** return empty attribution for an unsupported social edge and reject out-of-scope or mixed requests
