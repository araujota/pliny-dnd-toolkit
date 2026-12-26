"""The versioned JSON campaign is the live authority.

One per-save process lock, immutable legacy backup, optimistic revision check,
atomic fsync+replace. Nothing returns a committed result before disk commit.
All software writers must use this repository; external hand-edits are not
transactional and are detected when a stale client next attempts to save.
"""
from __future__ import annotations
from copy import deepcopy
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
import json
import os
import time
import hashlib

SCHEMA_VERSION = 1
class StateConflict(ValueError):
    """A stale draft or unsupported/conflicting state must be reconciled first."""

# These fields are canonical at the PC roster level. Only runtime metadata
# that has no roster equivalent survives separately. Derived actions, scores,
# equipment and slots are NOT stored twice.
PC_RUNTIME_FIELDS = ("temp_hp_effect",)
PC_SYNC = {"hp_current":"hp_current", "hp_max":"hp_max", "temp_hp":"temp_hp",
           "spell_slots":"spell_slots", "conditions":"conditions",
           "inventory":"inventory", "hit_dice_current":"hit_dice_current",
           "hit_dice_max":"hit_dice_max", "location_id":"location_id",
           "death_save_successes":"death_save_successes", "death_save_failures":"death_save_failures",
           "is_dead":"is_dead", "is_stable":"is_stable"}

def json_copy(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))

def same_json(left, right):
    """Compare JSON-native data by type and value, ignoring object key order."""
    if left != right:
        return False
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False)


def matches_turn_receipt(receipt, turn_key, expected_revision, operations):
    """Compare persisted JSON without Python's equivalence of True, 1 and 1.0."""
    if not isinstance(receipt, dict) or type(expected_revision) is not int:
        return False
    expected = dict(turn_key=turn_key, expected_revision=expected_revision,
                    revision=expected_revision + 1, operations=operations)
    actual = {key: receipt.get(key) for key in expected}
    return same_json(actual, expected)


