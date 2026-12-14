"""
Spiritbound - data tables.

Defines the six elements and their effectiveness chart, the move list, the
Aether species roster, and the item list. Pure data + a few rule helpers; no
pygame imports so it can be unit-tested in isolation.

Written by LJ "HawaiizFynest" Eblacas
"""

import math
import random

# ---------------------------------------------------------------------------
# Elements and the type-effectiveness chart
#
# Two intuitive triangles:
#   Ember > Verdant > Tide > Ember        (fire > nature > water > fire)
#   Bolt  > Gale    > Terra > Bolt        (storm > wind > earth > storm)
# Super-effective = 2.0, resisted = 0.5, everything else 1.0.
# ---------------------------------------------------------------------------
ELEMENTS = ["Ember", "Verdant", "Tide", "Bolt", "Gale", "Terra"]

_SUPER = {
    ("Ember", "Verdant"), ("Verdant", "Tide"), ("Tide", "Ember"),
    ("Bolt", "Gale"), ("Gale", "Terra"), ("Terra", "Bolt"),
}
_WEAK = {(d, a) for (a, d) in _SUPER}


def type_multiplier(attack_type, defend_type):
    if attack_type is None or defend_type is None:
        return 1.0
    if (attack_type, defend_type) in _SUPER:
        return 2.0
    if (attack_type, defend_type) in _WEAK:
        return 0.5
    return 1.0


def weaknesses(defend_type):
    """Element types that hit this type for super-effective (2.0) damage."""
    if defend_type is None:
        return []
    return [a for a in ELEMENTS if type_multiplier(a, defend_type) == 2.0]


def resistances(defend_type):
    """Element types this type resists (0.5 damage)."""
    if defend_type is None:
        return []
    return [a for a in ELEMENTS if type_multiplier(a, defend_type) == 0.5]


def matchup_score(cand_type, foe_types):
    """How a candidate of `cand_type` fares against the foe type(s).

    Pure: takes element-name strings only (no creatures), so it's trivially
    testable and stays pygame-free. `foe_types` is one type or an iterable of
    them (multi-enemy battles aggregate across every living foe).

    Combines two dimensions per foe:
      offense  - the candidate's STAB hitting the foe  (2.0 good / 0.5 bad)
      defense  - the foe's STAB hitting the candidate   (2.0 bad  / 0.5 good)
    Returns a net float: > 0 favors the candidate, < 0 favors the foe(s).
    """
    if isinstance(foe_types, str) or foe_types is None:
        foe_types = [foe_types]
    net = 0.0
    for ft in foe_types:
        if ft is None:
            continue
        # offense: +1 super-effective, -1 resisted, 0 neutral
        off = type_multiplier(cand_type, ft)
        net += 1.0 if off > 1.0 else -1.0 if off < 1.0 else 0.0
        # defense: foe hitting us is bad, so the sign is flipped
        dfn = type_multiplier(ft, cand_type)
        net += -1.0 if dfn > 1.0 else 1.0 if dfn < 1.0 else 0.0
    return net


def matchup_verdict(cand_type, foe_types):
    """A `+` / `-` / `''` recommendation tag from `matchup_score`."""
    s = matchup_score(cand_type, foe_types)
    if s > 0:
        return "+"
    if s < 0:
        return "-"
    return ""


# ---------------------------------------------------------------------------
# Stat-stage multipliers (for in-battle buffs/debuffs, range -6..+6)
# ---------------------------------------------------------------------------
def stage_mult(stage):
    stage = max(-6, min(6, stage))
    if stage >= 0:
        return (2 + stage) / 2.0
    return 2.0 / (2 - stage)


# ---------------------------------------------------------------------------
# Status conditions (one major status at a time, like the classics)
#   abbr / color  - HUD badge
#   tick          - fraction of max HP lost at end of each turn (0 = none)
#   skip_chance   - chance the afflicted can't act this turn (paralysis)
#   sleep         - True if it skips turns until it wakes (uses status_turns)
#   phys_cut      - multiplier on the afflicted's *physical* damage dealt (burn)
#   catch_mult    - catch-rate bonus while afflicted (poison's old 1.5)
#   inflict / cure / wake - flavor text
# ---------------------------------------------------------------------------
def _st(abbr, color, verb, **kw):
    d = {"abbr": abbr, "color": color, "verb": verb,
         "tick": 0.0, "skip_chance": 0.0, "sleep": False,
         "phys_cut": 1.0, "catch_mult": 1.0}
    d.update(kw)
    return d


STATUSES = {
    "poison":    _st("PSN", (196, 138, 226), "was poisoned",
                     tick=1.0 / 8, catch_mult=1.5),
    "burn":      _st("BRN", (244, 134, 86), "was burned",
                     tick=1.0 / 8, phys_cut=0.5),
    "paralysis": _st("PAR", (236, 214, 92), "was paralyzed",
                     skip_chance=0.25, catch_mult=1.5),
    "sleep":     _st("SLP", (150, 168, 220), "fell asleep",
                     sleep=True, catch_mult=2.0),
}

# How long sleep lasts, in turns (inclusive range), rolled on infliction.
SLEEP_MIN, SLEEP_MAX = 1, 3


# ---------------------------------------------------------------------------
# Weather (a battle-wide modifier)
#   boost / weaken - element types whose damage is scaled (1.5x / 0.5x)
#   chip           - fraction of max HP non-immune combatants lose each turn
#   immune         - element types that ignore the chip (e.g. Terra in sand)
# ---------------------------------------------------------------------------
def _w(name, blurb, boost=(), weaken=(), chip=0.0, immune=()):
    return {"name": name, "blurb": blurb, "boost": set(boost),
            "weaken": set(weaken), "chip": chip, "immune": set(immune)}


WEATHER = {
    "rain":      _w("Rain", "Rain pours down!",
                    boost=("Tide",), weaken=("Ember",)),
    "sun":       _w("Harsh Sun", "The sunlight turns harsh!",
                    boost=("Ember",), weaken=("Tide",)),
    "sandstorm": _w("Sandstorm", "A sandstorm kicks up!",
                    boost=("Terra",), chip=1.0 / 16,
                    immune=("Terra",)),
    "storm":     _w("Gale Storm", "A roaring gale storm builds!",
                    boost=("Bolt", "Gale"), weaken=("Terra",)),
}


def weather_mult(weather_id, attack_type):
    """Damage multiplier weather applies to a move of the given element."""
    if not weather_id:
        return 1.0
    w = WEATHER.get(weather_id)
    if not w or attack_type is None:
        return 1.0
    if attack_type in w["boost"]:
        return 1.5
    if attack_type in w["weaken"]:
        return 0.5
    return 1.0


# ---------------------------------------------------------------------------
# Experience curve
# ---------------------------------------------------------------------------
def xp_for_level(level):
    """Total XP required to *be* the given level."""
    if level <= 1:
        return 0
    return int(0.8 * level ** 3)


def xp_yield_for(defeated_species_id, defeated_level):
    base = SPECIES[defeated_species_id]["xp_yield"]
    return int(base * defeated_level / 7) + 1


