# Check a merchant’s claim

For local gear, workshops, craft inputs and secondhand heirlooms, read [workshops](workshops.md) and query regional_workshop first.

For enchanted treasures use [world](world.md) and regional_content with magic_item and evidence_year 79. The ordinary item_query filter misses these.

For a price or origin question, stay read-only. Copy Region ID from context. Use a distinctive word from the requested good or its exact ID. For example, send this to `read` for a question about linen in Egypt.

```json
{"method":"regional_content","args":["aegyptus","item"],"kwargs":{"item_query":"linen","evidence_year":79}}
```

Use this dated stock only for 79 CE. If the result is empty, try fewer words. Omit item_query for a list or several goods. A miss leaves local availability unresolved. Quote value_cp only for goods the player named, as base game prices. A global item entry alone cannot put anything on the stall.

The evidence array contains linked passages. Use the edition’s locator, source date and uncertainty. Stock cannot authenticate a particular consignment. A provenance caution explains a limit, never proof of absence. If a detail is missing, read regional_evidence for this region. Keep invented effects separate from historical testimony. No purchase until the player decides.
