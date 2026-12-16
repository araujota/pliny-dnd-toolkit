# Spec Delta: pliny-languages

## Purpose

Defines the language system for the Pliny Historical Campaign Setting: real historical languages and their writing systems (renderable in text), a concrete language-learning mechanic, and mechanical hooks tying language knowledge to world-lore data (peoples, regions, trade routes).

## ADDED Requirements

### Requirement: Language roster drawn from real historical languages

The system SHALL provide a language roster of real historical languages attested in Pliny's world: Latin, Greek (Attic/Ionic/Doric), Gaulish, Germanic (Proto-Germanic dialects), British Celtic (P-Celtic), Egyptian (hieroglyphic + Coptic ancestor), Aramaic, Parthian (Pahlavi), Sanskrit, Oscan, Etruscan (inscriptions only), Punic, and others as attested. Each language SHALL declare its writing system where one exists.

#### Scenario: Campaign starts with known languages

- **WHEN** a character is created with an Int (or relevant) background matching a culture
- **THEN** the character starts with that culture's languages from the roster (e.g., a Roma character knows Latin; a Graecus knows Greek + possibly Latin)
- **AND** the language entry carries its writing system (e.g., Latin → Latin alphabet, Egyptian → hieroglyphic/demotic)

#### Scenario: Player encounters a written inscription in the field

- **WHEN** a character encounters a written inscription (e.g., an Egyptian temple inscription, a Greek honorific tablet, a Punic stele)
- **THEN** the engine presents the text in the language's actual script (e.g., Egyptian hieroglyphs via Unicode, Greek via polytonic Greek)
- **AND** a character with that language can read it; a character without it gets a partial-knowledge option (see Requirement: partial knowledge)

### Requirement: Language learning is concrete and progressive

The system SHALL provide a language-learning mechanic where characters acquire new languages through in-fiction exposure and study, with measurable progress.

#### Scenario: Character learns a new language through study

- **WHEN** a character spends downtime (a week of study, a mentor, a grammar book equivalent) with an available language
- **THEN** the player declares the language and spends the downtime action
- **AND** the engine rolls an Int-based learning check (DC per language difficulty: common 10, rare 13, exotic 16)
- **AND** success grants conversational fluency; failure grants nothing that week but allows retry

#### Scenario: Character learns through immersion

- **WHEN** a character spends extended time (an in-game month) in a region where a language is dominant
- **THEN** the engine grants automatic progress (e.g., after 2 months, a check at -2 DC)
- **AND** the yarn-spinner narrates acquisition through real interactions (market bargaining, temple ritual, military service)

### Requirement: Languages have proficiency tiers

Each learned language SHALL have proficiency tiers: conversational, fluent, and scholarly (literary/ritual register). Tiers gate what the character can do with the language.

#### Scenario: Character with conversational Latin in a senate hearing

- **WHEN** a character with only conversational Latin attempts a formal oratory check (e.g., persuading a magistrate)
- **THEN** the check is made at disadvantage (or -2) due to register mismatch
- **AND** a scholarly-tier Latin character makes the check normally

#### Scenario: Character reads a ritual text

- **WHEN** a character attempts to read a religious or magical text (e.g., an Egyptian liturgy, a Greek oracle inscription)
- **THEN** conversational tier is insufficient; fluent or scholarly tier is required
- **AND** the engine applies the appropriate check modifier

### Requirement: Partial knowledge and code-switching

The system SHALL support partial knowledge (understood words, broken speech) and code-switching between known languages.

#### Scenario: Character encounters an unknown language

- **WHEN** a character encounters a language they do not know
- **THEN** the engine offers a partial-knowledge check (Int + relevant skill, DC per difficulty) to pick out familiar words
- **AND** success grants narrative clues (names, numbers, key concepts) but not full comprehension

#### Scenario: Character code-switches in conversation

- **WHEN** a character with multiple known languages interacts with an NPC
- **THEN** the engine tracks which language the character speaks (default: highest-fluency language shared with the NPC)
- **AND** the yarn-spinner narrates in the declared language's register (formal Latin for a magistrate, broken Greek for a sailor)

### Requirement: Language data references world-lore

Every language in the roster SHALL reference the cultures and regions where it is spoken, drawn from `peoples.json` and `regions.json`, so the engine can auto-suggest languages for a region and gate comprehension by location.

#### Scenario: Player explores Alexandria

- **WHEN** a character explores Alexandria (Aegyptus region)
- **THEN** the engine suggests Greek (administration) and Egyptian (local) as languages present in the region
- **AND** a character knowing neither faces the partial-knowledge mechanic for local interactions

#### Scenario: Player travels a trade route

- **WHEN** a character travels the incense route (Arabia → Aegyptus)
- **THEN** the engine lists languages encountered along the route (Sabaean, Greek, Egyptian, Latin at Roman outposts)
- **AND** the language roster carries each language's trade-route presence from the world data