# ---------------------------------------------------------------------------
# Moves
#   cat: "phys" | "spec" | "status"   (damage uses ATK vs DEF either way)
#   effect kinds: heal / heal_mp / buff / debuff / poison / status / weather
#     - "status" carries {"status": <id>, "target", optional "chance"}
#     - "weather" carries {"weather": <id>}
#   target: "self" | "enemy" | "ally"
#     - "ally" routes a heal/heal_mp/cure to a party member the player picks
#       (active OR benched); the battle opens an ally-pick step for it.
# ---------------------------------------------------------------------------
def _m(name, type, power, acc, mp, cat, effect=None, *, target="enemy"):
    return {"name": name, "type": type, "power": power, "acc": acc,
            "mp": mp, "cat": cat, "effect": effect, "target": target}


MOVES = {
    "strike":     _m("Strike", None, 35, 100, 0, "phys"),

    # Ember
    "ember":      _m("Ember", "Ember", 40, 100, 3, "spec"),
    "flamefang":  _m("Flame Fang", "Ember", 65, 95, 7, "phys"),
    "inferno":    _m("Inferno", "Ember", 92, 85, 15, "spec"),

    # Verdant
    "vinewhip":   _m("Vine Whip", "Verdant", 40, 100, 3, "phys"),
    "leafblade":  _m("Leaf Blade", "Verdant", 65, 95, 7, "phys"),
    "toxicspore": _m("Toxic Spore", "Verdant", 0, 90, 6, "status",
                     {"kind": "poison", "target": "enemy"}),
    "bloom":      _m("Bloom", "Verdant", 0, 100, 9, "status",
                     {"kind": "heal", "pct": 0.5, "target": "self"}),
    "solbeam":    _m("Sol Beam", "Verdant", 95, 85, 15, "spec"),

    # Tide
    "bubble":     _m("Bubble", "Tide", 40, 100, 3, "spec"),
    "aquajet":    _m("Aqua Jet", "Tide", 55, 100, 6, "phys"),
    "torrent":    _m("Torrent", "Tide", 90, 85, 14, "spec"),
    "breakers":   _m("Breakers", "Tide", 62, 95, 12, "spec", target="all_foes"),
    "mist":       _m("Mist", "Tide", 0, 100, 6, "status",
                     {"kind": "buff", "stat": "def", "stage": 1, "target": "self"}),

    # Bolt
    "spark":      _m("Spark", "Bolt", 40, 100, 3, "spec"),
    "voltlash":   _m("Volt Lash", "Bolt", 65, 95, 7, "phys"),
    "thunder":    _m("Thunderclap", "Bolt", 95, 80, 15, "spec"),
    "charge":     _m("Charge", "Bolt", 0, 100, 5, "status",
                     {"kind": "buff", "stat": "atk", "stage": 1, "target": "self"}),

    # Gale
    "gust":       _m("Gust", "Gale", 40, 100, 3, "spec"),
    "airslash":   _m("Air Slash", "Gale", 65, 95, 7, "spec"),
    "cyclone":    _m("Cyclone", "Gale", 90, 85, 14, "spec"),
    "tailwind":   _m("Tailwind", "Gale", 0, 100, 5, "status",
                     {"kind": "buff", "stat": "spd", "stage": 2, "target": "self"}),

    # Terra
    "pebble":     _m("Pebble Toss", "Terra", 40, 100, 3, "phys"),
    "rockfall":   _m("Rock Fall", "Terra", 65, 90, 7, "phys"),
    "quake":      _m("Quake", "Terra", 95, 80, 15, "phys"),
    "faultline":  _m("Fault Line", "Terra", 64, 90, 12, "phys", target="all_foes"),
    "harden":     _m("Harden", "Terra", 0, 100, 4, "status",
                     {"kind": "buff", "stat": "def", "stage": 1, "target": "self"}),

    # Neutral utility
    "screech":    _m("Screech", None, 0, 90, 5, "status",
                     {"kind": "debuff", "stat": "def", "stage": -1, "target": "enemy"}),
    "growl":      _m("Growl", None, 0, 90, 3, "status",
                     {"kind": "debuff", "stat": "atk", "stage": -1, "target": "enemy"}),
    "recover":    _m("Recover", None, 0, 100, 10, "status",
                     {"kind": "heal", "pct": 0.5, "target": "self"}),

    # Added variety
    "bite":       _m("Bite", None, 55, 100, 6, "phys"),
    "crunch":     _m("Crunch", None, 82, 95, 13, "phys"),
    "emberlash":  _m("Ember Lash", "Ember", 55, 100, 6, "phys"),
    "venomfang":  _m("Venom Fang", "Verdant", 52, 95, 8, "phys",
                     {"kind": "poison", "target": "enemy"}),
    "aquaheal":   _m("Aqua Heal", "Tide", 0, 100, 9, "status",
                     {"kind": "heal", "pct": 0.5, "target": "self"}),
    "shock":      _m("Shock", "Bolt", 55, 100, 6, "phys"),
    "sandblast":  _m("Sand Blast", "Terra", 55, 95, 7, "spec"),
    "gustcut":    _m("Gust Cut", "Gale", 55, 100, 6, "phys"),
    "meditate":   _m("Meditate", None, 0, 100, 0, "status",
                     {"kind": "heal_mp", "pct": 0.45, "target": "self"}),

    # ---- ally-target support (the player picks which party member) ----
    "mend":       _m("Mend", "Tide", 0, 100, 9, "status",
                     {"kind": "heal", "pct": 0.5, "target": "ally"}),
    "lifechime":  _m("Life Chime", "Verdant", 0, 100, 12, "status",
                     {"kind": "heal", "pct": 0.65, "target": "ally"}),
    "sharemind":  _m("Share Mind", None, 0, 100, 0, "status",
                     {"kind": "heal_mp", "pct": 0.4, "target": "ally"}),
    "cleanse":    _m("Cleanse", "Tide", 0, 100, 7, "status",
                     {"kind": "cure", "target": "ally"}),

    # ---- status & weather moves ----
    "scorch":     _m("Scorch", "Ember", 50, 100, 7, "spec",
                     {"kind": "status", "status": "burn", "target": "enemy", "chance": 0.30}),
    "emberveil":  _m("Ember Veil", "Ember", 0, 100, 6, "status",
                     {"kind": "status", "status": "burn", "target": "enemy", "chance": 1.0}),
    "staticbolt": _m("Static Bolt", "Bolt", 50, 100, 7, "spec",
                     {"kind": "status", "status": "paralysis", "target": "enemy", "chance": 0.30}),
    "stunsnare":  _m("Stun Snare", "Bolt", 0, 90, 6, "status",
                     {"kind": "status", "status": "paralysis", "target": "enemy", "chance": 1.0}),
    "lullaby":    _m("Lullaby", "Gale", 0, 75, 7, "status",
                     {"kind": "status", "status": "sleep", "target": "enemy", "chance": 1.0}),
    "spore":      _m("Sleep Spore", "Verdant", 0, 80, 7, "status",
                     {"kind": "status", "status": "sleep", "target": "enemy", "chance": 1.0}),
    "raindance":  _m("Rain Dance", "Tide", 0, 100, 8, "status",
                     {"kind": "weather", "weather": "rain", "target": "self"}),
    "sunflare":   _m("Sun Flare", "Ember", 0, 100, 8, "status",
                     {"kind": "weather", "weather": "sun", "target": "self"}),
    "sandveil":   _m("Sand Veil", "Terra", 0, 100, 8, "status",
                     {"kind": "weather", "weather": "sandstorm", "target": "self"}),
}


# Display names for the move-stat card (shared by the fight menu #21 and the
# move-learn screen #18). Pure data + a pure formatter, so they stay testable.
CATEGORY_NAMES = {"phys": "Physical", "spec": "Special", "status": "Status"}
STAT_NAMES = {"atk": "Attack", "def": "Defense", "spd": "Speed"}

