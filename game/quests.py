"""
Spiritbound - quests.

A small, pygame-free quest system: a data table of quests (one main story line
plus optional side quests) and the rule helpers that drive them. Quest state
lives on GameData (a per-quest status + current-objective index); the helpers
here read live save state to decide when an objective is met, advance the
quest, and grant rewards.

Kept import-light (no pygame, no entities) so it unit-tests headlessly. The
overworld / battle layers call `notify(save, event, **params)` from the places
those game events already happen (battle win, bond/catch, item pickup, map
enter, talk), and `start(save, qid)` when a giver hands a quest out.

Objective kinds:
  talk    {who, take?}     - spoke to an NPC, optionally handing in one item
  defeat  {flag}           - a trainer/boss whose defeat_flag is now set
  bond    {species?, n?}   - bonded an Aether (optionally a species, n times)
  collect {item, n}        - hold at least n of an item in the bag
  reach   {map}            - entered a given map
  flag    {flag}           - a GameData flag has been set

Rewards: {coin, items: [(id, n)], char_xp}.

Written by LJ "HawaiizFynest" Eblacas
"""

NOT_STARTED = "not_started"
ACTIVE = "active"
DONE = "done"


def _q(id, title, desc, giver, objectives, rewards=None, main=False):
    return {"id": id, "title": title, "desc": desc, "giver": giver,
            "objectives": objectives, "rewards": rewards or {}, "main": main}


def _o(kind, text, **params):
    o = {"kind": kind, "text": text}
    o.update(params)
    return o


