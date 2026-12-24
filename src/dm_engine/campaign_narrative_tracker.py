"""Campaign Narrative Tracker — manages NPCs, narrative beats, relationships, and locations.

This module provides:
- NPC registry with relationship tracking
- Narrative beat tracking for story progression
- Location tracking with status and resources
- Relationship map between NPCs
- Query methods for referencing during gameplay
"""

from __future__ import annotations

import json
from dm_engine.campaign_repository import CampaignRepository, tracker_write, tracker_read
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class NPC:
    """NPC with relationship tracking."""
    npc_id: str
    name: str
    first_met: str
    relationship_to_pc: str
    faction: str
    status: str = "active"
    last_interaction: str = ""
    notes: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "first_met": self.first_met,
            "relationship_to_pc": self.relationship_to_pc,
            "faction": self.faction,
            "status": self.status,
            "last_interaction": self.last_interaction,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, npc_id: str, data: dict[str, Any]) -> "NPC":
        return cls(
            npc_id=npc_id,
            name=data.get("name", npc_id),
            first_met=data.get("first_met", ""),
            relationship_to_pc=data.get("relationship_to_pc", ""),
            faction=data.get("faction", "unknown"),
            status=data.get("status", "active"),
            last_interaction=data.get("last_interaction", ""),
            notes=data.get("notes", [])
        )


@dataclass
class NarrativeBeat:
    """A narrative beat/event in the story."""
    beat_id: str
    date: str
    description: str
    beat_type: str
    location: str
    npcs_involved: list[str] = field(default_factory=list)
    xp_awarded: int = 0
    notes: str = ""
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "beat_id": self.beat_id,
            "date": self.date,
            "description": self.description,
            "type": self.beat_type,
            "location": self.location,
            "npcs_involved": self.npcs_involved,
            "xp_awarded": self.xp_awarded,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NarrativeBeat":
        return cls(
            beat_id=data.get("beat_id", ""),
            date=data.get("date", ""),
            description=data.get("description", ""),
            beat_type=data.get("type", ""),
            location=data.get("location", ""),
            npcs_involved=data.get("npcs_involved", []),
            xp_awarded=data.get("xp_awarded", 0),
            notes=data.get("notes", "")
        )


