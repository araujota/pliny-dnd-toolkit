import sys, json
sys.path.insert(0, 'src')
sys.path.insert(0, '.')

from dm_engine.context_assembler import campaign_state_block, get_turn_context

with open(sys.argv[1] if len(sys.argv) > 1 else 'campaigns/templates/campaign_template.json', encoding='utf-8') as f:
    campaign = json.load(f)

campaign_state = {
    "npc_registry": campaign.get("npc_registry", {}),
    "narrative_beats": campaign.get("narrative_beats", []),
    "locations": campaign.get("locations", {}),
    "relationship_map": campaign.get("relationship_map", {}),
}

print("=" * 70)
print("1. CAMPAIGN STATE BLOCK (alone)")
print("=" * 70)
block = campaign_state_block(campaign_state)
print(block[:2500])

print()
print("=" * 70)
print("2. FULL TURN CONTEXT (gallia_lugdunensis, with campaign state)")
print("=" * 70)
full = get_turn_context(region_id="gallia_lugdunensis", campaign_state=campaign_state, budget_tokens=4000)
print(full[:1500])
print("...")
print()
print("Campaign state block present in full context:", "Campaign Narrative State" in full)
print("Full context length:", len(full), "chars (~", len(full)//4, "tokens)")

print()
print("=" * 70)
print("3. FULL TURN CONTEXT (roma region)")
print("=" * 70)
full_roma = get_turn_context(region_id="italia", campaign_state=campaign_state, budget_tokens=4000)
print("Region block shows:", [l for l in full_roma.splitlines() if l.startswith('## ')][:10])
print("Campaign state present:", "Campaign Narrative State" in full_roma)

print()
print("=" * 70)
print("4. WITHOUT CAMPAIGN STATE (backward compat)")
print("=" * 70)
full_none = get_turn_context(region_id="gallia_lugdunensis", campaign_state=None, budget_tokens=4000)
print("Campaign state absent:", "Campaign Narrative State" not in full_none)
print("Context still works:", len(full_none) > 100)
