from copy import deepcopy
import pytest
from dm_engine.payments import value, exchange
from test_agent_skill_contract import agent
from test_build_policy import BUILD, manager
from test_procedural_dungeon import mgr


def test_bridge_confiscation_and_recovery(agent):
    call,_=agent
    cid=call("create",dict(campaign_name="Gatehouse",starting_region="aegyptus",master_seed=79))["campaign_id"]
    def turn(key,ops,ok=True):
        revision=call("status",campaign=cid)["revision"]
        result=call("turn",dict(turn_key=key,operations=ops,expected_revision=revision),cid,success=ok)
        if ok:return result["result"]["results"]
        assert call("status",campaign=cid)["revision"]==revision
    pc=turn("build",[dict(method="create_character",kwargs=dict(BUILD,equipment=["pugio","leather_armor"]))])[0]["character_id"]
    def actor():
        return call("read",dict(method="actor",args=[pc]),cid)["result"]
    before=actor()
    def op(key,action,holder,**kwargs):
        return dict(method="custody",args=[key,action,holder],kwargs=dict(reason="Temple gatehouse",accessible=True,**kwargs))
    stash="stash:guardhouse"
    gear=["pugio","leather_armor"]
    take=[op(i,"confiscate",pc,target_id=stash,item_id=i) for i in gear]
    turn("arrest",[op("open","create_stash",stash),*take,op("lock","lock",stash)])
    expected = [{"holder": stash, "locked": True}]
    assert call("read", dict(method="inspect_custody"), cid)["result"] == {"stashes": expected}
    assert stash in call("context", dict(query="chest"), cid)["result"]
    after=actor()
    assert before["ac"]==13 and after["ac"]==12 and "pugio" not in after["actions"]
    assert after["inventory"]==[]
    recover=[op("get"+i,"recover",stash,target_id=pc,item_id=i) for i in gear]
    turn("locked",recover,False)
    assert "inventory" not in call("read",dict(method="inspect_custody",args=[stash]),cid)["result"]
    turn("recover",[op("unlock","unlock",stash),*recover])
    assert actor()["ac"]==12 and "pugio" not in actor()["actions"]
    turn("wear",[dict(method="equip_item",args=[i]) for i in gear])
    assert actor()["ac"]==13 and "pugio" in actor()["actions"]
    assert all(x["already_applied"] for x in turn("retry",recover))
    assert len(actor()["inventory"])==2


