"""Reviewed short descriptions and additional player vocabulary, one row per operation."""

ROWS = """
combat_context Inspect one revision of combat decision facts|combat plan context,legal candidate targets
resolve_combat_turn Commit an explicit bounded actor turn and NPC follow-up|complete turn,combat plan
resolve_pending_reaction Resolve a stored attack or movement after defender choice|pending reaction,defender decision
resolve_hazard Resolve an established group hazard with saves|group hazard,environmental saves
assess_danger Preview roaming or boss risk|scout enemies,threat level,how dangerous,odds of survival
actor Inspect combatant stats|opponent,enemy stats
advancement Check XP and level progress|experience needed,next level,progression
campaign_recall Recall earlier party clues|told us,old clue,remember when,heard testimony
changes_since Review recent events since a revision|what changed
character_departure Check eligibility to leave a campaign|can leave
character_export Export a hero passport|another table
character_import_preview Check incoming passport before joining|preview import
character_review Audit build choices|review build
character_sheet Show inventory and equipped gear|my sheet,loadout
characters List the party roster|heroes,party members
check_history Find previous skill attempts|last attempt,previous check,previous skill check
claim_provenance Trace claim sources and corrections|where from,origin
class_options List available class features and techniques|abilities,class features
compact Summarize current turn state|at a glance,quick summary
context_packet Restore scoped context within budget|handover,resume game,dm handoff
creature_profile Inspect monster stat block|bestiary,beast stats
delivery_history Find delivered messages and published narration|actually published,did publish
dungeon_map Show tomb layout|draw map
dungeon_room Inspect room and exits|current room,doors,describe room
dungeon_types List ruin templates|dungeon kinds
encounter Inspect ongoing battle and turn order|whose turn,initiative
fauna_evidence Find ancient sources for beasts|animal lore
ids List catalog identifiers|rule ids
inspect_custody Inspect stash and confiscated gear|who holds,where belongings
item_rule Look up weapon and item stats|equipment rules
local_inquiry Question locals about rumors|ask around,gossip
lookup Get one rule by ID|rules entry,look up a rule
open_threads Find unfinished hooks and promises|loose ends,outstanding promises
operations List full tool catalog|all operations
payment_history Review previous payments|already pay
pending_decisions Check waiting players and pending reactions|awaiting replies
player_options List character creation choices|build options
preview_character Preview a build before committing|preview hero,try a build
read_inscription Decipher a carving|translate,read inscription
receipt Recover committed write after timeout|last write,lost response,commit,committed,transaction,retry
regional_content Explore local world and places|region,region overview
regional_evidence Check regional historical evidence|attested
regional_magic List local spell traditions|local magic
regional_workshop Inspect workshop stock for sale|smith,market
roll_history Retrieve original dice results|rolled earlier,see the dice,my roll,dice history,original roll
scene_brief Check cast knowledge and cover stories|who knows,disguised,witnesses know
search Search rules by keyword|catalog matches
snapshot Read complete campaign save|whole save,complete save
spell_rule Look up spell and casting rules|spell do,spell description,spell range,range,duration,spell last
status_card Render Muse character footer|health bar
suggest_creature Recommend a monster|suggest enemy
travel_status Check journey route and time remaining|how much longer
validate_operations Preflight proposed operations|before committing,check operations
view_as Inspect audience perspective|what can see
visible_npc Inspect a public NPC|visible person
what_did_actor_know Reconstruct earlier beliefs|did know,prior beliefs,yesterday
wild_shape_forms List possible animal forms|turn into
add_faction_reputation Adjust faction standing|guild,reputation
add_npc_relationship Create NPC relationship|befriend
add_plot_hook Start a quest|new plot hook,add quest
add_session Log session summary|session notes
adjudicate_effect Rule on magical effects|ruling
advance_combat_turn End turn and advance initiative|next combatant,pass turn
apply_level_up Apply level and subclass choices|level up,choose subclass
attune_item Bond with an enchanted item|attune,bond with
award_xp Grant experience points|reward xp
buy_item Purchase supplies|buy
cast_regional_spell Invoke a regional ritual|local spell
claim_container_loot Loot chest contents|container treasure
claim_dungeon_loot Collect dungeon treasure|loot room
claim_enemy_loot Loot defeated monster corpses|drops,loot body
claim_named_possessions Claim named foe possessions|named possessions
complete_plot_hook Finish a quest|close,finish quest
confirm_character Approve proposed character build|confirm build
convert_coins Exchange currency|change money
correct_ancestry Fix ancestry selection|race
correct_spells Repair known spell choices|fix spells
craft_item Forge gear or brew potions|make weapon
create_character Make a new hero|create character
create_regional_dungeon Generate local ruins|regional dungeon
custody Confiscate or deposit valuables|seize,stash items
deliver_narration Mark successful publication|record delivery,mark delivered
depart_character Retire a party member|remove character
draft_narration Draft outcome before publication|regenerate narration
encounter_tactic Use battlefield tactics|reposition
enter_dungeon Enter a ruin|go inside
equip_item Wield weapons and wear armor|put on,draw sword
establish_office Create court or office|magistracy
finish_mechanical_encounter Close a resolved battle|finish encounter
generate_dungeon Build a dungeon|generate tomb,hostile temple,mine,raider house,smuggler vaults,discover ruins
generate_named_npc Generate recurring named rival|create npc
import_character Bring a passport into campaign|import hero
learn_language Acquire spoken language|learn greek
leave_dungeon Exit a ruin|get out
move_dungeon Move between rooms|doorway,through door
note_dungeon Annotate dungeon map|mark room
open_decision Ask for a vote or reaction|open window,request input
pay_coins Bribe or pay someone|spend,tip,pay,bribe
record_claim Register secret or cover story|assertion,record secret,register a cover
record_incident Log a crime|crime scene
record_inscription Save carved text|register inscription
record_knowledge Record who heard a fact|tell,inform,learned
record_local_reader Register translator|interpreter
record_location Save landmark|new location
record_narrative_beat Remember party fact|save beat
record_npc Save an NPC|register witness
recover_relic Recover sold artifact|buy back
report_incident Notify authorities|report crime
resolve_check Attempt skill or saving throw|sneak,stealth,persuasion,perception,athletics,deception,investigate,pick lock,skill check,roll stealth,roll perception,roll investigation
resolve_combat_action Resolve attack or combat spell|attack,strike,shoot,bow,stab,hit,knock unconscious,melee,slash,fire arrow,loose an arrow,arrow,archery,nonlethal
resolve_decision Resolve sealed choice or clarify intent|close decision
resolve_scene Award social scene outcome|scene reward
resolve_travel_encounter Finish a roadside interruption|resolve journey,roadside scene
respond_decision Submit player reply|answer choice,reply
rest_dungeon Camp inside dungeon|rest tomb
rest_party Sleep or take a party rest|long rest,short rest,inn
reveal_roll Reveal sealed dice|unseal
revert_shape Resume human form|transform back
review_narration Accept or dispute published outcome|challenge narration
schedule_deadline Start countdown|set deadline
seal_decision Lock collected responses|seal replies
sell_asset Liquidate gems and trade goods|sell gem
sell_item Sell equipment|sell,trade away,sword
set_active_character Switch controlled hero|select character
set_current_region Set current region|change region
set_extension Store custom metadata|custom field
set_game_time Update campaign clock|set time
set_relationship Change existing relationship|update bond
set_world_flag Toggle story flags|world state
start_dungeon_encounter Trigger room fight|dungeon battle
start_named_boss_encounter Challenge named boss|boss fight
start_regional_encounter Begin regional fight|start combat,begin battle
study_script Study writing system|learn script
survival Forage and track hunger|food,thirst,water
transfer_item Give item to another actor|hand over,give,pass item
travel Travel by road or sea|sail,walk,ride,depart for
update_character_hp Change hit points|adjust,hp,heal,damage
use_class_feature Activate class ability|use technique
use_draught Drink potion or elixir|consume
use_profile_option Activate profile power|profile option
use_regional_effect Apply local magical effect|regional effect
wild_shape Transform into animal|shapeshift,change form,transform into
search_tools Find relevant tools|discover tools
describe_tool Get exact tool signature|schema,parameters
turn_guide Prepare next action and relevant facts|prepare turn,player intent
"""