_BLURB_TARGET = {"self": "the user", "ally": "an ally", "enemy": "the foe"}
_STATUS_VERB = {"burn": "Burns", "paralysis": "Paralyzes", "poison": "Poisons"}
_STATUS_INF = {"burn": "burn", "paralysis": "paralyze", "poison": "poison"}


def move_effect_blurb(move):
    """A short, human-readable description of a move's effect for the stat card.

    Pure (no pygame): takes a MOVES entry and returns one sentence describing
    its rider effect, or a one-line summary for a plain damaging / no-effect
    move. Reused by the fight-menu move window and the move-learn screen.
    """
    eff = move.get("effect")
    if not eff:
        if move.get("target") == "all_foes":
            return "Hits every foe on the field."
        return "No additional effect." if move.get("cat") == "status" else "Deals damage."

    kind = eff.get("kind")
    who = _BLURB_TARGET.get(eff.get("target", "enemy"), "the foe")

    if kind in ("heal", "heal_mp"):
        pct = int(round(eff.get("pct", 0) * 100))
        pool = "HP" if kind == "heal" else "MP"
        whose = "the user's" if eff.get("target") == "self" else f"{who}'s"
        return f"Restores {pct}% of {whose} {pool}."
    if kind == "buff":
        stat = STAT_NAMES.get(eff.get("stat"), eff.get("stat"))
        word = "Sharply raises" if eff.get("stage", 1) >= 2 else "Raises"
        return f"{word} the user's {stat}."
    if kind == "debuff":
        stat = STAT_NAMES.get(eff.get("stat"), eff.get("stat"))
        word = "Sharply lowers" if eff.get("stage", -1) <= -2 else "Lowers"
        return f"{word} {who}'s {stat}."
    if kind == "poison":
        return f"Poisons {who}."
    if kind == "status":
        sid = eff.get("status", "")
        chance = eff.get("chance", 1.0)
        if sid == "sleep":
            if chance >= 1.0:
                return f"Puts {who} to sleep."
            return f"{int(round(chance * 100))}% chance to put {who} to sleep."
        if chance >= 1.0:
            verb = _STATUS_VERB.get(sid, f"Inflicts {sid} on")
            return f"{verb} {who}."
        pct = int(round(chance * 100))
        return f"{pct}% chance to {_STATUS_INF.get(sid, sid)} {who}."
    if kind == "cure":
        return f"Cures {who}'s status condition."
    if kind == "weather":
        wid = eff.get("weather", "")
        wname = WEATHER.get(wid, {}).get("name", wid.capitalize())
        return f"Summons {wname.lower()}."
    return ""


# ---------------------------------------------------------------------------
# Species roster
#   base: [hp, atk, def, spd]
#   catch: 1..255 higher = easier to bond
#   shape: drawing style in ui.draw_creature
#   pal: [body, accent, dark] colors
# ---------------------------------------------------------------------------
def _s(name, type, base, catch, yield_, learnset, evolve, shape, pal, desc, *, evolve_flag=None):
    return {"name": name, "type": type, "base": base, "catch": catch,
            "xp_yield": yield_, "learnset": learnset, "evolve": evolve,
            "shape": shape, "pal": pal, "desc": desc, "evolve_flag": evolve_flag}