# ---------------------------------------------------------------------------
# Quest table
#   The main line stages the existing story; side quests hang off townsfolk.
# ---------------------------------------------------------------------------
QUESTS = {
    # ---- main story line -------------------------------------------------
    "main": _q(
        "main", "The Hollow Spring",
        "Aetheria's Spring has gone quiet and its guardian fallen hollow. "
        "Mend the bond.",
        "Mentor Wren", main=True,
        objectives=[
            _o("flag", "Choose your first Aether from Mentor Wren.",
               flag="got_starter_kit"),
            _o("reach", "Leave Vale Village to the east for Whisper Route.", map="whisper"),
            _o("defeat", "Best Rival Kade on the route.", flag="rival1_beaten"),
            _o("reach", "Press on into the Hollow Grove.", map="grove"),
            _o("defeat", "Get past Ranger Sela at the grove.",
               flag="ranger1_beaten"),
            _o("collect", "Find the Spring Key, lost in the grove.",
               item="spring_key", n=1),
            _o("reach", "Climb through the sealed gate to the Aether Spring.",
               map="spring"),
            _o("defeat", "Soothe the hollow guardian, Nullith.",
               flag="nullith_beaten"),
        ],
        rewards={"coin": 1000, "char_xp": 80,
                 "items": [("aether_crystal", 1)]},
    ),

    "coast_main": _q(
        "coast_main", "The Bell Below", "The restored Spring woke an echo beneath the coast. "
        "Keeper Fen asks you to follow it to the Tidevault.", "Keeper Fen", main=True,
        objectives=[
            _o("flag", "Light the Dune Lantern on the Breakwater.", flag="coast_lantern_dune"),
            _o("flag", "Light the lantern at the west end of the boardwalk.", flag="coast_lantern_walk"),
            _o("flag", "Light the Sea Lantern by the vault landing.", flag="coast_lantern_sea"),
            _o("defeat", "Enter the Tidevault and calm Bellreign.", flag="bellreign_calmed"),
            _o("talk", "Tell Keeper Fen what rang beneath the coast.", who="Keeper Fen"),
        ], rewards={"coin": 1200, "char_xp": 140, "items": [("prime_crystal", 3), ("sigil_shard", 2)]},
    ),

    "starwell_main": _q(
        "starwell_main", "Light on the Pass", "Warden Isel opened Frostmere’s northern door. Restore the Starwell trail beacon.",
        "Warden Isel", main=True, objectives=[
            _o("collect", "Take the map from the Starwell entrance room.", item="starwell_map"),
            _o("flag", "Push the carved stone onto the switch.", flag="starwell_plate"),
            _o("flag", "Find the small key and open the inner door.", flag="starwell_door"),
            _o("defeat", "Calm the Starwell Sentinel.", flag="starwell_guardian"),
            _o("talk", "Report back to Warden Isel.", who="Warden Isel"),
        ], rewards={"coin": 1600, "char_xp": 200, "items": [("aether_crystal", 2)]}),
    "luma_survey": _q(
        "luma_survey", "Tracks by Starlight", "Find Luma’s survey lens beside the frozen pond.", "Guide Luma",
        objectives=[_o("collect", "Search the pond bank.", item="survey_lens"),
                    _o("talk", "Return the lens to Guide Luma.", who="Guide Luma", take="survey_lens")],
        rewards={"coin": 420, "char_xp": 65}),
    "luma_night": {**_q(
        "luma_night", "Wings After Dark", "Guide Luma wants to record a Noctisk’s wing markings.", "Guide Luma",
        objectives=[_o("bond", "Find a Noctisk in the reeds after dusk.", species="noctisk"),
                    _o("talk", "Show Guide Luma the Noctisk.", who="Guide Luma")],
        rewards={"coin": 600, "char_xp": 95, "items": [("insight_tonic", 1)]}),
        "requires": ["luma_survey"]},
    "bem_patrol": _q(
        "bem_patrol", "Clear the Trail", "Check in after Hiker Bem’s practice patrol on Whisper Route.", "Elder Mara",
        objectives=[_o("defeat", "Win Hiker Bem’s practice battle.", flag="hiker1_beaten"),
                    _o("talk", "Report to Elder Mara.", who="Elder Mara")],
        rewards={"coin": 200, "char_xp": 30}),
    "catalog_reward": _q(
        "catalog_reward", "Aetheria Indexed", "Scholar Aldo wants a complete bondable catalog.", "Scholar Aldo",
        objectives=[_o("flag", "Bond every bondable Aether.", flag="catalog_complete"),
                    _o("talk", "Show the finished iDentifi to Scholar Aldo.", who="Scholar Aldo")],
        rewards={"coin": 1600, "items": [("aether_crystal", 3)]}),

    # ---- side quests -----------------------------------------------------
    'echo_trail': {**_q(
        'echo_trail', 'The Singing Cut', 'Ranger Sela wants to reopen the old supply trail from the grove to the coast.',
        'Ranger Sela', [_o('flag', 'Use Stonebreak west of the south pond on Whisper Route.', flag='echo_entry'),
                        _o('flag', 'Light all three crystals in Echo Cut together.', flag='echo_link'),
                        _o('talk', 'Report to Ranger Sela in Hollow Grove.', who='Ranger Sela')],
        rewards={'coin': 350, 'char_xp': 60}), 'requires_flag': 'ranger1_beaten'},
    "pond_echo": {**_q(
        "pond_echo", "Two Little Taps", "A patient at Vale Clinic needs help putting a restless Pebblit to sleep.",
        "Patient", [_o("flag", "Listen at Vale pond with your lead Aether.", flag="heard_pond"),
                    _o("talk", "Return to the patient at Vale Clinic.", who="Patient")],
        rewards={"coin": 120, "items": [("trail_treat", 2)]}), "partner": True},
    "shell_song": {**_q(
        "shell_song", "A Song for Pim", "Little Pim wants to hear the sea. Walk or share treats to build friendship.",
        "Little Pim", [_o("flag", "Check the shell with a lead at 5 friendship.", flag="heard_shell"),
                       _o("talk", "Sing the three notes to Pim at Vale Home.", who="Little Pim")],
        rewards={"coin": 300, "items": [("sigil_shard", 1), ("prime_crystal", 1)]}),
        "requires": ["pond_echo"], "partner": True},
    "tavi_shoalfin": _q(
        "tavi_shoalfin", "Lights in the Shallows", "Use Tavi's fishing line at the end of "
        "Saltwind pier, or search for a Shoalfin in the beach tracks.", "Tavi",
        objectives=[
            _o("bond", "Bond a Shoalfin.", species="shoalfin"),
            _o("talk", "Show Tavi the Shoalfin. You can keep it.", who="Tavi"),
        ], rewards={"coin": 260, "char_xp": 35, "items": [("prime_crystal", 2)]},
    ),
    'rainbell': {**_q(
        'rainbell', 'The Rainbell Derby', 'Tavi stitched a coat in the colors of the harbor. Earn two stamps to try it on.',
        'Tavi', [_o('flag', 'Bond two pier Aethers during Rain.', flag='rainbell_won'),
                 _o('talk', 'Show Tavi your completed stamps.', who='Tavi')],
        rewards={'coin': 220, 'char_xp': 45}), 'requires': ['tavi_shoalfin']},
    "olin_cargo": _q(
        "olin_cargo", "Washed Ashore", "A storm swept Olin's shipping records away. Search "
        "the beach south of the Breakwater boardwalk.", "Dockhand Olin",
        objectives=[
            _o("collect", "Find Olin's Trade Satchel on the Breakwater.", item="trade_satchel"),
            _o("talk", "Return the satchel to Olin at the chandlery.", who="Dockhand Olin", take="trade_satchel"),
        ], rewards={"coin": 360, "char_xp": 45, "items": [("greater_salve", 2)]},
    ),
    'hollow_beyond': {**_q(
        'hollow_beyond', 'The Trail Beyond the Mill',
        'Miller Toma wants the old trail to Verdant Hollow reopened.', 'Miller Toma',
        objectives=[_o('flag', 'Restore the Hushwater Mill.', flag='mill_restored'),
                    _o('reach', 'Follow the reopened trail into Verdant Hollow.', map='verdant_village'),
                    _o('talk', 'Report to Keeper Aria.', who='Keeper Aria')],
        rewards={'coin': 650, 'char_xp': 90, 'items': [('trail_treat', 2)]}),
        'requires_flag': 'mill_entry'},
    'root_song': {**_q(
        'root_song', 'The Rootsong Sanctuary',
        'Keeper Aria asks you to restore the sanctuary and calm its guardian.', 'Keeper Aria',
        objectives=[_o('flag', 'Open the root gate in Verdant Hollow.', flag='verdant_entry'),
                    _o('flag', 'Raise the root bridge.', flag='root_bridge'),
                    _o('flag', 'Learn Tidewalk from the sanctuary spring.', flag='tidewalk'),
                    _o('defeat', 'Calm the Rootsong Guardian.', flag='root_guardian'),
                    _o('talk', 'Report to Keeper Aria.', who='Keeper Aria')],
        rewards={'coin': 1500, 'char_xp': 180, 'items': [('aether_crystal', 1), ('prime_crystal', 2)]}),
        'requires': ['hollow_beyond']},
    'lantern_run': {**_q(
        'lantern_run', 'The Lantern Run',
        'Herbalist Fen wants to wake the lilies in Verdant Hollow. Trace the old water line from the mill to the grove.',
        'Herbalist Fen', objectives=[
            _o('flag', 'Part the vines in the northwest mill yard.', flag='wickroot_open'),
            _o('flag', 'Read the flame shrine inside the cellar.', flag='emberlight'),
            _o('flag', 'Light the west torch with Emberlight.', flag='wickroot_west'),
            _o('flag', 'Carry the flame to the east torch.', flag='wickroot_east'),
            _o('flag', 'Kindle the great brazier to the north.', flag='volt_charge'),
            _o('flag', 'Charge the lift west of the Spring gate in Hollow Grove.', flag='coilworks_open'),
            _o('flag', 'Push the stone onto the plate in the Coilworks.', flag='coilworks_plate'),
            _o('flag', 'Charge the pump in the north hall.', flag='hollow_pump'),
            _o('talk', 'Return to Herbalist Fen in Verdant Hollow.', who='Herbalist Fen')],
        rewards={'coin': 800, 'char_xp': 100, 'items': [('insight_tonic', 1), ('trail_treat', 3)]}),
        'requires_flag': 'root_guardian', 'partner': True},
    'mill_reedpip': _q(
        'mill_reedpip', 'A Call from the Reeds',
        'A tiny Aether is trapped in the flooded mill yard.', 'Miller Apprentice',
        objectives=[_o('bond', 'Bond the Reedpip at Hushwater Mill.', species='reedpip'),
                    _o('talk', 'Show the Reedpip to the mill apprentice.', who='Miller Apprentice')],
        rewards={'coin': 300, 'char_xp': 50, 'items': [('trail_treat', 3)]}),

    "kade_starter_lesson": _q(
        "kade_starter_lesson", "First Bonds",
        "Rival Kade put up a Prime Card as a reward for your first wild bond.",
        "Rival Kade",
        objectives=[
            _o("flag", "Bond any wild Aether.", flag="bonded_wild_aether"),
        ],
        rewards={"coin": 150, "items": [("prime_crystal", 1)]},
    ),

    "edda_finnow": _q(
        "edda_finnow", "A Catch for Gran",
        "Gran Edda misses the Finnow that once crowded the Vale pond. "
        "Bond one for her to admire.",
        "Gran Edda",
        objectives=[
            _o("bond", "Bond a Finnow.", species="finnow", n=1),
        ],
        rewards={"coin": 200, "items": [("greater_salve", 2), ("sigil_shard", 1)]},
    ),

    'chasing_skies': {**_q(
        'chasing_skies', 'Chasing Skies',
        'Fisher Pell remembers a song carried by three brass vanes. Wait at each for the right sky, then listen with a partner.',
        'Fisher Pell', objectives=[
            _o('flag', 'Listen in Rain north of Vale pond.', flag='vane_reed'),
            _o('flag', 'Listen in Harsh Sun near Whisper practice.', flag='vane_petal'),
            _o('flag', 'Listen in a Gale Storm west of Breakwater practice.', flag='vane_shell'),
            _o('talk', 'Bring the wind song to Fisher Pell in Vale.', who='Fisher Pell')],
        rewards={'coin': 450, 'char_xp': 65, 'items': [('prime_crystal', 3), ('trail_treat', 2)]}),
        'partner': True},

    "pell_salves": _q(
        "pell_salves", "Stocking the Pack",
        "Fisher Pell says no bonder should head up the route empty-handed. "
        "Carry a few Salves.",
        "Fisher Pell",
        objectives=[
            _o("collect", "Hold 3 Salves.", item="salve", n=3),
        ],
        rewards={"coin": 120, "char_xp": 20},
    ),
}