VOCAB = {}
for row in ROWS.strip().splitlines():
    name, body = row.split(" ", 1)
    purpose, aliases = body.split("|")
    VOCAB[name] = (purpose, tuple(aliases.split(",")))

# Player language grouped by mechanic. These are discovery signals only.
PLAY = {
    "resolve_combat_action": "swing thrust lunge pierce punch kick batter bash pummel cleave hack chop smite hurl sling fire volley stab shoot snipe archery aim arrow axe attack ambush backstab retaliate grapple shove knockout|unarmed strike|draw blood|fire at|finish him|fight back",
    "resolve_check": "bluff lie intimidate charm convince persuade negotiate haggle investigate examine observe notice hide sneak sneakily track climb jump swim balance dodge resist endure wrestle chase pickpocket stealth acrobatics arcana insight history religion survival|saving throw|sleight of hand|pick lock|break free|check traps",
    "scene_brief": "recognise recognize identity incognito disguise deceive impersonate witnesses accomplices|false name|in on|see through|cover blown",
    "claim_provenance": "verify corroborate dispute evidence origin attribution provenance|why did|how know|how do we know|who said",
    "record_knowledge": "inform share disclose confide overhear overheard heard learn suspect believe warn|tell someone",
    "campaign_recall": "remember recall remind password names details memory memories earlier previous past forgot forgotten notes journal|what was|where was|what happened",
    "travel": "march hike walk trek horseback mount horse caravan wagon cart ship boat galley river downriver upstream embark depart navigate cross voyage journey onward port teleport overland|set off|head to|head for|make our way|go to",
    "travel_status": "distance roads itinerary directions destination arrival miles duration eta|how far|how long until",
    "equip_item": "swap switch don dress wield ready draw sheathe strap helmet cuirass shield greaves armour|put on|change weapon",
    "character_sheet": "backpack bag pack carrying carried possessions encumbrance weight belongings weapons equipment armour supplies statistics stats prepared abilities attributes|how many remain|on me|what do I have",
    "advance_combat_turn": "yield pass skip|my turn|next actor|next fighter|end round|done fighting",
    "pending_decisions": "await waiting outstanding submitted unanswered missing ready readiness consent votes responses replies|whose choice|everyone ready|still deciding",
    "payment_history": "cost charge charged owing paid spent purchase ledger transactions expenses wages|how much did|already pay|last payment",
    "use_draught": "quaff sip gulp swallow drink imbibe antidote tonic remedy tincture flask draught elixir medicine",
    "class_options": "maneuver manoeuvre maneuverability abilities talents powers resources points pools feats charges techniques|can I spend|available actions",
    "open_threads": "vows pledges oaths duties jobs tasks business errands favors favour owe debt obligations undone unfinished outstanding unresolved leads quests goals objectives|left to do|outstanding tasks",
    "encounter": "combat fight fighters battlefield initiative round order positions enemies opponents targets|up next|who acts|whose move|who goes",
    "rest_party": "nap sleep recuperate recover overnight break camp night relax downtime|catch our breath|make camp|take a break",
    "dungeon_room": "chamber corridor doorway passages passageways stairs hall surroundings floor exits paths|look around|where am I|what do I see",
    "dungeon_map": "cartography chart explored unexplored floorplan overview minimap|where have we been",
    "use_class_feature": "rage inspire inspiration technique maneuver manoeuvre channel invoke smite dash surge action|second wind|sneak attack",
    "spell_rule": "components concentration target range duration saving casting radius damage school|how to cast",
    "regional_magic": "prayers incantations cantrips rituals rites spells|spell list|known spells",
    "regional_workshop": "vendor shop market browse smith blacksmith merchant trader wares stock prices armory armoury supplies",
    "craft_item": "smith smithing forge brew distill concoct manufacture construct build repair enchant upgrade ingredients recipe alchemy",
    "buy_item": "purchase order buy acquire|stock up|pick up supplies",
    "sell_item": "barter sell dispose pawn trade",
    "inspect_custody": "holdings holder recovery stash property ownership custody stolen confiscated evidence|who has|who owns",
    "custody": "seize confiscate confiscation surrender impound retrieve deposit withdraw return stash lock unlock|take back",
    "claim_enemy_loot": "plunder loot spoils remains corpse body drops|strip the dead",
    "transfer_item": "give lend donate trade hand pass gift share|hand over|give to",
    "pay_coins": "bribe pay tip spend payment fee fare toll rent hire donate denarii coins|pay for",
    "survival": "rations water hunt campfire exhaustion exposure thirst hunger starvation dehydration weather forage shelter",
    "context_packet": "handoff handover recap resume refresh compaction summary|new host|new dm|context window",
    "delivery_history": "message chat transcript published delivered narration|actually say|last post",
    "turn_guide": "workflow sequence walkthrough|what next|next step",
}
for key, group in PLAY.items():
    summary, synonyms = VOCAB[key]
    singles, *phrases = group.split("|")
    VOCAB[key] = (summary, synonyms + tuple(singles.split()) + tuple(phrases))