def snapshot_digest(data):
    return hashlib.sha256(json.dumps({k:v for k,v in data.items() if k!="state_digest"},sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def migrate_campaign(raw: dict) -> dict:
    """Pure migration of the snapshot. No source write or deletion on read."""
    data = json_copy(raw)
    version = data.get("schema_version", 0)
    if type(version) is not int or not 0 <= version <= SCHEMA_VERSION:
        raise StateConflict(f"Unsupported campaign schema {version!r}")
    revision = data.get("revision", 0)
    if type(revision) is not int or revision < 0:
        raise StateConflict("Invalid campaign revision")
    data.setdefault("revision", revision)
    data["schema_version"] = SCHEMA_VERSION
    gs=data.setdefault("game_state",{})
    gs.setdefault("game_time",{"day_of_week":None,"hour":None,"season":None})
    gs.setdefault("world_flags",{})
    if version == 0:
        data.pop("state_digest",None)
        conflicts=[]
        for row in data.get("characters",{}).get("roster",[]):
            # An earlier progression guide showed characters[character_id]
            # rather than characters.roster[i]. Recover a tracker written using
            # that documented legacy path, without discarding other metadata.
            keyed=data.get("characters",{}).get(row.get("character_id"))
            if isinstance(keyed,dict) and isinstance(keyed.get("xp_tracker"),dict):
                if "xp_tracker" not in row:row["xp_tracker"]=deepcopy(keyed["xp_tracker"])
                elif row["xp_tracker"]!=keyed["xp_tracker"]:conflicts.append({"character_id":row.get("character_id"),"field":"keyed_xp_tracker","chosen":"roster"})
                keyed.pop("xp_tracker")
            # Canonical XP field. Legacy manual XP is preserved, not reset to
            # zero or retroactively awarded for old encounters.
            xp=row.get("xp_tracker")
            for alias in ("xp_total","experience_points","xp"):
                if type(row.get(alias)) is int and row[alias]>=0:
                    if xp is None:xp={"character_id":row.get("character_id"),"xp_total":row[alias],"level":row.get("character_level",1),"history":[]};row["xp_tracker"]=xp
                    elif isinstance(xp,dict) and xp.get("xp_total")!=row[alias]:conflicts.append({"character_id":row.get("character_id"),"field":alias,"chosen":"xp_tracker"})
                    if isinstance(xp,dict):row.pop(alias)
            old=row.pop("combat_state",None)
            if not isinstance(old,dict): continue
            for target, source in PC_SYNC.items():
                if source in old:
                    if target not in row:
                        row[target]=deepcopy(old[source])
                    elif row[target]!=old[source]:
                        conflicts.append({"character_id":row.get("character_id"),"field":target,"chosen":"roster"})
            for target,source in {"equipment":"equipment","spells":"known_spells","ability_scores":"ability_scores","character_level":"level","character_subclass":"subclass_id","character_class":"class_id","character_race":"race_id"}.items():
                if target not in row and source in old:row[target]=deepcopy(old[source])
            runtime=row.setdefault("combat_runtime",{})
            for field in PC_RUNTIME_FIELDS:
                if field in old.get("profile",{}):runtime.setdefault(field,old["profile"][field])
            # The untouched original (including all former cached/unknown data)
            # is durably backed up by the repository before its first write.
        if conflicts: data.setdefault("migration",{})["legacy_pc_conflicts"]=conflicts
    else:
        if any("combat_state" in row for row in data.get("characters",{}).get("roster",[])):
            raise StateConflict("A versioned save contains an obsolete combat_state cache; reload with the current engine")
    return data

@contextmanager
def _lock(path: Path):
    # Lock a stable sibling, not the changing inode of the snapshot.
    path.parent.mkdir(parents=True,exist_ok=True)
    with open(path,"a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0,os.SEEK_END)
            if f.tell()==0: f.write(b"0");f.flush()
            while True:
                try: f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);break
                except OSError:time.sleep(.05)
            try:yield
            finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX)
            try:yield
            finally:fcntl.flock(f.fileno(),fcntl.LOCK_UN)

def _atomic_bytes(path: Path, contents: bytes):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=None
    try:
        with NamedTemporaryFile(mode="wb",dir=path.parent,prefix=".campaign-",delete=False) as f:
            temp=Path(f.name);f.write(contents);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
        # On POSIX the directory entry must be synced too. Not available on all
        # filesystems; a failure AFTER replace must not falsely report rollback.
        if os.name!="nt":
            try:
                fd=os.open(path.parent,os.O_RDONLY)
                try:os.fsync(fd)
                finally:os.close(fd)
            except OSError:pass
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def validate_campaign(data):
    roster=data.get("characters",{}).get("roster",[])
    ids=[r.get("character_id") for r in roster]
    if any(not isinstance(i,str) or not i for i in ids) or len(ids)!=len(set(ids)):
        raise StateConflict("Campaign contains missing or duplicate character IDs; original save preserved")
    active=data.get("characters",{}).get("active_character_id")
    if active is not None and active not in ids:raise StateConflict("Active character ID is not in roster")
    transferred=[r.get("character_id") for r in data.get("characters",{}).get("retired_characters",[])
                 if isinstance(r,dict) and r.get("status")=="transferred"]
    if any(not isinstance(i,str) or not i for i in transferred) or len(transferred)!=len(set(transferred)) or set(ids)&set(transferred):
        raise StateConflict("Transferred characters must remain separate from the active roster")
    if any("combat_state" in r for r in roster):raise StateConflict("Obsolete duplicated combat state")
    for row in roster:
        if "hp_current" in row and "hp_max" in row:
            hp,maximum=row['hp_current'],row['hp_max']
            if type(hp)is not int or type(maximum)is not int or not 0<=hp<=maximum:raise StateConflict("Invalid persisted HP")

class CampaignRepository:
    def __init__(self, path: Path | str, *, expected_id: str | None = None):
        self.expected_id = expected_id
        self.path=Path(path)
        self.lock_path=self.path.parent/".locks"/(self.path.name+".lock")
    def _read_identity(self):
        if self.expected_id is not None and self.path.is_symlink():
            raise StateConflict("Campaign selection cannot follow a symbolic link")
        content = self.path.read_bytes()
        raw = json.loads(content)
        if self.expected_id is not None and (not isinstance(raw, dict)
                                             or raw.get("campaign_id") != self.expected_id):
            raise StateConflict("Campaign ID does not match the selected file")
        return content, raw

    def listing_record(self):
        """Read a single atomic snapshot without migration, binding or config changes."""
        return self._read_identity()[1]

    def _read(self):
        content, raw = self._read_identity()
        if raw.get("schema_version")==SCHEMA_VERSION and raw.get("state_digest")!=snapshot_digest(raw):
            raise StateConflict("Campaign file changed outside a committed transaction; preserve the file and reconcile the external edit")
        return content,raw,migrate_campaign(raw)
    def read(self):
        with _lock(self.lock_path):
            current=self._read()[2]
            if current.get("retired_transfer"):
                raise StateConflict("Campaign retired for offline migration")
            return current
    def create(self, data):
        with _lock(self.lock_path):
            if self.path.exists():raise StateConflict("Campaign already exists")
            data=migrate_campaign(data);validate_campaign(data)
            data["state_digest"]=snapshot_digest(data)
            self._write(data);return json_copy(data)
    def _write(self,data):
        _atomic_bytes(self.path,json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False).encode("utf-8"))
    def transact(self, mutation, *, baseline=None, draft=None, multiplayer=False):
        """mutation receives the fresh draft, may return a detached result.

        When old callers explicitly modify a manager's local snapshot, compare
        the entire baseline (not just revision) before using that draft. Other
        writers' committed changes are never silently overwritten.
        """
        with _lock(self.lock_path):
            contents,raw,current=self._read()
            if current.get("retired_transfer"):
                raise StateConflict("Campaign retired for offline migration")
            if current.get("multiplayer",{}).get("enabled") and not multiplayer:
                raise StateConflict("Multiplayer is active; use the host connector and sealed decision windows")
            if draft is not None and multiplayer:
                raise StateConflict("Multiplayer requires explicit committed operations")
            if draft is not None:
                if baseline is None or not same_json(json_copy(baseline), current):
                    raise StateConflict("Campaign changed since local edits; reload and retry the intended mutation")
                working=json_copy(draft)
            else:working=deepcopy(current)
            result=mutation(working)
            working=json_copy(working)
            if (working.get("campaign_id") != current.get("campaign_id")
                    or type(working.get("revision")) is not int or working["revision"] != current["revision"]
                    or type(working.get("schema_version")) is not int or working["schema_version"] != SCHEMA_VERSION):
                raise StateConflict("Mutation cannot change campaign identity/schema/revision")
            if working.get("state_digest")!=current.get("state_digest"):raise StateConflict("Mutation cannot change state digest")
            validate_campaign(working)
            if not same_json(working, current) or raw.get("schema_version",0)!=SCHEMA_VERSION or "state_digest" not in raw:
                if raw.get("schema_version",0)!=SCHEMA_VERSION:
                    backup=self.path.parent/".legacy-backups"/(self.path.name+".v0")
                    if backup.exists() and backup.read_bytes()!=contents:
                        raise StateConflict("Existing migration backup differs; original save untouched")
                    if not backup.exists():_atomic_bytes(backup,contents)
                working["revision"]=current["revision"]+1
                working["last_session_date"]=datetime.now(timezone.utc).isoformat()
                working["state_digest"]=snapshot_digest(working)
                self._write(working)
            return working,deepcopy(result)


def tracker_write(method):
    """Compatibility trackers are facades over the exact same transaction."""
    from functools import wraps
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        if self._in_transaction:return method(self,*args,**kwargs)
        old=self.campaign
        def change(working):
            self._bind_campaign(working);self._in_transaction=True
            try:return method(self,*args,**kwargs)
            finally:self._in_transaction=False
        try:state,result=self.repository.transact(change)
        except BaseException:self._bind_campaign(old);raise
        self._bind_campaign(state);return result
    return wrapped


def tracker_read(method):
    from functools import wraps
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        if not self._in_transaction:self._bind_campaign(self.repository.read())
        return method(self,*args,**kwargs)
    return wrapped