MAIN_QUEST_ID = "main"


# ---------------------------------------------------------------------------
# State helpers (operate on GameData via its quest accessors)
# ---------------------------------------------------------------------------
def status(save, qid):
    return save.quests.get(qid, NOT_STARTED)


def is_active(save, qid):
    return status(save, qid) == ACTIVE


def is_done(save, qid):
    return status(save, qid) == DONE


def step_index(save, qid):
    return save.quest_step.get(qid, 0)


def current_objective(save, qid):
    """The objective dict the player is working on, or None if done/not started."""
    if status(save, qid) != ACTIVE:
        return None
    objs = QUESTS[qid]["objectives"]
    i = step_index(save, qid)
    return objs[i] if 0 <= i < len(objs) else None


def can_offer(save, qid):
    quest = QUESTS[qid]
    return ((not quest.get('partner') or save.party.lead is not None)
            and (not quest.get('requires_flag') or save.has_flag(quest['requires_flag']))
            and all(is_done(save, req) for req in quest.get('requires', ())))


def start(save, qid):
    """Begin a quest if it hasn't started. Returns the start message lines, or
    None if the quest is unknown or already started/done.

    After starting, immediately advances past any leading objective whose
    *live-state* condition is already satisfied (a `flag`/`collect`/`bond`/
    `defeat` first step). Event-only objectives (`reach`/`talk`) cannot clear on
    start - they need their own `notify(...)` from the matching game event.
    """
    if qid not in QUESTS or status(save, qid) != NOT_STARTED:
        return None
    save.quests[qid] = ACTIVE
    save.quest_step[qid] = 0
    msgs = [f"New quest: {QUESTS[qid]['title']}"]
    msgs += _advance_while_met(save, qid)
    return msgs


