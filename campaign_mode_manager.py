"""
Campaign Mode Manager for Pliny Historical Campaign Setting
Handles entering/exiting campaign mode, saving/loading campaign state, character persistence, and story state management.
"""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any

# Import ability score allocation module
from dm_engine.ability_allocation import AbilityScoreAllocator


# Valid rules versions (change: pliny-5e-retrofit, task 6.2):
# - 1.x: legacy data (standard 5e classes, no Pliny renames/languages)
# - 2.0.0-pliny: full Pliny retrofit roster
VALID_RULES_VERSIONS = {"1.0", "1.1", "2.0.0-pliny"}
DEFAULT_RULES_VERSION = "2.0.0-pliny"


class PlinyClassRoster:
    """Loads and validates the Pliny-adapted class roster from data/rules/classes.json.

    Change: pliny-5e-retrofit (design D1): renames are presentation-layer;
    every Pliny class maps 1:1 onto a 5e base class via base_id.
    """

    # Plain 5e class names remain accepted for backward compatibility.
    BASE_5E_CLASSES = {
        "barbarian", "bard", "cleric", "druid", "fighter", "monk",
        "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard",
        "artificer", "expert",
    }

    def __init__(self, rules_dir: Path | str | None = None):
        if rules_dir is None:
            rules_dir = Path(__file__).parent / "data" / "rules"
        self._rules_dir = Path(rules_dir)
        self._classes: Dict[str, Dict[str, Any]] = {}
        self._base_ids: Dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        path = self._rules_dir / "classes.json"
        if not path.exists():
            # Roster optional: manager works without it (backward compat).
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        for section in ("classes", "new_classes"):
            for cid, cdef in data.get(section, {}).items():
                base_id = cdef.get("base_id")
                if base_id not in self.BASE_5E_CLASSES:
                    raise ValueError(
                        f"Class '{cid}' has invalid base_id '{base_id}' "
                        f"(must be a 5e base class)"
                    )
                self._classes[cid] = cdef
                self._base_ids[cid] = base_id

    def resolve(self, class_id: str) -> Dict[str, Any] | None:
        """Return the class definition for a Pliny class id, or None if unknown."""
        return self._classes.get(class_id.lower())

    def base_id_for(self, class_id: str) -> str | None:
        """Return the 5e base class id for a Pliny class id, or None."""
        return self._base_ids.get(class_id.lower())

    def is_valid(self, class_id: str) -> bool:
        """True if class_id is a known Pliny class or a plain 5e base class."""
        cid = class_id.lower()
        return cid in self._classes or cid in self.BASE_5E_CLASSES

    def display_name(self, class_id: str) -> str:
        """Display name for a class id (Pliny name or the input itself)."""
        cdef = self._classes.get(class_id.lower())
        return cdef["display_name"] if cdef else class_id


class PlinyLanguageRoster:
    """Loads the Pliny setting language roster from data/rules/languages.json.

    Change: pliny-5e-retrofit (design D8): real historical languages replace
    generic 5e 'Common'. Starting languages are assigned by culture.
    """

    # Starting tier by culture (design D8): cultures with lingua franca status
    # start fluent; others start conversational.
    CULTURE_STARTING_TIER = {
        "romani": "fluent",      # Latin: lingua franca of the West
        "latini": "fluent",      # Latin: native
        "graeci": "fluent",      # Greek: lingua franca of the East
        "aegyptii": "conversational",  # Egyptian: local sacred language
        "galli": "conversational",     # Gaulish: local language
        "belgae": "conversational",    # Gaulish: local language
        "germani": "conversational",   # Germanic: local language
        "britanni": "conversational",  # British Celtic: local language
        "parthi": "conversational",    # Parthian/Aramaic: local languages
        "samnites": "conversational",  # Oscan: local language
        "etrusci": "conversational",   # Etruscan: local language (dead, inscriptions only)
        "gymnosophistae": "conversational",  # Sanskrit: local language
    }

    def __init__(self, rules_dir: Path | str | None = None):
        if rules_dir is None:
            rules_dir = Path(__file__).parent / "data" / "rules"
        self._rules_dir = Path(rules_dir)
        self._languages: Dict[str, Dict[str, Any]] = {}
        self._culture_languages: Dict[str, List[str]] = {}
        self._load()

    def _load(self) -> None:
        path = self._rules_dir / "languages.json"
        if not path.exists():
            # Roster optional: manager works without it (backward compat).
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        for lid, ldef in data.get("languages", {}).items():
            self._languages[lid] = ldef
            for culture in ldef.get("cultures", []):
                self._culture_languages.setdefault(culture, []).append(lid)

    def languages_for_culture(self, culture_id: str) -> List[Dict[str, Any]]:
        """Return starting language entries for a culture.

        Each entry: {language_id, tier, weeks_studied: 0}.
        Unknown cultures get an empty list.
        """
        culture_id = culture_id.lower()
        lang_ids = self._culture_languages.get(culture_id, [])
        tier = self.CULTURE_STARTING_TIER.get(culture_id, "conversational")
        return [
            {"language_id": lid, "tier": tier, "weeks_studied": 0}
            for lid in lang_ids
        ]

    def resolve(self, language_id: str) -> Dict[str, Any] | None:
        """Return the language definition for an id, or None if unknown."""
        return self._languages.get(language_id.lower())

    def is_valid(self, language_id: str) -> bool:
        """True if language_id is a known Pliny language."""
        return language_id.lower() in self._languages

    def display_name(self, language_id: str) -> str:
        """Display name for a language id."""
        ldef = self._languages.get(language_id.lower())
        return ldef["display_name"] if ldef else language_id