class CampaignNarrativeTracker:
    """Manages narrative tracking across sessions."""
    
    def __init__(self, campaign_path: Path):
        self.campaign_path = campaign_path
        self.repository=CampaignRepository(campaign_path)
        self._in_transaction=False
        self._bind_campaign(self.repository.read())

    def _bind_campaign(self,campaign):
        self.campaign=campaign
        self.npc_registry = campaign.get('npc_registry', {})
        self.narrative_beats = campaign.get('narrative_beats', [])
        self.locations = campaign.get('locations', {})
        self.relationship_map = campaign.get('relationship_map', {})

    def _save_campaign(self):
        # The surrounding operation commits once, under the repository lock.
        if not self._in_transaction:raise RuntimeError("Use a tracker mutation API")

    # NPC methods
    @tracker_read
    def get_npc(self, npc_id: str) -> NPC | None:
        """Get NPC by ID."""
        if npc_id in self.npc_registry:
            return NPC.from_dict(npc_id, self.npc_registry[npc_id])
        return None
    
    @tracker_write
    def add_npc(self, npc_id: str, npc_data: dict[str, Any]):
        """Add or update NPC."""
        self.npc_registry[npc_id] = npc_data
        self.campaign['npc_registry'] = self.npc_registry
        self._save_campaign()
    
    @tracker_write
    def update_npc_interaction(self, npc_id: str, interaction_notes: str = ""):
        """Update last interaction date and add notes."""
        if npc_id not in self.npc_registry:
            return {"error": f"NPC {npc_id} not found"}
        
        npc = self.npc_registry[npc_id]
        npc['last_interaction'] = datetime.now().strftime("%Y-%m-%d")
        
        if interaction_notes:
            if 'notes' not in npc:
                npc['notes'] = []
            npc['notes'].append(interaction_notes)
        
        self.campaign['npc_registry'] = self.npc_registry
        self._save_campaign()
        
        return npc
    
    @tracker_read
    def get_npcs_by_faction(self, faction: str) -> list[NPC]:
        """Get all NPCs in a faction."""
        npcs = []
        for npc_id, npc_data in self.npc_registry.items():
            if npc_data.get('faction') == faction:
                npcs.append(NPC.from_dict(npc_id, npc_data))
        return npcs
    
    @tracker_read
    def get_npcs_by_status(self, status: str) -> list[NPC]:
        """Get all NPCs with a specific status."""
        npcs = []
        for npc_id, npc_data in self.npc_registry.items():
            if npc_data.get('status') == status:
                npcs.append(NPC.from_dict(npc_id, npc_data))
        return npcs
    
    # Narrative beat methods
    @tracker_write
    def add_narrative_beat(self, beat: NarrativeBeat):
        """Add a narrative beat."""
        self.narrative_beats.append(beat.to_dict())
        self.campaign['narrative_beats'] = self.narrative_beats
        self._save_campaign()
    
    @tracker_read
    def get_narrative_beats(self, limit: int = 10) -> list[NarrativeBeat]:
        """Get recent narrative beats."""
        recent = self.narrative_beats[-limit:]
        return [NarrativeBeat.from_dict(beat) for beat in recent]
    
    @tracker_read
    def get_beats_by_npc(self, npc_id: str) -> list[NarrativeBeat]:
        """Get all beats involving an NPC."""
        beats = []
        for beat_data in self.narrative_beats:
            if npc_id in beat_data.get('npcs_involved', []):
                beats.append(NarrativeBeat.from_dict(beat_data))
        return beats
    
    @tracker_read
    def get_beats_by_location(self, location: str) -> list[NarrativeBeat]:
        """Get all beats at a location."""
        beats = []
        for beat_data in self.narrative_beats:
            if beat_data.get('location') == location:
                beats.append(NarrativeBeat.from_dict(beat_data))
        return beats
    
    # Location methods
    @tracker_read
    def get_location(self, location_id: str) -> dict[str, Any] | None:
        """Get location by ID."""
        return self.locations.get(location_id)
    
    @tracker_write
    def add_location(self, location_id: str, location_data: dict[str, Any]):
        """Add or update location."""
        self.locations[location_id] = location_data
        self.campaign['locations'] = self.locations
        self._save_campaign()
    
    @tracker_read
    def get_npcs_at_location(self, location_id: str) -> list[NPC]:
        """Get all NPCs at a location."""
        location = self.get_location(location_id)
        if not location:
            return []
        
        npc_ids = location.get('npcs_present', [])
        return [NPC.from_dict(npc_id, self.npc_registry[npc_id]) 
                for npc_id in npc_ids if npc_id in self.npc_registry]
    
    # Relationship methods
    @tracker_read
    def get_relationships(self, entity_id: str) -> dict[str, Any] | None:
        """Get relationships for an entity."""
        return self.relationship_map.get(entity_id)
    
    @tracker_read
    def get_allies(self, entity_id: str) -> list[str]:
        """Get allies of an entity."""
        rels = self.get_relationships(entity_id)
        return rels.get('allies', []) if rels else []
    
    @tracker_read
    def get_enemies(self, entity_id: str) -> list[str]:
        """Get enemies of an entity."""
        rels = self.get_relationships(entity_id)
        return rels.get('enemies', []) if rels else []
    
    @tracker_write
    def update_relationship(self, entity_id: str, relationship_type: str, target_id: str):
        """Add a relationship."""
        if entity_id not in self.relationship_map:
            self.relationship_map[entity_id] = {}
        
        if relationship_type not in self.relationship_map[entity_id]:
            self.relationship_map[entity_id][relationship_type] = []
        
        if target_id not in self.relationship_map[entity_id][relationship_type]:
            self.relationship_map[entity_id][relationship_type].append(target_id)
        
        self.campaign['relationship_map'] = self.relationship_map
        self._save_campaign()
    
    # Query methods for gameplay
    @tracker_read
    def get_campaign_context(self) -> dict[str, Any]:
        """Get full campaign context for DM reference."""
        return {
            "npcs": self.npc_registry,
            "narrative_beats": self.narrative_beats,
            "locations": self.locations,
            "relationships": self.relationship_map
        }
    
    @tracker_read
    def summarize_campaign(self) -> str:
        """Get a summary of the campaign state."""
        summary_lines = []
        
        # NPC summary
        summary_lines.append("NPCs:")
        for npc_id, npc_data in self.npc_registry.items():
            summary_lines.append(f"  {npc_data['name']}: {npc_data['status']} ({npc_data['faction']})")
        
        # Location summary
        summary_lines.append("\nLocations:")
        for loc_id, loc_data in self.locations.items():
            summary_lines.append(f"  {loc_data['name']}: {loc_data['status']} ({loc_data['region']})")
        
        # Recent narrative beats
        summary_lines.append("\nRecent narrative beats:")
        for beat in self.get_narrative_beats(limit=5):
            summary_lines.append(f"  {beat.date}: {beat.description}")
        
        return "\n".join(summary_lines)