SPECIES = {
    # ---- Starters (evolve at 16) ----
    "cindle": _s("Cindle", "Ember", [45, 60, 40, 65], 45, 64,
                 [(1, "strike"), (1, "ember"), (6, "flamefang"),
                  (12, "screech"), (18, "inferno")],
                 (16, "pyrachs"), "blob",
                 [(236, 120, 64), (255, 196, 96), (140, 54, 30)],
                 "A restless ember-pup whose pelt smoulders when it is excited."),
    "sprigit": _s("Sprigit", "Verdant", [50, 50, 52, 48], 45, 64,
                  [(1, "strike"), (1, "vinewhip"), (6, "leafblade"),
                   (10, "toxicspore"), (14, "bloom"), (20, "solbeam")],
                  (16, "floravine"), "blob",
                  [(96, 196, 96), (196, 240, 150), (40, 110, 56)],
                  "A sprout-spirit that turns its leaf toward any source of warmth."),
    "driblet": _s("Driblet", "Tide", [48, 48, 50, 58], 45, 64,
                  [(1, "strike"), (1, "bubble"), (6, "aquajet"),
                   (12, "mist"), (18, "torrent")],
                  (16, "tidewyrm"), "blob",
                  [(78, 150, 230), (170, 220, 255), (36, 80, 150)],
                  "A droplet given will. It mimics the moods of nearby water."),

    # ---- Evolutions ----
    "pyrachs": _s("Pyrachs", "Ember", [75, 100, 68, 95], 45, 160,
                  [(18, "inferno"), (22, "scorch"), (24, "screech")],
                  (32, "solmane"), "quad",
                  [(220, 84, 52), (255, 168, 72), (110, 30, 24)],
                  "Cindle grown fierce; cinders trail from its stride."),
    "floravine": _s("Floravine", "Verdant", [80, 78, 88, 66], 45, 160,
                    [(20, "solbeam"), (24, "spore"), (26, "toxicspore")],
                    (32, "briarhart"), "quad",
                    [(72, 170, 90), (180, 230, 130), (30, 96, 50)],
                    "A coiling guardian of bramble and bloom."),
    "tidewyrm": _s("Tidewyrm", "Tide", [78, 80, 82, 92], 45, 160,
                   [(18, "torrent"), (22, "raindance"), (24, "mist")],
                   (32, "maeloryn"), "serpent",
                   [(72, 140, 220), (150, 210, 255), (32, 72, 140)],
                   "A river-serpent that rides its own current."),

    # ---- Wild ----
    "magmaw": _s("Magmaw", "Ember", [55, 65, 55, 40], 90, 70,
                 [(1, "strike"), (1, "ember"), (8, "flamefang"), (15, "inferno")],
                 None, "rock",
                 [(180, 70, 50), (255, 150, 60), (90, 28, 24)],
                 "A slow furnace-beast that hoards heat in its stony hide."),
    "thornkin": _s("Thornkin", "Verdant", [52, 58, 60, 44], 120, 60,
                   [(1, "strike"), (1, "vinewhip"), (7, "leafblade"), (13, "toxicspore")],
                   None, "blob",
                   [(110, 160, 80), (200, 220, 120), (54, 90, 44)],
                   "A bramble-imp that bristles when cornered."),
    "coralisk": _s("Coralisk", "Tide", [58, 55, 66, 50], 100, 66,
                   [(1, "strike"), (1, "bubble"), (8, "aquajet"), (14, "torrent")],
                   None, "serpent",
                   [(96, 170, 200), (180, 230, 220), (40, 96, 130)],
                   "A reef-dweller armoured in living coral."),
    "sparrk": _s("Sparrk", "Bolt", [40, 55, 40, 75], 130, 60,
                 [(1, "strike"), (1, "spark"), (7, "voltlash"), (13, "charge")],
                 (18, "voltagon"), "wisp",
                 [(240, 206, 80), (255, 240, 150), (150, 120, 30)],
                 "A jittery spark-mote that never holds still."),
    "voltagon": _s("Voltagon", "Bolt", [70, 92, 62, 105], 60, 160,
                   [(18, "thunder"), (20, "staticbolt"), (22, "charge")],
                   (32, "tempestride"), "quad",
                   [(236, 196, 64), (255, 230, 120), (130, 100, 24)],
                   "A storm coiled into muscle and crackling fur."),
    "zephlit": _s("Zephlit", "Gale", [44, 52, 44, 80], 130, 60,
                  [(1, "strike"), (1, "gust"), (7, "airslash"), (10, "meditate"), (13, "tailwind")],
                  (18, "galecrest"), "wisp",
                  [(160, 220, 220), (220, 250, 250), (80, 150, 160)],
                  "A wind-wisp that drifts wherever the breeze leads."),
    "galecrest": _s("Galecrest", "Gale", [66, 84, 60, 112], 60, 160,
                    [(18, "cyclone"), (20, "lullaby"), (22, "tailwind")],
                    (32, "cirrhawk"), "bird",
                    [(140, 210, 220), (210, 245, 250), (64, 130, 150)],
                    "A crested raptor that nests in the eye of storms."),
    "plumage": _s("Plumage", "Gale", [50, 60, 50, 72], 110, 64,
                  [(1, "strike"), (1, "gust"), (8, "airslash"), (15, "cyclone")],
                  None, "bird",
                  [(180, 200, 230), (230, 240, 250), (90, 110, 150)],
                  "A plume-tailed flyer fond of high, lonely cliffs."),
    "pebblit": _s("Pebblit", "Terra", [55, 58, 72, 34], 130, 60,
                  [(1, "strike"), (1, "pebble"), (7, "rockfall"), (13, "harden")],
                  (18, "boulderon"), "rock",
                  [(180, 140, 86), (220, 190, 130), (110, 80, 46)],
                  "A pebble-shelled critter that plays dead when startled."),
    "boulderon": _s("Boulderon", "Terra", [95, 88, 110, 40], 50, 170,
                    [(18, "quake"), (21, "faultline"), (24, "harden")],
                    (32, "cragolith"), "rock",
                    [(150, 120, 80), (200, 170, 120), (90, 66, 40)],
                    "A mountain in miniature; the ground trembles at its step."),
    "tunneler": _s("Tunneler", "Terra", [60, 66, 60, 54], 110, 66,
                   [(1, "strike"), (1, "pebble"), (8, "rockfall"), (15, "quake")],
                   (20, "faultclaw"), "blob",
                   [(170, 130, 90), (210, 180, 130), (100, 72, 44)],
                   "A burrower that surfaces only to feed and to fight."),

    # ---- Added roster ----
    "finnow": _s("Finnow", "Tide", [42, 48, 40, 62], 130, 60,
                 [(1, "strike"), (1, "bubble"), (7, "aquajet"), (13, "bite"), (20, "torrent")],
                 (20, "marlance"), "fish",
                 [(72, 150, 225), (180, 225, 255), (34, 80, 150)],
                 "A darting stream-fish that leaps at glints of light."),
    "marlance": _s("Marlance", "Tide", [80, 94, 66, 102], 55, 168,
                   [(20, "torrent"), (22, "breakers"), (24, "aquaheal"), (26, "meditate"), (28, "mend")],
                   None, "fish",
                   [(58, 120, 210), (190, 235, 255), (26, 64, 132)],
                   "Finnow grown into a lance of muscle that spears the current."),
    "mawbug": _s("Mawbug", "Verdant", [46, 56, 52, 50], 120, 60,
                 [(1, "strike"), (1, "vinewhip"), (6, "bite"), (12, "venomfang")],
                 (18, "mantiscar"), "bug",
                 [(120, 170, 70), (210, 230, 130), (60, 96, 40)],
                 "A leaf-mimic grub with a surprising bite."),
    "mantiscar": _s("Mantiscar", "Verdant", [76, 98, 72, 86], 55, 168,
                    [(18, "leafblade"), (22, "venomfang"), (28, "crunch")],
                    None, "bug",
                    [(80, 150, 110), (190, 235, 180), (36, 90, 64)],
                    "Bladed forelimbs and a hunter's patience."),
    "cinderbat": _s("Cinderbat", "Ember", [48, 58, 46, 78], 120, 62,
                    [(1, "strike"), (1, "ember"), (7, "bite"), (14, "airslash")],
                    None, "bird",
                    [(200, 90, 70), (255, 170, 110), (96, 34, 30)],
                    "A cave-flyer that warms its wings on volcanic vents."),
    "duneworm": _s("Duneworm", "Terra", [64, 64, 66, 46], 110, 64,
                   [(1, "strike"), (1, "pebble"), (8, "sandblast"), (15, "quake")],
                   None, "serpent",
                   [(196, 168, 110), (230, 210, 150), (120, 96, 56)],
                   "It swims through loose sand as easily as water."),
    "glimmer": _s("Glimmer", "Bolt", [42, 50, 42, 74], 130, 60,
                  [(1, "strike"), (1, "spark"), (7, "shock"), (10, "meditate"), (13, "sharemind")],
                  (24, "gildarc"), "wisp",
                  [(245, 225, 120), (255, 250, 200), (150, 128, 40)],
                  "A mote of captured lightning that hums faintly."),
    "puffcap": _s("Puffcap", "Verdant", [60, 46, 54, 40], 120, 60,
                  [(1, "strike"), (1, "vinewhip"), (6, "toxicspore"), (12, "bloom")],
                  None, "blob",
                  [(210, 90, 96), (245, 230, 200), (120, 46, 52)],
                  "A cap-spirit that puffs spores when poked."),
    "craghorn": _s("Craghorn", "Terra", [72, 78, 82, 42], 90, 70,
                   [(1, "strike"), (1, "pebble"), (8, "rockfall"), (15, "quake")],
                   None, "quad",
                   [(150, 140, 130), (200, 190, 176), (86, 78, 70)],
                   "A sure-footed ridge-beast with granite horns."),
    "saltoad": _s("Saltoad", "Tide", [66, 56, 58, 46], 110, 62,
                  [(1, "strike"), (1, "bubble"), (8, "aquajet"), (12, "cleanse"), (16, "mend")],
                  None, "blob",
                  [(96, 170, 150), (190, 235, 210), (44, 96, 84)],
                  "A tide-pool toad that croaks with the surf."),
    "breezel": _s("Breezel", "Gale", [48, 54, 46, 76], 120, 60,
                  [(1, "strike"), (1, "gust"), (7, "gustcut"), (13, "tailwind")],
                  None, "bug",
                  [(170, 220, 225), (225, 250, 250), (90, 150, 158)],
                  "A dragonfly-spirit that races the wind for sport."),
    "voltkit": _s("Voltkit", "Bolt", [46, 58, 44, 70], 120, 60,
                  [(1, "strike"), (1, "spark"), (7, "shock"), (13, "charge")],
                  (22, "stormlynx"), "blob",
                  [(236, 200, 80), (255, 236, 140), (132, 102, 28)],
                  "A static-furred kit that sticks to anything it touches."),

    # ---- Saltwind Coast ----
    "shoalfin": _s("Shoalfin", "Tide", [46, 50, 47, 67], 150, 65,
                   [(1, "strike"), (1, "bubble"), (7, "aquajet"), (15, "mist")],
                   (18, "palewing"), "fish", [(71, 174, 161), (245, 210, 113), (40, 83, 111)],
                   "Its rows of gold scales blink in sequence when it turns in the shallows."),
    "palewing": _s("Palewing", "Tide", [74, 78, 68, 100], 70, 146,
                   [(1, "bubble"), (7, "aquajet"), (15, "mist"), (18, "torrent"),
                    (21, "breakers"), (23, "aquaheal")],
                   None, "fish", [(129, 166, 200), (243, 230, 171), (56, 68, 122)],
                   "This broad-finned Aether follows the lanterns' reflections out to sea."),
    "brineback": _s("Brineback", "Terra", [62, 61, 77, 36], 125, 70,
                    [(1, "strike"), (1, "pebble"), (8, "rockfall"), (13, "harden"),
                     (20, "quake"), (22, "faultline")],
                    (22, "jettyclaw"), "bug", [(174, 100, 82), (234, 176, 114), (100, 58, 69)],
                    "Salt collects in the seams of its shell. Its big claw cracks barnacles off the pier."),
    "kelpup": _s("Kelpup", "Verdant", [54, 59, 46, 70], 135, 71,
                 [(1, "vinewhip"), (1, "strike"), (7, "bite"), (13, "bloom"), (19, "leafblade")],
                 (22, "wrackhound"), "quad", [(75, 143, 116), (169, 215, 124), (37, 79, 77)],
                 "It lets the tide comb its kelp fronds and then shakes them over anyone nearby."),
    "coilume": _s("Coilume", "Bolt", [58, 60, 57, 85], 95, 94,
                  [(1, "spark"), (1, "bite"), (9, "shock"), (14, "voltlash"), (21, "staticbolt")],
                  None, "serpent", [(122, 101, 192), (246, 220, 143), (58, 42, 101)],
                  "Its ribbon tail flickers like a loose wire when it swims through flooded ruins."),
    "bellreign": _s("Bellreign", "Tide", [144, 88, 89, 69], 3, 420,
                    [(1, "aquajet"), (1, "torrent"), (1, "harden"), (1, "mist")],
                    None, "quad", [(76, 141, 146), (212, 168, 106), (48, 63, 87)],
                    "The Tidevault's guardian. It answers the Spring with the bell cradled in its shell."),

    # ---- Boss ----
    "nullith": _s("Nullith", "Bolt", [140, 96, 78, 88], 3, 400,
                  [(1, "strike"), (1, "voltlash"), (1, "thunder"),
                   (1, "screech"), (1, "charge")],
                  None, "hollow",
                  [(150, 90, 210), (230, 180, 255), (60, 30, 90)],
                  "The Hollow Guardian. Its bond with the Spring has curdled into static."),
    "rimehare": _s("Rimehare", "Gale", [62, 66, 54, 91], 120, 115,
                   [(1, "strike"), (1, "gust"), (9, "gustcut"), (16, "tailwind")],
                   (24, "snowstride"), "quad", [(138, 177, 190), (235, 246, 230), (61, 93, 121)],
                   "It folds its broad ears against the wind and leaves a pair of crescent tracks."),
    "noctisk": _s("Noctisk", "Bolt", [64, 67, 59, 88], 95, 125,
                  [(1, "spark"), (1, "gust"), (9, "shock"), (14, "voltlash"), (21, "staticbolt")],
                  None, "bird", [(98, 102, 166), (165, 211, 221), (47, 49, 88)],
                  "It emerges above Frostmere after dark. Its wing tips flash just before a storm."),

    # ---- v2.0 roster expansion: 62 original forms in 25 new families ----
    "solmane": _s("Solmane", "Ember", [105, 122, 88, 118], 35, 270,
                   [(32, "scorch"), (36, "sunflare"), (40, "inferno")], None, "quad",
                   [(218, 92, 48), (255, 211, 102), (111, 36, 35)],
                   "A solar guardian whose mane burns brighter when it protects a companion."),
    "calderruk": _s("Calderruk", "Ember", [92, 82, 98, 48], 65, 185,
                     [(20, "scorch"), (25, "emberveil"), (28, "inferno")], None, "rock",
                     [(181, 67, 48), (246, 142, 66), (77, 31, 35)],
                     "A furnace-beast that vents its stored heat through cracks in its shell."),
    "flintkid": _s("Flintkid", "Ember", [48, 54, 42, 61], 125, 62,
                    [(1, "strike"), (1, "ember"), (7, "flamefang"), (14, "scorch")], (18, "strikram"), "quad",
                    [(163, 76, 62), (241, 151, 74), (74, 39, 48)], "A curious ridge-kid that collects sparks in its horns."),
    "strikram": _s("Strikram", "Ember", [70, 78, 62, 84], 75, 145,
                    [(18, "flamefang"), (22, "scorch"), (26, "charge")], (34, "cinderhorn"), "quad",
                    [(190, 72, 48), (251, 164, 66), (78, 30, 31)], "Its flint horns crackle whenever it charges across stone."),
    "cinderhorn": _s("Cinderhorn", "Ember", [104, 96, 84, 92], 45, 260,
                      [(34, "scorch"), (38, "inferno"), (42, "emberveil")], None, "quad",
                      [(172, 53, 40), (255, 174, 70), (77, 24, 28)], "A mountain runner with two horns like burning kiln doors."),
    "wicklet": _s("Wicklet", "Ember", [45, 52, 44, 70], 135, 62,
                   [(1, "strike"), (1, "ember"), (7, "emberveil"), (14, "flamefang")], (20, "candelume"), "blob",
                   [(226, 117, 63), (255, 218, 126), (101, 45, 39)], "A lamp-nesting mouse whose tail glows when it hears a bell."),
    "candelume": _s("Candelume", "Ember", [76, 80, 72, 88], 70, 154,
                    [(20, "emberveil"), (25, "scorch"), (29, "sunflare")], None, "wisp",
                    [(213, 91, 61), (255, 218, 135), (96, 41, 47)], "A warm lantern spirit that gathers around abandoned homes."),
    "sootsnout": _s("Sootsnout", "Ember", [56, 62, 52, 46], 110, 65,
                    [(1, "strike"), (1, "ember"), (8, "bite"), (15, "scorch")], (22, "kilnboar"), "quad",
                    [(105, 56, 55), (228, 121, 62), (53, 34, 43)], "It digs ash beds and snorts a puff of harmless smoke."),
    "kilnboar": _s("Kilnboar", "Ember", [92, 98, 86, 52], 55, 170,
                   [(22, "scorch"), (27, "crunch"), (31, "inferno")], None, "quad",
                   [(114, 49, 47), (238, 127, 61), (49, 28, 35)], "A stubborn kiln-boar that guards warm nests beneath old brickwork."),
    "pepperchick": _s("Pepperchick", "Ember", [43, 47, 40, 76], 135, 60,
                      [(1, "strike"), (1, "ember"), (8, "gust"), (15, "flamefang")], (19, "flarefowl"), "bird",
                      [(213, 73, 58), (255, 196, 88), (71, 39, 50)], "Its red crest warns the flock before its first spark."),
    "flarefowl": _s("Flarefowl", "Ember", [78, 88, 68, 104], 65, 175,
                    [(19, "flamefang"), (24, "airslash"), (29, "sunflare")], None, "bird",
                    [(191, 55, 46), (255, 184, 75), (66, 30, 42)], "Its wings scatter bright embers that never burn the forest."),
    "ashdrift": _s("Ashdrift", "Ember", [50, 45, 48, 58], 120, 70,
                   [(1, "ember"), (1, "gust"), (9, "emberveil"), (16, "scorch")], (24, "scaldron"), "wisp",
                   [(87, 62, 80), (205, 109, 80), (49, 39, 60)], "A paper-thin ember spirit. The restarting Hushwater wheel teaches it to hold a mantle of steam.",
                    evolve_flag="mill_restored"),
    "scaldron": _s("Scaldron", "Ember", [88, 74, 100, 38], 95, 105,
                   [(1, "ember"), (1, "harden"), (10, "scorch"), (18, "mist")], None, "rock",
                   [(116, 61, 56), (234, 139, 76), (54, 38, 50)], "A steam-backed tortoise that hides its head in a cloud of heat."),

    "maeloryn": _s("Maeloryn", "Tide", [110, 110, 100, 112], 35, 275,
                    [(32, "torrent"), (36, "raindance"), (40, "breakers")], None, "serpent",
                    [(45, 115, 185), (126, 225, 238), (25, 58, 125)], "An ancient river serpent whose fins carry whole currents around it."),
    "foamcalf": _s("Foamcalf", "Tide", [52, 58, 46, 54], 130, 64,
                   [(1, "strike"), (1, "bubble"), (7, "aquajet"), (14, "mist")], (18, "spoutusk"), "quad",
                   [(65, 151, 177), (173, 238, 228), (30, 79, 117)], "Small tide pools gather in the soft foam along its back."),
    "spoutusk": _s("Spoutusk", "Tide", [78, 86, 72, 58], 75, 150,
                   [(18, "aquajet"), (22, "torrent"), (26, "aquaheal")], (34, "atollodon"), "quad",
                   [(52, 125, 168), (163, 229, 225), (24, 64, 110)], "Its tusks guide water into the gardens growing on its shoulders."),
    "atollodon": _s("Atollodon", "Tide", [112, 106, 108, 48], 40, 275,
                    [(34, "torrent"), (38, "breakers"), (42, "aquaheal")], None, "quad",
                    [(41, 104, 137), (139, 223, 216), (22, 56, 90)], "A living atoll that shelters small Aethers beneath its fins."),
    "dewcoil": _s("Dewcoil", "Tide", [48, 53, 48, 67], 125, 62,
                  [(1, "strike"), (1, "bubble"), (7, "mist"), (15, "aquajet")], (21, "drizznail"), "serpent",
                  [(75, 166, 188), (204, 244, 222), (33, 89, 123)], "Its spiral shell stores one bright drop of water through the dry season."),
    "drizznail": _s("Drizznail", "Tide", [82, 78, 76, 62], 62, 155,
                    [(21, "mist"), (25, "raindance"), (29, "aquaheal")], None, "serpent",
                    [(47, 123, 158), (176, 233, 220), (28, 70, 105)], "A rain-garden guardian that releases a fine mist when startled."),
    "skimlet": _s("Skimlet", "Tide", [43, 48, 40, 82], 135, 62,
                  [(1, "strike"), (1, "bubble"), (7, "aquajet"), (15, "mist")], (20, "keelcrest"), "fish",
                  [(51, 147, 184), (204, 237, 183), (26, 72, 111)], "It races across shallow water ahead of a newly opened sluice."),
    "keelcrest": _s("Keelcrest", "Tide", [76, 85, 66, 108], 62, 165,
                    [(20, "aquajet"), (24, "torrent"), (28, "breakers")], None, "fish",
                    [(42, 107, 177), (222, 226, 160), (24, 61, 128)], "Its high crest cuts a clean wake through flooded ruins."),

    "briarhart": _s("Briarhart", "Verdant", [108, 100, 112, 88], 35, 275,
                     [(32, "leafblade"), (36, "solbeam"), (40, "toxicspore")], None, "quad",
                     [(43, 126, 70), (207, 231, 120), (25, 72, 50)], "A flowering woodland guardian whose antlers shelter young sprouts."),
    "pipvine": _s("Pipvine", "Verdant", [46, 52, 45, 63], 130, 62,
                  [(1, "strike"), (1, "vinewhip"), (7, "leafblade"), (14, "bloom")], (18, "trelimb"), "blob",
                  [(65, 157, 83), (213, 236, 125), (28, 88, 53)], "A fruit thief that learns to swing from the first branch it finds."),
    "trelimb": _s("Trelimb", "Verdant", [77, 80, 72, 72], 75, 150,
                  [(18, "leafblade"), (22, "bloom"), (26, "solbeam")], (34, "arborang"), "quad",
                  [(44, 125, 76), (188, 226, 121), (24, 74, 49)], "Its long arms carry seeds from one side of the canopy to the other."),
    "arborang": _s("Arborang", "Verdant", [108, 98, 102, 78], 40, 270,
                   [(34, "leafblade"), (38, "solbeam"), (42, "spore")], None, "quad",
                   [(33, 103, 66), (173, 222, 119), (20, 63, 46)], "An old canopy spirit that remembers every path through the green."),
    "wrackhound": _s("Wrackhound", "Verdant", [84, 92, 70, 92], 62, 168,
                     [(22, "bite"), (26, "leafblade"), (30, "crunch")], None, "quad",
                     [(39, 116, 100), (171, 215, 112), (27, 73, 68)], "A kelp-coated rescue hound that follows washed-out trails home."),
    "budillo": _s("Budillo", "Verdant", [50, 56, 52, 46], 125, 61,
                  [(1, "strike"), (1, "vinewhip"), (7, "harden"), (14, "bloom")], (20, "thistleback"), "rock",
                  [(92, 143, 72), (212, 226, 125), (44, 80, 48)], "A shy bud curls into a defensive shell when footsteps approach."),
    "thistleback": _s("Thistleback", "Verdant", [88, 82, 92, 42], 60, 160,
                      [(20, "harden"), (24, "toxicspore"), (28, "leafblade")], None, "rock",
                      [(65, 113, 60), (196, 215, 111), (30, 66, 42)], "Its burr-covered back turns a quiet garden into a wall of thorns."),
    "loamlet": _s("Loamlet", "Verdant", [48, 55, 50, 50], 130, 60,
                  [(1, "strike"), (1, "vinewhip"), (8, "harden"), (15, "leafblade")], (22, "rootsnuffle"), "blob",
                  [(121, 111, 65), (196, 204, 111), (58, 67, 43)], "Its root-like nose can smell a buried seed through packed earth."),
    "rootsnuffle": _s("Rootsnuffle", "Verdant", [86, 90, 80, 44], 62, 160,
                      [(22, "harden"), (26, "toxicspore"), (30, "solbeam")], None, "quad",
                      [(92, 86, 55), (179, 195, 100), (41, 55, 39)], "A patient garden digger that reveals lost paths by moving soil."),
    "knothush": _s("Knothush", "Verdant", [62, 48, 68, 38], 115, 72,
                   [(1, "strike"), (1, "vinewhip"), (9, "spore"), (16, "harden")], None, "rock",
                   [(80, 106, 72), (183, 194, 112), (38, 65, 53)], "A shy knot of roots with a face that appears after the mill starts."),

    "tempestride": _s("Tempestride", "Bolt", [108, 112, 86, 124], 35, 280,
                       [(32, "thunder"), (36, "staticbolt"), (40, "charge")], None, "quad",
                       [(71, 74, 150), (255, 223, 100), (34, 39, 91)], "A storm runner whose hoofbeats leave electric tracks in wet ground."),
    "gildarc": _s("Gildarc", "Bolt", [72, 78, 66, 94], 68, 164,
                  [(24, "shock"), (28, "staticbolt"), (32, "sharemind")], None, "wisp",
                  [(116, 85, 156), (255, 221, 116), (54, 39, 99)], "A living tuning fork that answers ancient copper rails."),
    "stormlynx": _s("Stormlynx", "Bolt", [84, 92, 70, 108], 65, 164,
                    [(22, "shock"), (26, "voltlash"), (30, "thunder")], None, "quad",
                    [(74, 93, 142), (255, 225, 115), (39, 51, 91)], "A lightning hunter that hears a storm before the clouds arrive."),
    "pinray": _s("Pinray", "Bolt", [46, 52, 42, 83], 125, 62,
                 [(1, "strike"), (1, "spark"), (7, "shock"), (14, "charge")], (18, "magnetail"), "fish",
                 [(75, 80, 165), (241, 219, 118), (37, 42, 101)], "Its fins tug gently toward every hidden metal object."),
    "magnetail": _s("Magnetail", "Bolt", [74, 82, 62, 100], 70, 150,
                    [(18, "shock"), (22, "voltlash"), (26, "staticbolt")], (34, "auroray"), "fish",
                    [(67, 69, 143), (250, 221, 120), (32, 35, 86)], "A magnetic swimmer that pulls loose tools into a shining trail."),
    "auroray": _s("Auroray", "Bolt", [106, 98, 82, 116], 40, 270,
                   [(34, "thunder"), (38, "staticbolt"), (42, "sharemind")], None, "fish",
                   [(54, 64, 138), (233, 224, 144), (27, 32, 79)], "Its ribbon fins paint an aurora over dark water."),
    "crickit": _s("Crickit", "Bolt", [45, 48, 42, 73], 130, 61,
                  [(1, "strike"), (1, "spark"), (8, "shock"), (15, "charge")], (20, "chirrvolt"), "bug",
                  [(102, 96, 157), (255, 223, 119), (46, 45, 101)], "Its wings make a rhythm that wakes sleeping machinery."),
    "chirrvolt": _s("Chirrvolt", "Bolt", [76, 84, 66, 96], 65, 160,
                    [(20, "shock"), (24, "staticbolt"), (28, "thunder")], None, "bug",
                    [(76, 76, 145), (255, 219, 108), (35, 38, 83)], "A bright-winged caller whose song carries along power lines."),
    "tapspin": _s("Tapspin", "Bolt", [50, 58, 45, 61], 125, 62,
                  [(1, "strike"), (1, "spark"), (8, "charge"), (15, "shock")], (22, "dynamole"), "blob",
                  [(116, 78, 120), (255, 219, 108), (46, 35, 82)], "It spins in place to build a charge beneath workshop floors."),
    "dynamole": _s("Dynamole", "Bolt", [88, 96, 74, 54], 60, 165,
                   [(22, "shock"), (26, "voltlash"), (30, "staticbolt")], None, "blob",
                   [(89, 62, 108), (241, 206, 101), (36, 30, 71)], "A burrowing dynamo that powers the lamps it tunnels beneath."),

    "cirrhawk": _s("Cirrhawk", "Gale", [102, 98, 80, 126], 35, 275,
                   [(32, "cyclone"), (36, "tailwind"), (40, "airslash")], None, "bird",
                   [(100, 164, 177), (232, 248, 222), (47, 91, 116)], "A high-cliff hunter that rides the narrowest updrafts."),
    "snowstride": _s("Snowstride", "Gale", [84, 86, 74, 116], 65, 165,
                     [(24, "gustcut"), (28, "tailwind"), (32, "cyclone")], None, "quad",
                     [(113, 167, 181), (236, 250, 232), (46, 91, 117)], "Its broad paws skim drifts without breaking the snow's crust."),
    "nimblit": _s("Nimblit", "Gale", [45, 48, 42, 84], 130, 62,
                  [(1, "strike"), (1, "gust"), (7, "airslash"), (14, "tailwind")], (18, "puffleece"), "quad",
                  [(94, 168, 164), (229, 247, 220), (45, 101, 112)], "A tiny hill-runner that steals loose tufts of cloud wool."),
    "puffleece": _s("Puffleece", "Gale", [72, 76, 70, 91], 72, 150,
                    [(18, "gust"), (22, "lullaby"), (26, "tailwind")], (34, "cloudram"), "quad",
                    [(115, 190, 181), (241, 252, 228), (48, 103, 113)], "Its fleece gathers fog until the whole flock begins to float."),
    "cloudram": _s("Cloudram", "Gale", [104, 94, 84, 108], 42, 270,
                   [(34, "cyclone"), (38, "lullaby"), (42, "tailwind")], None, "quad",
                   [(91, 157, 168), (226, 247, 230), (37, 78, 104)], "A cloud-collared guardian that shepherds storms away from villages."),
    "kitefin": _s("Kitefin", "Gale", [46, 54, 42, 86], 125, 62,
                  [(1, "strike"), (1, "gust"), (8, "airslash"), (15, "tailwind")], (20, "stratosail"), "fish",
                  [(76, 157, 180), (220, 238, 190), (39, 83, 115)], "A gliding fish that catches mountain wind in its sail fins."),
    "stratosail": _s("Stratosail", "Gale", [82, 88, 70, 114], 62, 162,
                     [(20, "airslash"), (24, "cyclone"), (28, "tailwind")], None, "fish",
                     [(64, 130, 173), (228, 241, 198), (30, 72, 105)], "It leaves the river only when the air above the peaks is calm."),
    "tuftlet": _s("Tuftlet", "Gale", [44, 46, 41, 77], 132, 60,
                  [(1, "strike"), (1, "gust"), (7, "lullaby"), (14, "gustcut")], (19, "dandeluft"), "bird",
                  [(142, 184, 168), (245, 235, 164), (47, 91, 103)], "A seed-headed flier that scatters decoys on the breeze."),
    "dandeluft": _s("Dandeluft", "Gale", [78, 80, 64, 103], 62, 160,
                    [(19, "gustcut"), (23, "tailwind"), (27, "cyclone")], None, "bird",
                    [(115, 171, 166), (247, 232, 152), (40, 82, 94)], "A drifting flower-bird that can hide a whole nest in its plume."),
    "reedpip": _s("Reedpip", "Gale", [52, 49, 45, 79], 115, 75,
                  [(1, "strike"), (1, "gust"), (8, "lullaby"), (16, "tailwind")], None, "bird",
                  [(71, 157, 142), (236, 211, 126), (38, 84, 88)], "A little bell-voiced Aether that calls its family home from the reeds."),
    "whorlusk": _s("Whorlusk", "Gale", [65, 61, 70, 54], 105, 85,
                   [(1, "strike"), (1, "gust"), (9, "gustcut"), (17, "lullaby")], None, "rock",
                   [(86, 136, 154), (228, 219, 159), (42, 75, 94)], "Its spiral shell whistles whenever a hidden passage opens."),

    "faultclaw": _s("Faultclaw", "Terra", [94, 100, 90, 47], 62, 168,
                    [(20, "rockfall"), (24, "quake"), (28, "faultline")], None, "bug",
                    [(104, 75, 70), (228, 169, 106), (53, 49, 55)], "A broad-clawed excavator that senses unstable rock beneath a path."),
    "jettyclaw": _s("Jettyclaw", "Terra", [90, 94, 100, 42], 62, 170,
                    [(22, "rockfall"), (26, "harden"), (30, "faultline")], None, "bug",
                    [(111, 76, 70), (225, 173, 111), (56, 48, 52)], "Its salt-plated claw can hold fast against a breaking wave."),
    "cragolith": _s("Cragolith", "Terra", [112, 106, 128, 38], 35, 275,
                    [(32, "quake"), (36, "faultline"), (40, "harden")], None, "rock",
                    [(119, 98, 76), (218, 179, 126), (64, 52, 48)], "A walking outcrop with a bright quartz seam across its shoulders."),
    "clodlet": _s("Clodlet", "Terra", [47, 52, 55, 43], 130, 61,
                  [(1, "strike"), (1, "pebble"), (8, "harden"), (15, "rockfall")], (18, "terracub"), "blob",
                  [(133, 92, 73), (222, 171, 117), (66, 49, 49)], "A clay cub that rolls itself into a ball when it hears mining tools."),
    "terracub": _s("Terracub", "Terra", [76, 80, 82, 42], 72, 150,
                   [(18, "rockfall"), (22, "harden"), (26, "quake")], (34, "mesaursa"), "quad",
                   [(142, 98, 72), (224, 177, 121), (67, 52, 50)], "Sandstone armor grows in layers around its paws."),
    "mesaursa": _s("Mesaursa", "Terra", [110, 104, 112, 36], 40, 270,
                   [(34, "quake"), (38, "faultline"), (42, "harden")], None, "quad",
                   [(126, 83, 64), (219, 169, 113), (55, 44, 45)], "A patient mesa-bear that marks safe routes with fallen stone."),
    "fossilk": _s("Fossilk", "Terra", [50, 56, 58, 39], 125, 62,
                  [(1, "strike"), (1, "pebble"), (7, "harden"), (14, "rockfall")], (20, "triloshield"), "rock",
                  [(101, 92, 81), (213, 177, 119), (52, 51, 54)], "Tiny stone plates on its back fit together like a fossil puzzle."),
    "triloshield": _s("Triloshield", "Terra", [87, 91, 100, 34], 62, 160,
                      [(20, "harden"), (24, "rockfall"), (28, "faultline")], None, "rock",
                      [(87, 80, 75), (203, 166, 113), (46, 46, 50)], "Its three layers lock together when danger approaches."),
    "mosaikoi": _s("Mosaikoi", "Terra", [58, 60, 68, 49], 105, 83,
                   [(1, "strike"), (1, "pebble"), (9, "harden"), (17, "rockfall")], None, "fish",
                   [(104, 91, 107), (217, 178, 131), (54, 54, 67)], "A stone fish that hides among the patterns of a dry courtyard."),
    "cairnox": _s("Cairnox", "Terra", [72, 78, 75, 51], 95, 96,
                  [(1, "strike"), (1, "pebble"), (8, "rockfall"), (16, "harden")], None, "quad",
                  [(102, 94, 83), (221, 185, 130), (50, 52, 56)], "It balances bright stones between its horns to mark a safe trail."),
}