class CampaignModeManager:
    """Manages campaign mode entry/exit and state persistence."""
    
    def __init__(self, dm_engine_dir: Path = None):
        """Initialize campaign mode manager.
        
        Args:
            dm_engine_dir: Path to dm-engine directory. Defaults to the checkout containing this module
        """
        if dm_engine_dir is None:
            dm_engine_dir = Path(__file__).resolve().parent
        
        self.dm_engine_dir = dm_engine_dir = Path(dm_engine_dir)
        self.campaigns_dir = dm_engine_dir / "campaigns"
        self.templates_dir = self.campaigns_dir / "templates"
        self.config_file = dm_engine_dir / "campaign_mode_config.json"
        
        # Ensure directories exist
        self.campaigns_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(exist_ok=True)
        
        # Load configuration
        self.config = self._load_config()
        
        # Current state
        self.active_campaign_id = None
        self.active_campaign = None
        self.active_character_id = None
        self.active_character = None

        # Pliny class roster (optional; None if classes.json absent)
        try:
            self.class_roster = PlinyClassRoster(self.dm_engine_dir / "data" / "rules")
        except (ValueError, OSError):
            self.class_roster = None

        # Pliny language roster (optional; None if languages.json absent)
        try:
            self.language_roster = PlinyLanguageRoster(self.dm_engine_dir / "data" / "rules")
        except (ValueError, OSError):
            self.language_roster = None
    
    def _load_config(self) -> Dict[str, Any]:
        """Load campaign mode configuration."""
        if self.config_file.exists():
            return json.loads(self.config_file.read_text(encoding='utf-8'))
        example = self.config_file.with_name("campaign_mode_config.example.json")
        if example.exists():
            return json.loads(example.read_text(encoding="utf-8"))
        # Default config structure
        return {
            "campaign_state": {
                "available_campaigns": [],
                "current_campaign_id": None
            }
        }
    
    def _save_config(self):
        """Save campaign mode configuration."""
        self.config_file.write_text(
            json.dumps(self.config, indent=2, ensure_ascii=False),
            encoding='utf-8'
        )
    
    def enter_mode(self, campaign_id: Optional[str] = None) -> Dict[str, Any]:
        """Enter Pliny Historical Campaign mode.
        
        Args:
            campaign_id: Optional campaign ID to load. If None, loads most recent campaign.
            
        Returns:
            Campaign state dictionary
        """
        if campaign_id:
            return self._load_campaign(campaign_id)
        else:
            # Load most recent campaign
            return self._load_most_recent_campaign()
    
    def exit_mode(self, save: bool = True) -> Dict[str, Any]:
        """Exit Pliny Historical Campaign mode.
        
        Args:
            save: Whether to save current state before exiting
            
        Returns:
            Exit summary
        """
        if save and self.active_campaign:
            self.save_campaign()
        
        exit_summary = {
            "mode": "pliny_historical_campaign",
            "status": "exited",
            "campaign_id": self.active_campaign_id,
            "campaign_name": self.active_campaign.get("campaign_name") if self.active_campaign else None,
            "character_id": self.active_character_id,
            "character_name": self.active_character.get("character_name") if self.active_character else None,
            "exit_time": datetime.now().isoformat()
        }
        
        # Clear active state
        self.active_campaign_id = None
        self.active_campaign = None
        self.active_character_id = None
        self.active_character = None
        
        return exit_summary
    
    def create_campaign(self, campaign_name: str, campaign_description: str = "", **kwargs) -> Dict[str, Any]:
        """Create a new campaign.
        
        Args:
            campaign_name: Name of the campaign
            campaign_description: Description of the campaign
            **kwargs: Additional campaign settings
            
        Returns:
            Created campaign dictionary
        """
        # Load campaign template
        template_file = self.templates_dir / "campaign_template.json"
        campaign = json.loads(template_file.read_text(encoding='utf-8'))
        
        # Generate campaign ID with uniqueness suffix (skill pitfall: same-second collisions)
        import uuid
        campaign_id = f"campaign_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        
        # Set campaign data
        campaign["campaign_id"] = campaign_id
        campaign["campaign_name"] = campaign_name
        campaign["campaign_description"] = campaign_description
        campaign["created_date"] = datetime.now().isoformat()
        campaign["last_session_date"] = datetime.now().isoformat()
        
        # Apply kwargs
        for key, value in kwargs.items():
            if key in campaign["settings"]:
                campaign["settings"][key] = value

        # Rules version (change: pliny-5e-retrofit, task 6.2):
        # campaigns declare which rules data they use; default is Pliny retrofit.
        rules_version = campaign["settings"].get("rules_version", DEFAULT_RULES_VERSION)
        if rules_version not in VALID_RULES_VERSIONS:
            raise ValueError(
                f"Invalid rules_version '{rules_version}'. "
                f"Valid versions: {sorted(VALID_RULES_VERSIONS)}"
            )
        campaign["settings"]["rules_version"] = rules_version

        # Ensure game_time and world_flags exist (task 7.1 — backward compat for old templates)
        if "game_time" not in campaign.get("game_state", {}):
            campaign["game_state"]["game_time"] = {"day_of_week": None, "hour": None, "season": None}
        if "world_flags" not in campaign.get("game_state", {}):
            campaign["game_state"]["world_flags"] = {}

        # Stable seed for agent-facing game draws; explicit seeds support replays.
        from secrets import randbits
        master_seed = kwargs.get("master_seed")
        if master_seed is None:
            master_seed = randbits(32)
        if type(master_seed) is not int or not 0 <= master_seed < 2**32:
            raise ValueError("master_seed must be a 32-bit nonnegative integer")
        campaign["game_state"]["master_seed"] = master_seed

        # Save campaign
        self._write_campaign(campaign)
        
        # Update config
        self.config["campaign_state"]["available_campaigns"].append(campaign_id)
        self.config["campaign_state"]["current_campaign_id"] = campaign_id
        self._save_config()
        
        # Set as active
        self.active_campaign_id = campaign_id
        self.active_campaign = campaign
        self.active_character_id = None
        self.active_character = None
        
        return campaign
    
    def _load_campaign(self, campaign_id: str) -> Dict[str, Any]:
        """Load a campaign by ID.
        
        Args:
            campaign_id: Campaign ID to load
            
        Returns:
            Campaign dictionary
        """
        if not campaign_id or Path(campaign_id).name != campaign_id or "/" in campaign_id or "\\" in campaign_id:
            raise ValueError("Invalid campaign ID")
        campaign_file = self.campaigns_dir / f"{campaign_id}.json"
        
        if not campaign_file.exists():
            raise ValueError(f"Campaign {campaign_id} not found")
        
        campaign = json.loads(campaign_file.read_text(encoding='utf-8'))
        
        # Backfill game_time and world_flags for campaigns created before the retrofit
        if "game_time" not in campaign.get("game_state", {}):
            campaign["game_state"]["game_time"] = {"day_of_week": None, "hour": None, "season": None}
        if "world_flags" not in campaign.get("game_state", {}):
            campaign["game_state"]["world_flags"] = {}

        self.active_campaign_id = campaign_id
        self.active_campaign = campaign
        
        # Restore the saved active character, never retain another campaign's character.
        self.active_character_id = campaign.get("characters", {}).get("active_character_id")
        self.active_character = next((c for c in campaign.get("characters", {}).get("roster", [])
                                      if c.get("character_id") == self.active_character_id), None)
        if self.active_character is None:
            self.active_character_id = None

        # Update config
        self.config["campaign_state"]["current_campaign_id"] = campaign_id
        self._save_config()
        
        return campaign
    
    def _load_most_recent_campaign(self) -> Dict[str, Any]:
        """Load the most recent campaign.
        
        Returns:
            Campaign dictionary
        """
        # Find all campaign files
        campaign_files = list(self.campaigns_dir.glob("campaign_*.json"))
        
        if not campaign_files:
            raise ValueError("No campaigns found. Create a campaign first.")
        
        # Sort by modification time, get most recent
        most_recent = max(campaign_files, key=lambda f: f.stat().st_mtime)
        campaign_id = most_recent.stem
        
        return self._load_campaign(campaign_id)
    
    def _write_campaign(self, campaign: dict) -> Path:
        """Replace a complete JSON save atomically (single writer per campaign)."""
        from tempfile import NamedTemporaryFile
        campaign_file = self.campaigns_dir / f"{campaign['campaign_id']}.json"
        temp_path = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.campaigns_dir,
                                    prefix=".campaign-", delete=False) as fp:
                temp_path = Path(fp.name)
                json.dump(campaign, fp, ensure_ascii=False, indent=2)
                fp.flush()
                os.fsync(fp.fileno())
            os.replace(temp_path, campaign_file)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
        return campaign_file

    def save_campaign(self):
        """Save current campaign state."""
        if not self.active_campaign:
            raise ValueError("No active campaign to save")
        
        self.active_campaign["last_session_date"] = datetime.now().isoformat()
        campaign_file = self._write_campaign(self.active_campaign)

        return campaign_file
    
    def list_campaigns(self) -> List[Dict[str, Any]]:
        """List all available campaigns.
        
        Returns:
            List of campaign summaries
        """
        campaign_files = list(self.campaigns_dir.glob("campaign_*.json"))
        campaigns = []
        
        for campaign_file in campaign_files:
            campaign = json.loads(campaign_file.read_text(encoding='utf-8'))
            campaigns.append({
                "campaign_id": campaign["campaign_id"],
                "campaign_name": campaign["campaign_name"],
                "campaign_description": campaign["campaign_description"],
                "created_date": campaign["created_date"],
                "last_session_date": campaign["last_session_date"],
                "session_count": campaign["game_state"]["session_count"],
                "character_count": len(campaign["characters"]["roster"])
            })
        
        return campaigns
    
    def create_character(self, character_name: str, character_class: str, character_race: str, **kwargs) -> Dict[str, Any]:
        """Create a new character in the active campaign.
        
        Args:
            character_name: Name of the character
            character_class: Character class
            character_race: Character race
            **kwargs: Additional character properties
            
        Returns:
            Created character dictionary
            
        Raises:
            ValueError: If ability score allocation is invalid or incomplete
        """
        if not self.active_campaign:
            raise ValueError("No active campaign. Enter a campaign first.")

        if self.active_campaign["game_state"].get("active_dungeon"):
            raise ValueError("Exit the dungeon before creating another character")
        # Rules-version-aware class validation (change: pliny-5e-retrofit, task 6.2):
        # - 2.0.0-pliny campaigns: Pliny class ids + 5e base names accepted
        # - 1.x campaigns: only standard 5e class names (legacy data)
        rules_version = self.active_campaign.get("settings", {}).get(
            "rules_version", DEFAULT_RULES_VERSION
        )

        if rules_version == DEFAULT_RULES_VERSION:
            # Pliny retrofit: validate against Pliny roster (or plain 5e names)
            if self.class_roster and not self.class_roster.is_valid(character_class):
                raise ValueError(
                    f"Unknown character class '{character_class}'. "
                    f"Use a Pliny class id or a 5e base class name."
                )
        else:
            # Legacy 1.x: only standard 5e class names
            legacy_classes = {
                "barbarian", "bard", "cleric", "druid", "fighter", "monk",
                "paladin", "ranger", "rogue", "sorcerer", "warlock", "wizard",
            }
            if character_class.lower() not in legacy_classes:
                raise ValueError(
                    f"Unknown character class '{character_class}'. "
                    f"Use a 5e base class name (legacy rules version)."
                )
        
        # Load character template
        template_file = self.templates_dir / "character_template.json"
        character = json.loads(template_file.read_text(encoding='utf-8'))
        
        # Generate character ID
        from uuid import uuid4
        character_id = f"char_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"
        
        # Set character data
        character["character_id"] = character_id
        character["character_name"] = character_name
        character["character_class"] = character_class
        character["character_race"] = character_race
        character["created_date"] = datetime.now().isoformat()
        character["last_played_date"] = datetime.now().isoformat()
        
        # Record the 5e base class mapping for Pliny classes (design D1)
        if self.class_roster:
            base_id = self.class_roster.base_id_for(character_class)
            if base_id:
                character["class_base_id"] = base_id
                character["class_display_name"] = self.class_roster.display_name(character_class)
        
        # Assign starting languages based on culture (design D8).
        # Only for Pliny-version campaigns; legacy campaigns skip this.
        if self.language_roster and rules_version == DEFAULT_RULES_VERSION:
            starting_languages = self.language_roster.languages_for_culture(character_race)
            character["languages"] = starting_languages
        
        # An optional narrative pact can be saved for any character. Class
        # eligibility, spell acquisition and feature activation remain separate.
        if kwargs.get("patron_id"):
            if rules_version != DEFAULT_RULES_VERSION:
                raise ValueError("Regional patrons require the Pliny rules version")
            try:
                self.get_world_catalog().lookup("patron", kwargs["patron_id"])
            except KeyError:
                raise ValueError(f"Unknown patron: {kwargs['patron_id']}") from None
            character["patron_id"] = kwargs["patron_id"]

        if kwargs.get("character_subclass") is not None:
            from dm_engine.actor_factory import ActorFactory
            factory=ActorFactory(self.dm_engine_dir / "data")
            builder_class=character_class
            if builder_class not in factory.generation["classes"]:
                builder_class=next((cid for cid in factory.generation["classes"] if factory.world.lookup("class",cid).get("base_id")==character_class),None)
            sub=kwargs["character_subclass"]
            if not builder_class or sub not in factory.world.lookup("subclass",builder_class) or kwargs.get("character_level",1)<factory.subclass_unlock(builder_class,sub):
                raise ValueError("Unknown or locked character subclass")
            character["character_subclass"]=sub

        # Apply kwargs
        for key, value in kwargs.items():
            if key in character:
                character[key] = value
            elif key in character["ability_scores"]:
                character["ability_scores"][key] = value
        
        # NEW: Ability score allocation enforcement
        # Check if ability scores were allocated via kwargs
        ability_scores_provided = 'ability_scores' in kwargs
        
        if not ability_scores_provided:
            raise ValueError(
                "Ability scores must be allocated during character creation. "
                "Provide ability_scores dict with 'method' ('point_buy' or 'standard_array') "
                "and 'base_scores' dict."
            )
        
        # Extract allocation data from kwargs
        allocation_data = kwargs.get('ability_scores', {})
        method = allocation_data.get('method')
        base_scores = allocation_data.get('base_scores', {})
        
        if method not in ('point_buy', 'standard_array'):
            raise ValueError(
                f"Invalid allocation method '{method}'. "
                f"Must be 'point_buy' or 'standard_array'."
            )
        
        # Validate allocation
        allocator = AbilityScoreAllocator(self.dm_engine_dir / "data" / "rules" / "progression.json")
        
        if method == 'point_buy':
            is_valid, error = allocator.validate_point_buy(base_scores)
            if not is_valid:
                raise ValueError(f"Point-buy validation failed: {error}")
        else:  # standard_array
            is_valid, error = allocator.validate_standard_array(base_scores)
            if not is_valid:
                raise ValueError(f"Standard array validation failed: {error}")
        
        # Calculate final scores with racial/class bonuses
        final_scores = allocator.calculate_final_scores(base_scores, character_race, character_class)
        
        # Apply final scores to character
        character["ability_scores"] = final_scores
        
        # Create audit trail
        audit = allocator.create_allocation_audit(method, base_scores, character_race, character_class, final_scores)
        
        # Store audit trail in campaign
        if 'ability_score_allocation' not in self.active_campaign:
            self.active_campaign['ability_score_allocation'] = {}
        self.active_campaign['ability_score_allocation'][character_id] = audit
        
        # Add to campaign roster
        self.active_campaign["characters"]["roster"].append(character)
        self.active_campaign["characters"]["active_character_id"] = character_id
        
        # Save campaign
        self.save_campaign()
        
        # Set as active character
        self.active_character_id = character_id
        self.active_character = character
        
        return character
    
    def set_active_character(self, character_id: str):
        """Set active character.
        
        Args:
            character_id: Character ID to set as active
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        cursor=self.active_campaign["game_state"].get("active_dungeon")
        if cursor and character_id not in self.active_campaign["game_state"]["mechanical_dungeons"][cursor["key"]]["party_ids"]:
            raise ValueError("Cannot switch to a character outside the dungeon party")
        # Find character in roster
        for character in self.active_campaign["characters"]["roster"]:
            if character["character_id"] == character_id:
                self.active_campaign["characters"]["active_character_id"] = character_id
                self.active_character_id = character_id
                self.active_character = character
                self.save_campaign()
                return
        
        raise ValueError(f"Character {character_id} not found in roster")
    
    def add_session(self, session_summary: str, location: str = None, **kwargs) -> Dict[str, Any]:
        """Add a new session to the campaign.
        
        Args:
            session_summary: Summary of the session
            location: Location of the session
            **kwargs: Additional session properties
            
        Returns:
            Created session dictionary
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        # Load session template
        template_file = self.templates_dir / "session_template.json"
        session = json.loads(template_file.read_text(encoding='utf-8'))
        
        # Generate session ID
        from uuid import uuid4
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"
        
        # Set session data
        session["session_id"] = session_id
        session["session_number"] = self.active_campaign["game_state"]["session_count"] + 1
        session["session_date"] = datetime.now().isoformat()
        session["location"] = location
        session["summary"] = session_summary
        
        # Apply kwargs
        for key, value in kwargs.items():
            if key in session:
                session[key] = value
        
        # Add to campaign
        if "session_history" not in self.active_campaign:
            self.active_campaign["session_history"] = []
        self.active_campaign["session_history"].append(session)
        
        # Update game state
        self.active_campaign["game_state"]["session_count"] += 1
        self.active_campaign["last_session_date"] = datetime.now().isoformat()
        
        # Save campaign
        self.save_campaign()
        
        return session
    
    def get_campaign_status(self) -> Dict[str, Any]:
        """Get current campaign status.
        
        Returns:
            Campaign status dictionary
        """
        if not self.active_campaign:
            return {
                "mode": "pliny_historical_campaign",
                "status": "inactive",
                "message": "No active campaign. Enter a campaign first."
            }
        
        return {
            "mode": "pliny_historical_campaign",
            "status": "active",
            "campaign_id": self.active_campaign_id,
            "campaign_name": self.active_campaign["campaign_name"],
            "campaign_description": self.active_campaign["campaign_description"],
            "session_count": self.active_campaign["game_state"]["session_count"],
            "last_session_date": self.active_campaign["last_session_date"],
            "active_character_id": self.active_campaign["characters"]["active_character_id"],
            "character_count": len(self.active_campaign["characters"]["roster"]),
            "current_arc": self.active_campaign["story"]["current_arc"],
            "active_plot_hooks": len(self.active_campaign["story"]["active_plot_hooks"]),
            "completed_plot_hooks": len(self.active_campaign["story"]["completed_plot_hooks"])
        }
    
    def add_plot_hook(self, hook: Dict[str, Any]):
        """Add a plot hook to the active campaign.
        
        Args:
            hook: Plot hook dictionary
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        self.active_campaign["story"]["active_plot_hooks"].append(hook)
        self.save_campaign()
    
    def complete_plot_hook(self, hook_id: str):
        """Mark a plot hook as completed.
        
        Args:
            hook_id: Plot hook ID to mark as completed
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        # Find hook in active hooks
        for i, hook in enumerate(self.active_campaign["story"]["active_plot_hooks"]):
            if hook.get("hook_id") == hook_id:
                completed_hook = self.active_campaign["story"]["active_plot_hooks"].pop(i)
                completed_hook["completed_date"] = datetime.now().isoformat()
                self.active_campaign["story"]["completed_plot_hooks"].append(completed_hook)
                self.save_campaign()
                return
        
        raise ValueError(f"Plot hook {hook_id} not found in active hooks")
    
    def add_npc_relationship(self, npc_name: str, relationship_type: str, notes: str = ""):
        """Add an NPC relationship to the active campaign.
        
        Args:
            npc_name: Name of the NPC
            relationship_type: Type of relationship (ally, enemy, neutral, etc.)
            notes: Notes about the relationship
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        relationship = {
            "npc_name": npc_name,
            "relationship_type": relationship_type,
            "notes": notes,
            "date_added": datetime.now().isoformat()
        }
        
        self.active_campaign["story"]["npc_relationships"].append(relationship)
        self.save_campaign()
    
    def add_faction_reputation(self, faction_name: str, reputation: int, notes: str = ""):
        """Add or update faction reputation.
        
        Args:
            faction_name: Name of the faction
            reputation: Reputation score (-100 to 100)
            notes: Notes about the reputation
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")
        
        # Check if faction already exists
        for faction in self.active_campaign["story"]["faction_reputation"]:
            if faction["faction_name"] == faction_name:
                faction["reputation"] = reputation
                faction["notes"] = notes
                faction["last_updated"] = datetime.now().isoformat()
                self.save_campaign()
                return
        
        # Add new faction
        faction = {
            "faction_name": faction_name,
            "reputation": reputation,
            "notes": notes,
            "date_added": datetime.now().isoformat()
        }
        
        self.active_campaign["story"]["faction_reputation"].append(faction)
        self.save_campaign()

    # ------------------------------------------------------------------
    # Task 7.1/7.4 — game_time, world_flags, and turn-context assembly
    # ------------------------------------------------------------------

    def set_game_time(self, day_of_week: str | None = None,
                      hour: int | None = None,
                      season: str | None = None) -> Dict[str, Any]:
        """Set the in-game time for the active campaign.

        Args:
            day_of_week: "Sunday" through "Saturday" (None to leave unchanged).
            hour: 1-24 (None to leave unchanged).
            season: "spring"/"summer"/"autumn"/"winter" (None to leave unchanged).

        Returns:
            The updated game_time dict.
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")

        gt = self.active_campaign["game_state"].setdefault(
            "game_time", {"day_of_week": None, "hour": None, "season": None}
        )
        if day_of_week is not None:
            gt["day_of_week"] = day_of_week
        if hour is not None:
            gt["hour"] = hour
        if season is not None:
            gt["season"] = season

        self.save_campaign()
        return gt

    def set_world_flag(self, flag_name: str, active: bool = True) -> Dict[str, bool]:
        """Set a narrative world flag (e.g., 'vesuvius_rumbling').

        Args:
            flag_name: Identifier for the flag.
            active: True to activate, False to deactivate.

        Returns:
            The full world_flags dict after the change.
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")

        flags = self.active_campaign["game_state"].setdefault("world_flags", {})
        flags[flag_name] = active
        self.save_campaign()
        return flags

    def get_turn_context(self,
                         region_id: str | None = None,
                         narrative_history: list[dict] | None = None,
                         budget_tokens: int = 4000) -> str:
        """Assemble the deterministic context snapshot for the current turn.

        Pulls game_time, world_flags, character state, and region from the
        active campaign and delegates to the context assembler.

        Args:
            region_id: Override region (defaults to campaign starting_region).
            narrative_history: Optional list of {"turn": int, "text": str}.
            budget_tokens: Token budget for the assembled context.

        Returns:
            Formatted context string ready for DM injection.
        """
        if not self.active_campaign:
            raise ValueError("No active campaign")

        from dm_engine.context_assembler import get_turn_context as _assemble

        # Determine region
        if region_id is None:
            region_id = self.active_campaign.get("settings", {}).get(
                "starting_region", "italia"
            )
            region_id = self.active_campaign["game_state"].get("current_region") or region_id

        dungeon_context = None
        gs=self.active_campaign["game_state"]
        if gs.get("active_dungeon"):
            from copy import deepcopy
            from dm_engine.encounter_director import EncounterDirector
            director=EncounterDirector(deepcopy(self.active_campaign),self.dm_engine_dir / "data")
            if region_id!=director.region: raise ValueError("Context region cannot override active dungeon")
            dungeon_context=director.dungeon().context()
        elif self.active_campaign["settings"].get("rules_version",DEFAULT_RULES_VERSION)==DEFAULT_RULES_VERSION:
            known=[d for d in gs.get("mechanical_dungeons",{}).values()
                   if d.get("schema_version")==2 and d["region_id"]==region_id]
            known_text="; ".join(f"{d['name']} [{d['key']}]" for d in known[-8:]) or "none"
            dungeon_context=("## Dungeon discovery (GM-only)\n"
                "For a meaningful new exploration opportunity, use /dungeonroll <stable-event-key>; "
                "do not reroll a miss or prepopulate the world. /dungeonenter <key> enters a discovered site. "
                f"Known generated dungeons in region (latest eight): {known_text}.")
        # Build GameTime if we have day/hour
        gt = self.active_campaign["game_state"].get("game_time", {})
        game_time_obj = None
        if gt.get("day_of_week") and gt.get("hour") is not None:
            from dm_engine.planetary_hour import GameTime
            game_time_obj = GameTime(
                day_of_week=gt["day_of_week"],
                hour=gt["hour"],
            )

        # Character state
        character_state = None
        if self.active_character:
            character_state = {
                **self.active_character,
                "dominant_humor": self.active_character.get("humor_dominance"),
                "conditions": self.active_character.get("conditions", []),
            }

        # World flags
        world_flags = self.active_campaign["game_state"].get("world_flags", {})

        # Campaign narrative state (NPCs, locations, story beats, relationships)
        campaign_state = {
            "npc_registry": self.active_campaign.get("npc_registry", {}),
            "narrative_beats": self.active_campaign.get("narrative_beats", []),
            "locations": self.active_campaign.get("locations", {}),
            "relationship_map": self.active_campaign.get("relationship_map", {}),
            "mechanical_npcs": {k: v for k,v in self.active_campaign["game_state"].get("mechanical_npcs",{}).items()
                                if v.get("region_id")==region_id and v.get("profile",{}).get("kind")=="named"
                                and not v.get("profile",{}).get("dungeon_key")},
            "mechanical_encounters": {k:v for k,v in self.active_campaign["game_state"].get("mechanical_encounters",{}).items()
                                       if v["state"]["status"]=="active"},
        }
        if not any(campaign_state.values()):
            campaign_state = None  # Nothing tracked; omit block entirely

        # Season
        season = gt.get("season")

        return _assemble(
            region_id=region_id,
            game_time=game_time_obj,
            season=season,
            character_state=character_state,
            world_flags=world_flags,
            narrative_history=narrative_history,
            campaign_state=campaign_state,
            budget_tokens=budget_tokens,
            era_id=self.active_campaign["settings"].get("era"),
            starting_date=self.active_campaign["settings"].get("starting_date"),
            dungeon_context=dungeon_context,
        )


    def get_rules_data(self):
        """Load mechanical definitions for the active campaign's rules version."""
        if not self.active_campaign:
            raise ValueError("No active campaign")
        from dm_engine.rules_data import RulesData
        version = self.active_campaign["settings"].get("rules_version", DEFAULT_RULES_VERSION)
        # Legacy manager accepted 1.1 before separate 1.1 files existed.
        return RulesData(self.dm_engine_dir / "data" / "rules",
                         rules_version="1.0" if version == "1.1" else version)

    def get_world_catalog(self):
        """Return a read-only catalog for Hermes or any agent integration."""
        from dm_engine.world_catalog import WorldCatalog
        return WorldCatalog(self.dm_engine_dir / "data")

    def set_current_region(self, region_id: str) -> str:
        """Record a validated current region; does not simulate travel costs."""
        if not self.active_campaign:
            raise ValueError("No active campaign")
        if region_id not in self.get_world_catalog().ids("region"):
            raise ValueError(f"Unknown region: {region_id}")
        if region_id != (self.active_campaign["game_state"].get("current_region") or self.active_campaign["settings"]["starting_region"]):
            if self.active_campaign["game_state"].get("active_dungeon"):
                raise ValueError("Exit the dungeon through its entrance before changing region")
            if any(e["state"]["status"] == "active" for e in self.active_campaign["game_state"].get("mechanical_encounters", {}).values()):
                raise ValueError("Finish or disengage the active encounter before changing region")
        self.active_campaign["game_state"]["current_region"] = region_id
        self.save_campaign()
        return region_id


    def claim_container_loot(self, container_id: str, container_type: str) -> dict:
        """Resolve an already-authorized container search once per campaign.

        The narrator decides that the party can access a container; this method
        handles deterministic loot, its receipt and the active character's
        inventory/wealth. A retry for the same stable container ID returns the
        receipt without awarding it twice, including after save/reload.
        """
        from copy import deepcopy
        from hashlib import blake2b
        from dm_engine.loot import LootGenerator
        from dm_engine.loot_integration import add_loot_to_character
        from dm_engine.rng import RNGService

        if not self.active_campaign or not self.active_character:
            raise ValueError("An active campaign and character are required")
        if self.active_campaign["settings"].get("rules_version", DEFAULT_RULES_VERSION) != DEFAULT_RULES_VERSION:
            raise ValueError("Container loot requires Pliny rules")
        if not isinstance(container_id, str) or not container_id.strip():
            raise ValueError("A stable nonempty container ID is required")
        campaign = deepcopy(self.active_campaign)
        gs = campaign["game_state"]
        if gs.get("active_dungeon"):
            raise ValueError("Use registered dungeon containers while inside a dungeon")
        if container_id.startswith("cache_") and any(container_id in d["containers"] for d in gs.get("mechanical_dungeons", {}).values()):
            raise ValueError("Registered dungeon cache requires claim_dungeon_loot")
        if any(e["state"]["status"]=="active" for e in gs.get("mechanical_encounters",{}).values()):
            raise ValueError("Finish active combat before recovering container loot")
        claims = gs.setdefault("container_loot_claims", {})
        if container_id in claims:
            receipt = claims[container_id]
            if receipt["container_type"] != container_type:
                raise ValueError("Container ID already used with a different type")
            return {**deepcopy(receipt), "already_claimed": True}

        region = gs.get("current_region") or campaign["settings"]["starting_region"]
        self.get_world_catalog().lookup("region", region)
        if "master_seed" not in gs:
            gs["master_seed"] = int.from_bytes(
                blake2b(campaign["campaign_id"].encode(), digest_size=4).digest(), "big"
            )
        generator = LootGenerator(
            RNGService(gs["master_seed"]),
            self.dm_engine_dir / "data" / "world" / "loot_tables.json",
            self.dm_engine_dir / "data" / "rules" / "magic_items_pliny.json",
        )
        loot = generator.roll_container_loot(container_type, region, "container", container_id, strict_region=True)
        char = next(c for c in campaign["characters"]["roster"]
                    if c["character_id"] == self.active_character_id)
        # Existing equipment fields are not migrated; generated goods are held
        # separately in inventory and coins/gems in wealth.
        summary = add_loot_to_character(char, loot)
        if "combat_state" in char:
            char["combat_state"]["inventory"] = deepcopy(char["inventory"])
        receipt = {"container_id": container_id, "container_type": container_type,
                   "region_id": region, "character_id": char["character_id"],
                   "loot": loot.to_dict(), "summary": summary}
        claims[container_id] = receipt
        campaign["last_session_date"] = datetime.now().isoformat()
        self._write_campaign(campaign)
        self.active_campaign = campaign
        self.active_character = char
        return {**deepcopy(receipt), "already_claimed": False}


    def _mechanical_transaction(self, method: str, *args, **kwargs):
        """Copy, validate, mutate and atomically publish one campaign snapshot.

        The manager remains a single-writer API. Errors leave previous in-memory
        and disk state unchanged; no separate NPC/encounter database is needed.
        """
        from copy import deepcopy
        from dm_engine.encounter_director import EncounterDirector
        if not self.active_campaign:
            raise ValueError("No active campaign")
        campaign = deepcopy(self.active_campaign)
        director = EncounterDirector(campaign, self.dm_engine_dir / "data")
        result = getattr(director, method)(*args, **kwargs)
        if getattr(result, "to_dict", None):
            result = result.to_dict()
        campaign["last_session_date"] = datetime.now().isoformat()
        self._write_campaign(campaign)
        self.active_campaign = campaign
        self.active_character_id=campaign["characters"].get("active_character_id")
        self.active_character = next((r for r in campaign["characters"]["roster"]
                                      if r["character_id"] == self.active_character_id), None)
        return deepcopy(result)

    def discover_dungeon(self, event_key: str, **options):
        return self._mechanical_transaction("discover_dungeon", event_key, **options)

    def generate_dungeon(self, dungeon_key: str, **options):
        return self._mechanical_transaction("generate_dungeon", dungeon_key, **options)

    def enter_dungeon(self, dungeon_key: str):
        return self._mechanical_transaction("enter_dungeon", dungeon_key)

    def move_dungeon(self, move_key: str, destination: str):
        return self._mechanical_transaction("move_dungeon", move_key, destination)

    def leave_dungeon(self):
        return self._mechanical_transaction("leave_dungeon")

    def rest_dungeon(self, dungeon_key: str, rest_key: str, **options):
        return self._mechanical_transaction("rest_dungeon", dungeon_key, rest_key, **options)

    def note_dungeon(self, note_key: str, note: str):
        return self._mechanical_transaction("note_dungeon", note_key, note)

    def _read_dungeon(self):
        from copy import deepcopy
        from dm_engine.encounter_director import EncounterDirector
        if not self.active_campaign: raise ValueError("No active campaign")
        return EncounterDirector(deepcopy(self.active_campaign), self.dm_engine_dir / "data").dungeon()

    def get_dungeon_types(self):
        return self._read_dungeon().available_types()

    def get_dungeon_map(self, dungeon_key: str):
        return self._read_dungeon().sheet(dungeon_key)

    def get_dungeon_room(self):
        return self._read_dungeon().look()

    def generate_named_npc(self, npc_key: str, *, level: int, **build):
        return self._mechanical_transaction("named", npc_key, level=level, **build)

    def get_mechanical_actor(self, actor_id: str):
        from dm_engine.encounter_director import EncounterDirector
        from copy import deepcopy
        if not self.active_campaign:
            raise ValueError("No active campaign")
        return EncounterDirector(deepcopy(self.active_campaign), self.dm_engine_dir / "data").actor(actor_id).to_dict()

    def start_regional_encounter(self, encounter_key: str, **options):
        return self._mechanical_transaction("start", encounter_key, **options)

    def get_mechanical_encounter(self, encounter_key: str):
        from dm_engine.encounter_director import EncounterDirector
        from copy import deepcopy
        if not self.active_campaign:
            raise ValueError("No active campaign")
        return EncounterDirector(deepcopy(self.active_campaign), self.dm_engine_dir / "data").inspect(encounter_key)

    def resolve_combat_action(self, encounter_key: str, action_key: str, actor_id: str,
                              target_id: str, action_id: str, *, distance_ft: int):
        return self._mechanical_transaction("action", encounter_key, action_key, actor_id,
                                            target_id, action_id, distance_ft=distance_ft)

    def advance_combat_turn(self, encounter_key: str, turn_key: str, *, actor_id: str, round_no: int):
        return self._mechanical_transaction("advance", encounter_key, turn_key,
                                            actor_id=actor_id, round_no=round_no)

    def finish_mechanical_encounter(self, encounter_key: str):
        return self._mechanical_transaction("finish", encounter_key)

    def claim_enemy_loot(self, encounter_key: str, enemy_id: str, *, accessible_remains: bool,
                         recipient_id: str | None = None):
        return self._mechanical_transaction("enemy_loot", encounter_key, enemy_id,
                                            recipient_id or self.active_character_id,
                                            accessible_remains=accessible_remains)

    def create_regional_dungeon(self, dungeon_key: str, location_id: str | None = None, *,
                                tier: int | None = None, rooms: int | None = None, **options):
        """Procedural by default; explicit tier/rooms and old saves retain legacy mode."""
        prior=(self.active_campaign or {}).get("game_state",{}).get("mechanical_dungeons",{}).get(dungeon_key)
        if tier is not None or rooms is not None or (prior and prior.get("schema_version")!=2):
            if options: raise ValueError("Legacy cache generation does not accept procedural options")
            request=prior["request"] if prior and prior.get("schema_version")!=2 else {}
            location_id=location_id or request.get("location_id")
            if location_id is None: raise ValueError("Legacy cache generation requires a location")
            return self._mechanical_transaction("create_dungeon", dungeon_key, location_id,
                        tier=request.get("tier",1) if tier is None else tier,
                        rooms=request.get("rooms",3) if rooms is None else rooms)
        return self.generate_dungeon(dungeon_key,location_id=location_id,**options)

    def claim_dungeon_loot(self, dungeon_key: str, container_id: str, *, accessible: bool,
                           recipient_id: str | None = None):
        return self._mechanical_transaction("dungeon_loot", dungeon_key, container_id,
                                            recipient_id or self.active_character_id, accessible=accessible)

    def start_named_boss_encounter(self, encounter_key: str, **options):
        return self._mechanical_transaction("boss", encounter_key, **options)

    def start_dungeon_encounter(self, dungeon_key: str, room: int, **options):
        return self._mechanical_transaction("dungeon_encounter", dungeon_key, room, **options)
