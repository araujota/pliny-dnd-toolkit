"""Local gate and transactional fault checks, independent of any relay service."""
from pathlib import Path
import shutil
from copy import deepcopy
import pytest
from campaign_mode_manager import CampaignModeManager
from dm_engine.multiplayer_host import Host
from dm_engine.campaign_repository import StateConflict
from dm_engine.campaign_state_tracker import CampaignStateTracker

ROOT=Path(__file__).resolve().parents[1]
ALLOC={"method":"standard_array","base_scores":dict(zip(("strength","dexterity","constitution","intelligence","wisdom","charisma"),(15,14,13,12,10,8)))}


class FakeRelay:
    room_id="fake-room"
    def __init__(self):self.data=None;self.calls=[]
    def call(self,op,**p):
        self.calls.append(op)
        if op=="register":
            if not self.data:self.data={"roomId":self.room_id,"code":p["code"],"seats":[{"id":"owner","characterId":p["characterId"],"name":p["name"],"state":"active"}],"window":None}
        elif op=="open":
            if self.data["window"] is None:self.data["window"]={"windowId":p["windowId"],"baseRevision":p["revision"],"state":"collecting","required":[{"id":s["id"],"characterId":s["characterId"],"name":s["name"]} for s in self.data["seats"] if s["id"] in p["required"]],"responses":[]}
        elif op=="ownerReply":
            self.data["window"].update(state="sealed",responses=[{"seatId":"owner","text":p["text"]}])
        elif op=="publish":self.data["window"].update(state="published",outcome=p["outcome"])
        elif op!="status":raise AssertionError(op)
        return deepcopy(self.data)


@pytest.fixture
def setup(tmp_path):
    shutil.copytree(ROOT/"data",tmp_path/"data")
    shutil.copytree(ROOT/"campaigns/templates",tmp_path/"campaigns/templates")
    m=CampaignModeManager(tmp_path);m.create_campaign("Solo",master_seed=79)
    p=m.create_character("Owner","miles","romani",ability_scores=ALLOC,equipment=["gladius"])
    r=FakeRelay();h=Host(m,r)
    return m,p,h,r


def test_solo_then_host_guard_and_commit_fault(setup,monkeypatch):
    m,p,h,r=setup
    m.set_world_flag("solo",True);assert r.calls==[]
    original=m.get_campaign_snapshot()
    h.enable(p["character_id"])
    current=m.get_campaign_snapshot()
    assert current["game_state"]==original["game_state"]
    path=m._repository().path
    before=path.read_bytes()
    with pytest.raises(StateConflict,match="Multiplayer"):
        m.update_character_hp(p["character_id"],1,reason="Bypass")
    tracker=CampaignStateTracker(path)
    with pytest.raises(StateConflict,match="Multiplayer"):
        tracker.update_hp(p["character_id"],1)
    assert path.read_bytes()==before
    h.open("opening","What do you do?")
    rev=m.get_campaign_snapshot()["revision"]
    ops=[{"method":"set_world_flag","args":["opened",True]}]
    with pytest.raises(StateConflict,match="Wait"):
        h.step("opening","one",rev,ops)
    h.owner_reply("opening","Inspect the door")
    base=path.read_bytes()
    # Misbound or changed sealed decision must never authorize local state.
    r.data["window"]["required"][0]["characterId"]="wrong"
    with pytest.raises(StateConflict,match="mapping"):
        h.step("opening","one",rev,ops)
    r.data["window"]["required"][0]["characterId"]=p["character_id"]
    real=__import__("os").replace
    def fail(src,dst):
        if Path(dst)==path:raise OSError("commit failed")
        return real(src,dst)
    with monkeypatch.context() as patch:
        patch.setattr("os.replace",fail)
        with pytest.raises(OSError):
            h.step("opening","one",rev,ops)
    assert path.read_bytes()==base and m.get_turn_receipt("mp:opening:one") is None
    receipt=h.step("opening","one",rev,ops)
    assert h.step("opening","one",rev,ops)["already_applied"]
    with pytest.raises(StateConflict,match="different"):
        h.step("opening","one",rev,[{"method":"set_world_flag","args":["changed",True]}])
    assert m.get_campaign_snapshot()["revision"]==receipt["revision"]
    h.publish("opening","The door opens.")
    assert h.publish("opening","The door opens.")["window"]["state"]=="published"
    assert m.get_campaign_snapshot()["game_state"]["world_flags"]=={"solo":True,"opened":True}


def test_enable_rejects_active_dungeon_without_relay(setup):
    m,p,h,r=setup
    m.generate_dungeon("site",type_id="italia_dungeon",size="small")
    m.enter_dungeon("site")
    before=m.get_campaign_snapshot()
    with pytest.raises(StateConflict,match="Regroup"):
        h.enable(p["character_id"])
    assert r.calls==[] and m.get_campaign_snapshot()==before


def test_sale_receipt_reports_actual_credited_denominations(setup):
    m,p,h,r=setup
    m.claim_container_loot("payment","small_chest")
    m.buy_item("grain_sack",0)
    before=m.get_campaign_snapshot()["characters"]["roster"][0]["wealth"]["coins"]
    result=m.sell_item("grain_sack",50,haggle=False)
    after=m.get_campaign_snapshot()["characters"]["roster"][0]["wealth"]["coins"]
    assert result["coins_received"]=={"as":2,"denarius":3}
    assert {k: after.get(k,0)-before.get(k,0) for k in result["coins_received"]}==result["coins_received"]
    assert result["total_received_cp"]==50


def test_new_ranged_build_has_ammo_but_explicit_stock_and_opt_out_are_respected(setup):
    m,p,h,r=setup
    archer=m.create_character("Archer","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"])
    assert {"item_id":"arrow_bundle_unit","quantity":20} in archer["inventory"]
    specified=m.create_character("Scout","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"],inventory=[{"item_id":"arrow_bundle_unit","quantity":3}])
    assert [i for i in specified["inventory"] if i["item_id"]=="arrow_bundle_unit"]==[{"item_id":"arrow_bundle_unit","quantity":3}]
    no_ammo=m.create_character("Unloaded","sagittarius","romani",ability_scores=ALLOC,equipment=["arcus_compositus"],starting_ammo=False)
    assert not any(i["item_id"]=="arrow_bundle_unit" for i in no_ammo["inventory"])