# ---------------------------------------------------------------------------
# Items
#   kind: heal_hp | heal_mp | revive | cure | full_restore | max_revive | catch | material | key | gear
# ---------------------------------------------------------------------------
def _i(name, kind, value, price, battle, field, desc, catch_mult=1.0, *, held=None):
    return {"name": name, "kind": kind, "value": value, "price": price,
            "battle": battle, "field": field, "desc": desc, "catch_mult": catch_mult,
            "held": held or {}}


ITEMS = {
    "trail_treat":   _i("Trail Treat", "material", 0, 75, False, False,
                        "A honey cake. Use Shift / X in a companion profile to share it."),
    "salve":         _i("Salve", "heal_hp", 35, 50, True, True,
                        "Restores 35 HP to one Aether."),
    "greater_salve": _i("Greater Salve", "heal_hp", 90, 140, True, True,
                        "Restores 90 HP to one Aether."),
    "ether":         _i("Ether", "heal_mp", 20, 80, True, True,
                        "Restores 20 MP to one Aether."),
    "revive":        _i("Revive", "revive", 0, 200, True, True,
                        "Revives a fainted Aether to half HP."),
    "antidote":      _i("Antidote", "cure", 0, 40, True, True,
                        "Cures poison from one Aether."),
    # Keep the legacy *_crystal IDs for existing saves.
    "bond_crystal":  _i("Bond Card", "catch", 0, 60, True, False,
                        "Bonds wild Aethers. Lower HP improves the odds.", 1.0),
    "prime_crystal": _i("Prime Card", "catch", 0, 180, True, False,
                        "Twice a Bond Card's strength. Lower HP still helps.", 2.0),
    "sigil_shard":   _i("Sigil Shard", "material", 0, 0, False, False,
                        "Bring this and a Bond Card to Mentor Wren for a Prime Card."),
    "full_restore":  _i("Full Restore", "full_restore", 0, 900, True, True,
                        "Fully restores one Aether's HP and MP and cures status."),
    "max_revive":    _i("Max Revive", "max_revive", 0, 1300, True, True,
                        "Revives a fainted Aether to full HP."),
    "aether_crystal": _i("Aether Card", "catch", 0, 1600, True, False,
                         "A rare reward with four times a Bond Card's strength.", 4.0),
    "keen_charm":   _i("Keen Charm", "gear", 0, 430, False, False,
                       "Raises the holder's critical hit chance by 8 percentage points.", held={"crit": 0.08}),
    "bond_charm":   _i("Bond Charm", "gear", 0, 360, False, False,
                       "While the holder is active, wild bond odds improve by 20%.", held={"bond": 1.20}),
    "moss_charm":   _i("Moss Charm", "gear", 0, 300, False, False,
                       "Protects the holder from being poisoned.", held={"ward": "poison"}),
    "trade_satchel": _i("Trade Satchel", "key", 0, 0, False, False,
                        "Olin's shipping records. Return them to the Harbor Chandlery."),
    "survey_lens":   _i("Survey Lens", "key", 0, 0, False, False, "Guide Luma lost it by the pond at Frostmere."),
    "starwell_map":  _i("Starwell Map", "key", 0, 0, False, False, "Open it in the Bag to inspect the Starwell."),
    "starwell_key":  _i("Starwell Key", "key", 0, 0, False, False, "Opens the inner door of the Starwell."),
    "insight_tonic": _i("Insight Tonic", "material", 0, 780, False, False,
                        "Drink from the Bag to permanently raise Trainer Insight by 1. Up to 3 per journey."),
    "spring_key":    _i("Spring Key", "key", 0, 0, False, False,
                        "An old key humming with Aether. It fits the Spring's seal."),
}

# Items offered by the shop, in order
SHOP_STOCK = ["salve", "greater_salve", "ether", "antidote", "revive",
              "bond_crystal", "prime_crystal", "trail_treat"]

# Premium goods: pricey, and only stocked once you've earned some renown.
RARE_STOCK = ["full_restore", "max_revive"]
RARE_STOCK_RANK = 5     # trainer level the shop requires to carry these


def roll_field_find(luck, rng=None):
    """Item id found after a wild win, or None. Luck raises both the chance of
    finding something and the odds that it's a rare item."""
    rng = rng or random
    if rng.random() >= 0.05 + 0.02 * luck:        # luck 3 -> 11%, luck 10 -> 25%
        return None
    roll = rng.random()
    if roll < min(0.30, 0.03 * luck):             # rare slice grows with luck
        return rng.choice(RARE_STOCK)
    if roll < 0.55:
        return "ether"
    if roll < 0.85:
        return "salve"
    return "greater_salve"