def test_named_quest_purse_and_no_duplicate_claim(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    npc=m.generate_named_npc("doorkeeper",level=4)["id"]
    kwargs=dict(item_id="quest:gate",name="Third gate key",reason="Entrusted to keeper",accessible=True)
    m.custody("issue","issue_quest_item",npc,**kwargs)
    with pytest.raises(ValueError):m.custody("duplicate","issue_quest_item",npc,**kwargs)
    prior=m.get_mechanical_actor(npc)["profile"]["carried_treasure"]
    with pytest.raises(ValueError):m.claim_named_possessions(npc,pc,accessible=True,defeat_key="unknown")
    m.adjudicate_effect("collapse",npc,"damage",amount=400,damage_type="force",reason="Gate collapse",source="hazard")
    with pytest.raises(ValueError):m.claim_named_possessions(npc,pc,accessible=False,defeat_key="collapse")
    m.set_current_region("italia")
    with pytest.raises(ValueError):m.claim_named_possessions(npc,pc,accessible=True,defeat_key="collapse")
    m.set_current_region("aegyptus")
    claim=m.claim_named_possessions(npc,pc,accessible=True,defeat_key="collapse")
    assert claim["loot"]["coins"]==prior["coins"]
    assert m.get_mechanical_actor(npc)["inventory"]==[]
    assert m.claim_named_possessions(npc,pc,accessible=True,defeat_key="collapse")["already_claimed"]
    assert [i["item_id"] for i in m.get_character_sheet(pc)["inventory"]].count("quest:gate")==1
    with pytest.raises(ValueError):m.sell_item("quest:gate",1000)


def test_room_scope_access_overdraft_and_rollback(mgr):
    m,ids=mgr
    d=m.generate_dungeon("vault",type_id="aethiopia_kush_dungeon",size="small",player_ids=ids)
    m.enter_dungeon("vault")
    stash="stash: alcove"
    m.custody("new","create_stash",stash,accessible=True,reason="Alcove")
    opts=dict(target_id=stash,item_id="gladius",reason="Storage",accessible=True)
    before=m.get_campaign_snapshot()
    with pytest.raises(ValueError):
        m.custody("too-many","confiscate",ids[0],quantity=2,**opts)
    assert before==m.get_campaign_snapshot()
    m.custody("hold","confiscate",ids[0],**opts)
    m.move_dungeon("walk",d["cells"]["1"]["links"][0])
    assert m.inspect_custody() == {"stashes": []}
    assert stash not in m.get_turn_context(query="chest")
    with pytest.raises(ValueError,match="outside"):m.inspect_custody(stash)
    with pytest.raises(ValueError):m.custody("steal","recover",stash,target_id=ids[0],item_id="gladius",reason="Remote",accessible=True)


def test_egypt_receipt_and_exact_change(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    grant=dict(purpose="grant",reason="Wages",grant_coins={"denarius":6,"sestertius":1})
    m.pay_coins("wages",None,pc,100,**grant)
    assert m.pay_coins("wages",None,pc,100,**grant)["already_applied"]
    receipt=m.buy_item("pugio",16)
    assert (receipt["base_price_cp"],receipt["region_factor"],receipt["adjusted_price_cp"])==(16,1.3,20)
    assert receipt["debits"]=={"sestertius":1,"denarius":1} and receipt["balance_cp"]==80
    assert "20 cp" in receipt["message"] and "80 cp" in receipt["message"]
    assert m.get_mechanical_actor(pc)["wealth"]==m.get_character_sheet(pc)["wealth"]
    before=m.get_campaign_snapshot()
    with pytest.raises(ValueError,match="Denomination"):m.buy_item("pugio",1)
    with pytest.raises(ValueError,match="Insufficient funds"):m.buy_item("pugio",100)
    with pytest.raises(ValueError):m.buy_item("pugio",-1)
    with pytest.raises(ValueError):m.sell_item("not-owned",50)
    assert before==m.get_campaign_snapshot()
    assert m.buy_item("grain_sack",0)["debits"]=={}
    assert m.sell_item("grain_sack",100,haggle=False)["total_received_cp"]==100


def test_payment_conservation_and_change(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    other=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    m.pay_coins("fund",None,pc,16,purpose="grant",reason="Wages",grant_coins={"denarius":1})
    opts=dict(purpose="passage",reason="Boat hire",allow_change=True)
    with pytest.raises(ValueError,match="Denomination"):m.pay_coins("fare",pc,other,1,**opts)
    m.pay_coins("till",None,other,15,purpose="grant",reason="Till",grant_coins={"as":15})
    r=m.pay_coins("fare",pc,other,1,**opts)
    assert r["debits"]=={"denarius":1} and r["change"]=={"as":15}
    assert r["receiver_after_cp"]+r["balance_cp"]==31
    assert m.pay_coins("fare",pc,other,1,**opts)["already_applied"]
    with pytest.raises(ValueError):m.pay_coins("fare",pc,other,2,**opts)
    flags=deepcopy(m.get_campaign_snapshot()["game_state"].get("world_flags"))
    m.pay_coins("bribe",pc,other,3,purpose="bribe",reason="Offer to guard")
    assert m.get_campaign_snapshot()["game_state"].get("world_flags")==flags
    m.pay_coins("meal",pc,None,2,purpose="expense",reason="Bread")
    assert value(m.get_character_sheet(pc)["wealth"]["coins"])==10
    with pytest.raises(ValueError):m.pay_coins("bad",pc,pc,3,purpose="transfer",reason="Self")
    with pytest.raises(ValueError):m.pay_coins("over",pc,other,11,purpose="transfer",reason="Overdraft")


def test_frozen_roll_and_live_wealth(manager,monkeypatch):
    from dm_engine.loot import LootGenerator
    m=manager
    pid=m.create_character(**BUILD)["character_id"]
    e=m.start_regional_encounter("street",creature_specs=[{"creature_id":"wolf","rank":"typical"}])
    wolf=e["enemy_ids"][0]
    m.adjudicate_effect("fall",wolf,"damage",source="hazard",reason="Rockfall",amount=100,
                        damage_type="force",encounter_key="street")
    frozen=m.get_mechanical_encounter("street")["defeated_loot"][wolf]
    assert not m.get_campaign_snapshot()["game_state"]["enemy_loot_claims"]
    monkeypatch.setattr(LootGenerator,"roll_creature_loot",lambda *a,**kw:pytest.fail("rerolled loot"))
    with pytest.raises(ValueError):m.claim_enemy_loot("street",wolf,accessible_remains=False)
    assert m.claim_enemy_loot("street",wolf,accessible_remains=True)["loot"]==frozen
    assert m.get_mechanical_actor(pid)["wealth"]==m.get_character_sheet(pid)["wealth"]


def test_coin_conversion_and_asset_sales(manager):
    m=manager
    pc=m.create_character(**BUILD,wealth={"coins":{"sestertius":100},
        "gems":[dict(gem_id="emerald",quantity=1,value_cp=1000)],
        "trade_goods":[dict(item_id="wine",quantity=2,value_cp=21)]})["character_id"]
    result=m.convert_coins("sestertius",100,"denarius")
    assert result["after"]["denarius"]==25 and value(result["before"])==value(result["after"])==400
    with pytest.raises(ValueError):m.convert_coins("denarius",1,"aureus")
    assert m.sell_asset("gems","emerald")["received_cp"]==500
    assert m.sell_asset("trade_goods","wine",2)["received_cp"]==21
    assert value(m.get_mechanical_actor(pc)["wealth"]["coins"])==921
    with pytest.raises(ValueError):m.sell_asset("gems","emerald")


def test_attunement_effects_and_release(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    priest=m.create_character(**dict(BUILD,character_class="pontifex",character_level=5,spells=[]))["character_id"]
    m.set_active_character(pc)
    m.pay_coins("wages",None,pc,20000,purpose="grant",grant_coins={"as":20000},reason="Trade")
    emerald="emerald_of_vitality"
    ring="ring_of_avidius_cursed"
    m.buy_item(emerald)
    m.buy_item(ring)
    m.attune_item(pc,emerald,"attune",rest_key="gem-rest")
    assert len(m.resolve_check("test",[pc],"constitution",save=True,dc=10,reason="Poison")["rolls"][0]["rolls"])==2
    with pytest.raises(ValueError):m.attune_item(pc,ring,"attune",rest_key="gem-rest")
    m.attune_item(pc,ring,"attune",rest_key="ring-rest")
    with pytest.raises(ValueError):m.attune_item(pc,ring,"release")
    with pytest.raises(ValueError):m.transfer_item(pc,priest,ring)
    with pytest.raises(ValueError):m.sell_item(ring,10)
    def gold(key):
        return m.resolve_check(key,[pc],"wisdom",save=True,dc=12,reason="Gold",context="part_with_gold",attempt_id=key,new_attempt_reason="Separate offer under a different curse state")["rolls"][0]
    assert len(gold("temptation")["rolls"])==2
    before=m.get_character_sheet(priest)["spell_slots"]["3"][0]
    m.attune_item(pc,ring,"remove_curse",caster_id=priest)
    assert m.get_character_sheet(priest)["spell_slots"]["3"][0]==before-1
    assert len(gold("free")["rolls"])==1


def test_combat_confiscation_requires_capture(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    ally=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    guard=m.generate_named_npc("guard",level=1,class_id="miles")["id"]
    m.start_regional_encounter("gate",player_ids=[pc,ally],named_ids=[guard])
    kwargs=dict(accessible=True,target_id=guard,item_id="pugio",reason="Taken prisoner",encounter_key="gate")
    with pytest.raises(ValueError):m.custody("seize","confiscate",pc,**kwargs)
    m.adjudicate_effect("fall",pc,"damage",source="hazard",reason="Collapse",amount=100,damage_type="force",encounter_key="gate")
    m.survival("prison",pc,"capture",captor_id=guard,reason="Seized",encounter_key="gate")
    m.custody("seize","confiscate",pc,**kwargs)
    e=m.get_mechanical_encounter("gate")
    assert "pugio" not in e["actors"][pc]["actions"]
    assert any(i.get("owner_id")==pc for i in e["actors"][guard]["inventory"])


def test_claim_preserves_third_party_property(manager):
    m=manager
    owner=m.create_character(**dict(BUILD,equipment=["pugio"]))["character_id"]
    other=m.create_character(**dict(BUILD,character_name="Hori"))["character_id"]
    guard=m.generate_named_npc("keeper",level=4)["id"]
    opts=dict(accessible=True,reason="Gate inspection",item_id="pugio")
    m.custody("hold","confiscate",owner,target_id=guard,**opts)
    m.adjudicate_effect("fall",guard,"damage",amount=400,damage_type="force",reason="Collapse",source="hazard")
    m.claim_named_possessions(guard,other,accessible=True,defeat_key="fall")
    stash="stash:remains:"+guard
    with pytest.raises(ValueError):
        m.custody("theft","recover",stash,target_id=other,**opts)
    m.custody("return","recover",stash,target_id=owner,**opts)
    assert m.inspect_custody(stash)["inventory"]==[]


def test_named_merchant_change(manager):
    m=manager
    buyer=m.create_character(**BUILD)["character_id"]
    seller=m.generate_named_npc("merchant",level=3)["id"]
    m.pay_coins("wage",None,buyer,16,purpose="grant",reason="Wage",grant_coins={"denarius":1})
    m.pay_coins("till",None,seller,15,purpose="grant",reason="Till",grant_coins={"as":15})
    def coins():
        return value(m.get_mechanical_actor(seller)["profile"]["carried_treasure"]["coins"])
    before=coins()
    with pytest.raises(ValueError,match="Denomination"):
        m.buy_item("pugio",1,seller_id=seller)
    receipt=m.buy_item("pugio",1,seller_id=seller,allow_change=True)
    assert coins()==before+1 and value(receipt["change"])==15 and receipt["balance_cp"]==15


@pytest.mark.parametrize("region",["gallia_aquitania","gallia_belgica","gallia_lugdunensis","gallia_narbonensis"])
def test_gaul_trade_quote_is_category_specific(manager,region):
    from dm_engine.economy import EconomyMutator, WealthState
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    m.set_current_region(region)
    m.pay_coins("wages",None,pc,400,purpose="grant",grant_coins={"as":400},reason="Trade")
    quote=m.buy_item("grain_sack",101)
    assert quote["region_factor"]==0.9 and quote["adjusted_price_cp"]==90
    assert value(quote["debits"])==90
    small=m.buy_item("grain_sack",1)
    assert small["adjusted_price_cp"]==1 and "minimum 1 cp" in small["message"]
    regular=m.buy_item("pugio",100)
    assert regular["region_factor"]==(1.1 if region=="gallia_lugdunensis" else 1)
    wallet=WealthState(coins={"as":90})
    assert EconomyMutator(wallet).buy_item("grain_sack",101,region)
    assert value(wallet.coins)==0


def test_negotiated_potion_at_neutral_market(manager):
    m=manager
    pc=m.create_character(**BUILD)["character_id"]
    m.set_current_region("gallia_belgica")
    m.pay_coins("stipend",None,pc,200,purpose="grant",grant_coins={"sestertius":50},reason="Travel")
    quote=m.buy_item("potion_of_healing",200)
    assert quote["debits"]=={"sestertius":50}
    assert any(i["item_id"]=="potion_of_healing" for i in m.get_character_sheet(pc)["inventory"])


def test_payment_history_scopes_purses_pages_and_reasons(manager):
    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    other = m.create_character(**dict(BUILD, character_name="Hori"))["character_id"]
    merchant = m.generate_named_npc("seller", level=3)["id"]
    m.pay_coins("fund", None, pc, 30, purpose="grant", reason="Private grant", grant_coins={"as": 30})
    for i in range(12):
        m.pay_coins(f"fare-{i:02}", pc, other, 1, purpose="passage", reason=f"Crossing {i}")
    m.pay_coins("private", other, pc, 1, purpose="transfer", reason="Other direction")
    m.pay_coins("shop", pc, merchant, 2, purpose="transfer", reason="Goods")
    before = m.get_campaign_snapshot()
    page = m.payment_history(pc, other, purpose="passage", amount_cp=1)
    assert page["next_key"] == "fare-09"
    end = m.payment_history(pc, other, purpose="passage", amount_cp=1, after_key=page["next_key"])
    assert "next_key" not in end
    assert [p["reason"] for p in page["payments"] + end["payments"]] == [f"Crossing {i}" for i in range(12)]
    assert "Private grant" not in str(page) and "Other direction" not in str(page)
    assert page["balances"][pc]["balance_cp"] == 17
    assert page["balances"][other]["balance_cp"] == 11
    assert set(m.payment_history(pc, merchant)["balances"]) == {pc}
    assert not m.payment_history(pc, other, amount_cp=2)["payments"]
    assert m.payment_history(None, pc)["payments"][0]["reason"] == "Private grant"
    with pytest.raises(ValueError):
        m.payment_history(other, pc, after_key=page["next_key"])
    with pytest.raises(ValueError):
        m.payment_history(merchant, None)
    with pytest.raises(ValueError):
        m.payment_history(pc, other, amount_cp=True)
    assert m.get_campaign_snapshot() == before


def test_fare_lookup_through_bridge_excludes_private_siblings(agent):
    call, _ = agent
    cid = call("create", dict(campaign_name="River", starting_region="aegyptus", master_seed=79))["campaign_id"]

    def turn(rev, ops):
        return call("turn", dict(turn_key=f"river-{rev}", expected_revision=rev,
                                 operations=ops), cid)["result"]["results"]

    def read(method, *args):
        return call("read", dict(method=method, args=list(args)), cid)["result"]

    from scripts.fare_trial_fixture import operations
    pcs = turn(0, [dict(method="create_character", kwargs=dict(BUILD, character_name=name))
                   for name in ("Meryt", "Hori")])
    x, y = [pc["character_id"] for pc in pcs]
    ops = operations("repeat", x, y)
    ops.append(dict(method="record_npc", args=["scribe", dict(name="Scribe", secret="SIBLING-SECRET")]))
    turn(1, ops)
    result = read("payment_history", x, y)
    assert "SIBLING-SECRET" not in str(result)
    assert result["balances"][x]["balance_cp"] == 15
    assert result["balances"][y]["balance_cp"] == 16
    item, = result["payments"]
    assert item == dict(payment_key="east-bank", purpose="passage", amount_cp=1,
                        reason="Today's east-bank passage", debits={"denarius": 1}, change={"as": 15})
    assert any(r["method"] == "payment_history" for r in read("operations", "fare")["operations"])
    assert call("status", {}, cid)["revision"] == 2


def test_named_claim_lookup_limits_identity_scene_and_contents(manager):
    m = manager
    pc = m.create_character(**BUILD)["character_id"]
    keeper = m.generate_named_npc("gate", level=3, name="Paser", motive="SECRET-PLAN")["id"]
    living = dict(enemy_id=keeper, name="Paser", already_claimed=False)
    assert m.inspect_custody(claim_for="paser") == living
    m.generate_named_npc("gate-2", level=3, name="Paser")
    with pytest.raises(ValueError, match="Ambiguous"):
        m.inspect_custody(claim_for="Paser")
    with pytest.raises(ValueError):
        m.inspect_custody(pc, claim_for=keeper)
    m.custody("hold", "confiscate", pc, item_id="pugio", target_id=keeper,
              accessible=True, reason="Inspection")
    m.adjudicate_effect("collapse", keeper, "damage", amount=400, damage_type="force",
                        reason="Roof collapse", source="hazard")
    before = m.get_campaign_snapshot()
    assert m.inspect_custody(claim_for=keeper) == dict(living, defeat_key="collapse")
    assert m.get_campaign_snapshot() == before
    m.set_current_region("italia")
    with pytest.raises(ValueError, match="No matching"):
        m.inspect_custody(claim_for=keeper)
    m.set_current_region("aegyptus")
    m.claim_named_possessions(keeper, pc, accessible=True, defeat_key="collapse")
    assert m.inspect_custody(claim_for=keeper) == dict(
        living, already_claimed=True, recipient_id=pc, remains_holder="stash:remains:" + keeper)


def test_payment_cursor_restarts_after_concurrent_earlier_fare(agent):
    from scripts.fare_page_fixture import operations

    call, _ = agent
    cid = call("create", dict(campaign_name="The ferry", starting_region="aegyptus",
                              master_seed=179))["campaign_id"]

    def turn(rev, ops, success=True):
        return call("turn", dict(turn_key=f"page-{rev}", expected_revision=rev,
                                 operations=ops), cid, success=success)

    pcs = turn(0, [dict(method="create_character", kwargs=dict(BUILD, character_name=name))
                   for name in ("Meryt", "Hori")])["result"]["results"]
    x, y = [pc["character_id"] for pc in pcs]
    turn(1, operations("different", x, y))

    def page(*, parties=(x, y), success=True, **kwargs):
        return call("read", dict(method="payment_history", args=list(parties), kwargs=kwargs),
                    cid, success=success)

    filters = dict(purpose="passage", amount_cp=1)
    first = page(**filters)["result"]
    cursor = first["next_cursor"]
    assert first["next_key"] == "crossing-09"
    end = page(cursor=cursor, **filters)["result"]
    assert [p["payment_key"] for p in end["payments"]] == ["crossing-10"]
    assert "next_cursor" not in end and "next_key" not in end
    for change in (dict(parties=(y, x)), dict(amount_cp=None), dict(purpose=None),
                   dict(after_key="crossing-09"), dict(cursor=cursor + "a")):
        assert not page(success=False, **dict(filters, cursor=cursor) | change)["ok"]

    # Another session settles the debt with a key that sorts before page one.
    fee = dict(method="pay_coins", args=["a-sunset", x, y, 1],
               kwargs=dict(purpose="passage", reason="Today's east-bank sunset crossing"))
    turn(2, [fee])
    stale = page(cursor=cursor, success=False, **filters)
    assert "Restart payment history" in stale["error"]
    old_request = dict(turn_key="late", expected_revision=2, operations=[fee])
    assert not call("turn", old_request, cid, success=False)["ok"]
    fresh = page(**filters)["result"]
    assert fresh["payments"][0]["payment_key"] == "a-sunset"
    assert fresh["balances"][x]["balance_cp"] == 28
    assert fresh["balances"][y]["balance_cp"] == 12
    remaining = page(cursor=fresh["next_cursor"], **filters)["result"]
    assert [p["payment_key"] for p in remaining["payments"]] == ["crossing-09", "crossing-10"]
    assert call("status", {}, cid)["revision"] == 3