# ---------------------------------------------------------------------------
# Objective evaluation
# ---------------------------------------------------------------------------
def _bonded_count(save, species=None):
    n = 0
    for a in list(save.party.members) + list(save.party.reserve):
        if species is None or a.species_id == species:
            n += 1
    return n


def _objective_met(save, obj, event):
    """Is this objective satisfied, given live state and the latest event?"""
    kind = obj["kind"]
    if kind == "flag":
        return save.has_flag(obj["flag"])
    if kind == "defeat":
        return save.has_flag(obj["flag"])
    if kind == "collect":
        return save.inventory.count(obj["item"]) >= obj.get("n", 1)
    if kind == "bond":
        return _bonded_count(save, obj.get("species")) >= obj.get("n", 1)
    if kind == "reach":
        return event.get("event") == "reach" and event.get("map") == obj["map"]
    if kind == "talk":
        return (event.get("event") == "talk" and event.get("who") == obj["who"]
                and (not obj.get("take") or save.inventory.has(obj["take"])))
    return False


def _adventure_objective_met(save, obj, event):
    """Extension point for field-tool objectives without changing old quests."""
    if obj.get('kind') == 'flag':
        return save.has_flag(obj['flag'])
    return False


def _advance_while_met(save, qid, event=None):
    """Advance a quest past every objective currently met; grant rewards if it
    finishes. Returns a list of message strings."""
    event = event or {}
    msgs = []
    objs = QUESTS[qid]["objectives"]
    while is_active(save, qid):
        i = step_index(save, qid)
        if i >= len(objs):
            break
        if not (_objective_met(save, objs[i], event)
                or _adventure_objective_met(save, objs[i], event)):
            break
        if objs[i].get("take"):
            save.inventory.remove(objs[i]["take"], 1)
        save.quest_step[qid] = i + 1
        # 'reach'/'talk' fire only on their own event; clear it so we don't
        # advance two such objectives on one trigger.
        if objs[i]["kind"] in ("reach", "talk"):
            event = {}
        if save.quest_step[qid] >= len(objs):
            save.quests[qid] = DONE
            if getattr(save, 'tracked_quest', None) == qid:
                save.tracked_quest = None
            msgs += _grant(save, qid)
    return msgs


