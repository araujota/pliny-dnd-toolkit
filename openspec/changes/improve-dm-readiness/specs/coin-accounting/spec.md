## ADDED Requirements

### Requirement: Reconcile price and purse
The toolkit SHALL return base, region factor, rounding rule, adjusted price, actual coin debits, change and balance in the same receipt and message. Preserve current exact-payment policy until a separately selected change policy is supported.

#### Scenario: coin-accounting-1
- **WHEN** A 100 cp Egyptian balance buys a 16 cp pugio at 1.3
- **THEN** Report 20 cp charged and 80 remaining. Check integer rounding boundaries, zero, negative rejection, failed sale and inventory consistency.

#### Scenario: coin-accounting-2
- **WHEN** A one-cp price meets only larger denominations
- **THEN** Report denomination mismatch separately from insufficient total funds. Reject without debit unless change is enabled and the counterparty can supply it exactly.

#### Scenario: coin-accounting-3
- **WHEN** A party pays passage, makes a bribe or receives a grant
- **THEN** Validate payer, payee or authorized source and sink, reason and access. Conserve value across coin transfers, prevent duplicate expenses and never imply automatic social success.

#### Scenario: The last DM may already have paid
- **WHEN** the original turn key is unavailable and a DM asks about a specific payer and payee
- **THEN** show their matching payments with reasons, stable keys, tender, change and current party balances in pages of ten
- **AND** omit unrelated operations, third-party purses and private NPC details. Distinguish repeated trips from the same debt and clarify ambiguous matches before spending.

#### Scenario: A payment arrives while reviewing older fares
- **WHEN** a fresh DM follows a payment cursor after a campaign write or changes the parties, direction, amount or purpose
- **THEN** refuse the continuation and require a fresh review from page one before any payment
- **AND** distinguish an already paid fare on a later page from an ambiguous occasion and a separately authorized crossing
