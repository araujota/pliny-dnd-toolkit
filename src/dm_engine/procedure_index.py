"""Stable ID, reference, heading prefix, intent cues, operations, prerequisites, related IDs."""

INDEX = """
voice|narration|Voice and cadence|tone narration prose dialogue sensory description cadence writing voice|||rhythm
footer|narration|Closing every|status card footer every response|status_card||render
render|narration|Render a reply|render html text panel reply draft private waiting|status_card|footer|muse
setbacks|narration|Choices and setbacks|obstacle refused impossible rejection choices outage unavailable blocked rejected alternatives obstruction denied away visible options||voice|creation
rhythm|narration|Rhythm|pacing pace fast slow skip skim tension rhythm quiet danger||voice|setbacks
muse|muse|Standing instruction|muse inline post public audience status privacy group permission disclosure shared card conversation|status_card|footer|cards
cards|muse|Host with|owner sheet display equipment expand html panel card privacy|status_card|footer|render
comparison|muse|Creation|compare creation layout options points post making first character draft ancestry choices build|player_options||creation
targets|muse|Combat|target selector tapping select enemies buttons reach shots list wall targets line sight selection highlight attack menu visible|encounter||combat
guest|guest|Joining|join friend invite guest code telegram seat lobby|||footer
host|host|An already|host telegram sealed publish collecting waiting multiplayer hosting readiness pending seats||footer|resume
setup|host|Hosted service|configure credentials provision deploy register telegram setup hosting owner launch friends provisioning multiplayer service first configuration environment secrets keys host installation authentication|||invite
invite|host|Enable|enable invite admit invitation register room owner guest||setup|host
resume|host|Resume|resume interrupted sealed progress publication retry locked votes responses replies recover steps reboot restart recovery committed multiplayer history status|receipt|host|delivery
watch|host|Check the configured|watcher hermes wakeup check status||host|resume
session|session|Establish|start solo campaign session resume load new game region choose saves saved pick continue title duplicate select loading reconnect|||creation
transfer|portability|Existing|transfer bring another campaign passport export import migrate backup|character_export character_import_preview import_character depart_character||session
feedback|feedback|Agent-only|feedback report bug feature consent issue|||limits
limits|feedback|Size|feedback size retries report delivery||feedback|
creation|characters|Guided|create character creation class ancestry build hero|player_options create_character||options
build|characters|Read-only|build request ability arrays proficiencies equipment kit builds compare comparison mock test allocation hypothetical dry unsaved|preview_character||options
options|characters|Choosing|allocation point buy ancestry scores alternatives class selection options classes races profession play style healer fighters character compare archetypes choose array points lives backgrounds origin preferences recommend|player_options||preview
preview|characters|Preview|preview before confirmation proposed sheet correct ancestry disputed choices confirm final stats approve validate verification signoff review character saving|preview_character confirm_character character_review correct_spells correct_ancestry||build
class|techniques|Class techniques|class feature ability techniques inspiration rage discipline ki charges harvest field plot planting planted ripened crops gather yield resource pool recharge|use_class_feature class_options||training
training|techniques|Training|training master learning practice mentor footwork advancement learn specialization technique discipline mastery style level train pupil unlock choose advance class ability feature|advancement||levels
tools|turns|Find the right|find operation tool discovery workflow guide|search_tools describe_tool turn_guide||commit
commit|turns|Commit|commit retry timeout duplicate rollback action turn key receipt failed repeat interruption interrupted disconnect lost error outage connection cut timed submit submitted successful recovery response disconnected|receipt validate_operations||journal
journal|turns|Optional|solo journal recover interrupted transaction offline recovery prepared crash write||commit|recall
facts|turns|Lasting|remember save fact clue promise record lasting|record_narrative_beat record_claim||recall
recall|turns|Recall|recall remember forgot told attribution firsthand earlier testimony recap speaker inquiry previous investigation attributed questioning witness source|campaign_recall check_history||witness
privacy|continuity|Continuity|audience private knowledge disclosure|view_as||belief
belief|continuity|Before dialogue|alias disguise who knows witness secret cover story suspicion belief npc dialogue disguised pretence identity recognize recognise thinks appearance|scene_brief record_knowledge what_did_actor_know claim_provenance|privacy|facts
decision|continuity|Waiting|pending reaction vote choice consent stale roll gate reply exact intent|pending_decisions open_decision resolve_decision respond_decision seal_decision||commit
delivery|continuity|Publication|delivery publish correction dispute handoff renew compaction catch up history player delivered spoken story message accept challenge|context_packet changes_since draft_narration deliver_narration review_narration delivery_history||recall
world|world|World,|regional content gods patron shrine sanctuary deity places rest sleep recovery lodging inn safe camp|regional_content rest_party||sources
check|world|Roll an ability|skill check save ability dice stealth persuade roll advantage saving throw group hide deceive athletics perception investigate listen shove sneak dexterity attempt critical contested|resolve_check roll_history reveal_roll||facts
sources|world|Historical|historical attested sources evidence archaeology provenance accuracy invent inventing fictional authentic 79 CE period date|regional_evidence||fauna
fauna|world|Regional animal|animal habitat native species beast fauna crocodile wildlife range distribution birds fish beasts local geography found lion elephant tiger dolphin asp viper serpent eagle bear endemic zoology ecology animals region evidence|fauna_evidence suggest_creature creature_profile||sources
people|world|Established|named npc rival create person relationship guard keeper magistrate priest authority allegiance friend reputation trust enemy reuse existing known met recorded local resident townsfolk|generate_named_npc record_npc visible_npc||belief
witness|world|Witnesses|witness inscription decipher translate reader letters carved language testimony crime incident|read_inscription local_inquiry record_incident record_local_reader report_incident||recall
travel|world|Travel|journey travel route road voyage pass departure arrival sail deadline distance pursuit interruption sunset sunrise noon nightfall dawn dusk arrive reach destination hours overland river|travel travel_status schedule_deadline resolve_travel_encounter||survival
community|world|People and|community peoples historical culture settlement tribe customs|regional_content||sources
dungeon|exploration|Dungeons|explore dungeon temple mine barricade vaults hideout tomb ruins entrance map hidden door room mortar altar exits gaps trap search chamber|generate_dungeon dungeon_map dungeon_room move_dungeon enter_dungeon||check
combat|combat|Encounter decisions|attack fight hit strike combat initiative weapon opponent roll sparring duel draw swords cease truce disengage mutual surrender melee shoot armor|resolve_combat_action encounter actor finish_mechanical_encounter||end fast
fast|combat|Fast combat turns|combat plan complete turn bounded npc sequence conditional reaction group hazard|combat_context resolve_combat_turn resolve_pending_reaction resolve_hazard|combat|end host
end|combat|End one|end turn pass next round done initiative finish action completed order ending player|advance_combat_turn||combat
effect|combat|Adjudicated|adjudicate effect ruling improvised power fire damage hazard environmental falling trap poison wounds healing injury burn|adjudicate_effect||combat
shape|combat|Wild Shape|wild shape animal form transform turn into revert shapeshift beast druid morph badger wolf bear hawk|wild_shape wild_shape_forms revert_shape||class
survival|combat|Survival|survival hunger water food thirst exhaustion forage camp rest aid poison revive stabilize drowning downed death fallen ally wound healing|survival rest_party||travel
pursuit|combat|Tactical|chase pursue pursuit flee escape retreat intercept cut off running distance break away fleeing enemy reinforcement positions move dash|encounter_tactic||combat
monster|combat|Monster turns|monster turns weaknesses breakable body part anatomy counter creature signature telegraph multiattack monster attacks counterplay|creature_profile assess_danger encounter_tactic||boss
boss|combat|Legendary|legendary lair boss between turns cavern options dragon initiative|use_profile_option start_named_boss_encounter||combat
battle-magic|magic|Encounter magic|combat magic spell cantrip area blast friendly fire radius targets concentration save missile line target defensive reaction allies fighter damage|resolve_combat_action spell_rule||casting
ritual|magic|Regional scene|ritual outside combat fog weather regional spell scene harbor invocation village noncombat outdoors concentration magic|cast_regional_spell regional_magic||casting
casting|magic|Casting|cast spell slot magic spellbook components cost casting|spell_rule cast_regional_spell||trigger
trigger|magic|Triggers|trigger ward conditional reaction counterspell dispel when opens counterplay drop cancel dismiss sustain interrupt release ready readied held delayed hold activation activate effect|use_regional_effect||casting
marvel|magic|Marvels|marvels supernatural wondrous marvel clue warning warn tells vulnerabilities counters danger sign|regional_magic||sources
merchant|merchants|Check a merchant|merchant seller provenance claim authenticity swears price origin stock shop barter wares trader verify genuine fake counterfeit import imported rare stall|buy_item sell_item||gear
levels|rewards|Rewards|xp reward level advancement subclass loot treasure chest drops victory milestone experience growth rank resolve encounter award|apply_level_up advancement claim_enemy_loot award_xp||custody
custody|rewards|Custody|custody possession access stolen surrender confiscate who holds carrying key retrieve stash shared loot remains owns confiscated give take holding possessions recover defeated|inspect_custody custody claim_named_possessions||money
money|rewards|Money|coins pay debt fare bounty currency bonds toll payment buy sell convert bribe attune attuned attunement bond amulet transfer exchange buyer|pay_coins convert_coins payment_history transfer_item attune_item||merchant
rewards|workshops|Recovering rewards|prize loot recovery recovered trophy cache spoils generated equipment mask javelin charge strike gear wearable slots attunement|claim_enemy_loot claim_dungeon_loot|kits|relic
kits|workshops|Local kits|local starting kits heirloom gear workshop regional loadout|regional_workshop||gear
gear|workshops|Choosing|buying equipment gear armor weapon equip wield afford armorer locally local stall affordable stock prices selection weapons region blades shield smith|equip_item buy_item||merchant
craft|workshops|Making|craft forge make brew repair ingredients alchemy artificer workshop recipe lining line armor reforge distill materials improve upgrade made crafting labor|craft_item||kits
relic|workshops|Fighting|relic enchanted recover curse legendary item attune heirloom retrieve dropped thrown unbound cursed disarm|recover_relic attune_item||gear
"""