def _grant(save, qid):
    """Apply a finished quest's rewards. Returns message strings."""
    from .data import ITEMS
    q = QUESTS[qid]
    r = q["rewards"]
    # finishing a quest is an act of helping the folk of Aetheria
    save.kindness = getattr(save, "kindness", 0) + 1
    msgs = [f"Quest complete: {q['title']}!"]
    got = []
    if r.get("coin"):
        save.money += r["coin"]
        got.append(f"{r['coin']} coin")
    for iid, n in r.get("items", []):
        save.inventory.add(iid, n)
        got.append(ITEMS[iid]["name"] + (f" x{n}" if n > 1 else ""))
    if r.get("char_xp"):
        # GameData.gain_char_xp returns level-up events; surface them simply.
        for _, lvl, stat in save.gain_char_xp(r["char_xp"]):
            msgs.append(f"You reached Trainer Lv {lvl}!")
        got.append(f"{r['char_xp']} Trainer EXP")
    if got:
        msgs.append("Reward: " + ", ".join(got) + ".")
    return msgs


def notify(save, event, **params):
    """Tell the quest system something happened, then advance any active quest
    whose current objective is now met. Returns a list of message strings (may
    be empty). `event` is a short kind string ('reach', 'talk', 'bond',
    'defeat', 'collect', 'flag'); params carry detail (map=, who=, ...)."""
    ev = {"event": event}
    ev.update(params)
    msgs = []
    for qid in QUESTS:
        if is_active(save, qid):
            msgs += _advance_while_met(save, qid, ev)
    return msgs


def active_quests(save):
    return [qid for qid in QUESTS if is_active(save, qid)]


def completed_quests(save):
    return [qid for qid in QUESTS if is_done(save, qid)]
