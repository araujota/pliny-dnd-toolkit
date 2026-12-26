# Moving a private solo campaign

Use this for a whole campaign between two trusted toolkit installations. A character passport moves one character. A snapshot is for inspection. Stop agents and other writers on both machines first. Work only on a campaign the owner has asked to move. Use the same rules and compatible campaign schema at both ends.

The bundle includes private story material, characters, dungeon maps, rolls, receipts and the matching pending solo decision. Keep it in an owner-only directory outside the checkout, using private storage and transport. Files are plaintext. Digests detect accidental changes and do not authenticate an untrusted sender. POSIX files must be owner-only. On Windows restrict the directory ACL to the owner. No environment file, owner credentials, global configuration or hosted authority belongs in a bundle. Review free text for accidentally recorded secrets before export. A campaign carrying multiplayer state is ineligible. The current relay lacks verified deactivation. Never edit that state away. Later multiplayer use requires explicit fresh provisioning.

## Private verification

Use the migration commands below for the complete move. Export checks the source. Preview checks the destination compatibility. After activation, verify compares the whole saved campaign and its matching pending journal with the original bundle, including the roster, NPC records, RNG, rooms and every receipt. The command returns only metadata. Do not open individual receipts, snapshots, narrative history or private files for migration checks. A receipt may contain unrelated GM notes. Never submit, discard or acknowledge a pending decision merely to check a transfer.

## Move procedure

Run from the respective checkout, replacing ID with the same campaign ID throughout. Use absolute paths under your private transfer directory in place of the sample paths. Transfer only the indicated files and preserve owner-only permissions. Never copy the private destination ticket directory.

1. On the source, export. The source is still authoritative.
   ```sh
   .venv/bin/python scripts/pliny_migrate.py export --root . --campaign ID --bundle /private/move.pliny
   ```
2. Copy move.pliny to the destination. Preview compatibility, compare revision, counts and bundle ID, and prepare the destination. No campaign has been activated.
   ```sh
   .venv/bin/python scripts/pliny_migrate.py preview --root . --bundle /private/move.pliny
   .venv/bin/python scripts/pliny_migrate.py prepare --root . --bundle /private/move.pliny --ticket /private/request.pliny
   ```
3. Return request.pliny to the source. Only on explicit retirement approval, retire the exact unchanged source and issue its release. If output was interrupted, retry with identical paths. Keep the frozen original until verified.
   ```sh
   .venv/bin/python scripts/pliny_migrate.py retire --root . --bundle /private/move.pliny --ticket /private/request.pliny --proof /private/release.pliny --confirm ID
   ```
4. Copy release.pliny to the prepared destination and activate. An existing save is never overwritten.
   ```sh
   .venv/bin/python scripts/pliny_migrate.py activate --root . --bundle /private/move.pliny --proof /private/release.pliny --confirm ID
   .venv/bin/python scripts/pliny_migrate.py verify --root . --bundle /private/move.pliny
   ```
5. Check that verified is true and the bundle ID and revision match the preview. Verify before resuming play. A later legitimate change will also fail exact comparison. If pending, use pliny_decision.py status and review delivery before resuming. An uncertain activation requires checking destination status before any retry. Keep transfer packets private and dispose of temporary copies after verification.

If an output file is already occupied by a different transfer, choose a fresh path in the private directory. A known conflict is rejected before retirement. If the source was retired but writing the release failed, rerun retire with the same bundle and ticket and a usable proof path. Never change the source to work around a failed export.

## Cancel before activation

For an unsuccessful move after retirement, cancel at the prepared destination first. This invalidates its ticket and requires the destination save to be absent. Return cancel.pliny to the source, then restore. Never roll back a source after successful activation. If the destination is lost and its state cannot be verified, recovery stops for owner reconciliation.

```sh
.venv/bin/python scripts/pliny_migrate.py cancel --root . --bundle /private/move.pliny --proof /private/cancel.pliny --confirm ID
.venv/bin/python scripts/pliny_migrate.py rollback --root . --bundle /private/move.pliny --proof /private/cancel.pliny --confirm ID
```

The one-writer guarantee relies on cooperative offline owners and unique installation state. A copied installation, forged transfer packets or a restored machine image can defeat that assumption. No online coordinator is contacted.
