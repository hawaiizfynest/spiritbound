"""
Spiritbound - world maps.

Each map is authored as a grid of single characters (see TILE_DEFS for the
legend). A Map instance knows how to test walkability, look up warps / signs /
NPCs / chests, roll wild encounters and render its visible tiles procedurally
(no image files). NPCs, chests and trainer battles are described as plain data
so the overworld can drive them generically.

Written by LJ "HawaiizFynest" Eblacas
"""

import random

import pygame

from . import config as C, terrain_art, world_art, echo, adventure, fieldwork, living
from .coast import COAST_MAPS
from .highlands import HIGHLAND_MAPS
from .adventure_maps import ADVENTURE_MAPS

# ---------------------------------------------------------------------------
# Tile legend:  char -> (walkable, kind)
#   kind drives both collision and rendering.
# ---------------------------------------------------------------------------
TILE_DEFS = {
    ".": (True,  "grass"),
    ",": (True,  "grass2"),
    "\"": (True, "tall"),     # tall grass -> wild encounters
    "*": (True,  "flower"),
    "=": (True,  "path"),
    "s": (True,  "sand"),
    "f": (True,  "floor"),
    "~": (False, "water"),
    "T": (False, "tree"),
    "R": (False, "rock"),
    "#": (False, "wall"),
    "S": (False, "spring"),
    "g": (False, "gate"),
    "X": (False, "void"),
    " ": (False, "void"),
    # interiors + buildings
    "d": (True,  "door"),       # building entrance (warps inside)
    "e": (True,  "exit"),       # interior exit mat (warps back outside)
    "F": (True,  "ifloor"),     # interior wood floor
    "W": (False, "iwall"),      # interior wall
    "w": (False, "window"),     # interior wall with a window
    "b": (False, "bed"),
    "t": (False, "table"),
    "c": (False, "chair"),
    "h": (False, "shelf"),
    "r": (True,  "rug"),
    "p": (False, "plant"),
    "K": (False, "counter"),
    "m": (False, "fireplace"),
    # cave / dungeon biome
    "o": (True,  "cfloor"),     # cave stone floor
    "O": (False, "cwall"),      # cave rock wall
    "v": (False, "crystal"),    # glowing crystal cluster
    "A": (False, "stalag"),     # stalagmite formation
    "L": (False, "lava"),       # lava (hazard / blocked)
    # beach / coast biome (dry sand reuses "s")
    "z": (True,  "wetsand"),    # damp shoreline sand
    "Z": (False, "sea"),        # ocean water
    "P": (False, "palm"),       # palm tree
    "B": (False, "beachrock"),  # beach boulder
    "l": (True,  "shell"),      # shell / decoration on sand
    "D": (True,  "dock"),       # wooden pier plank (fishing spot)
}


def _walkable_char(ch):
    return TILE_DEFS.get(ch, (False, "void"))[0]


def _kind(ch):
    return TILE_DEFS.get(ch, (False, "void"))[1]


# ===========================================================================
# Map grids  (validated rectangular)
# ===========================================================================
VALE_GRID = [
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "T..........................T",
    "T..#####....*....#####.....T",
    "T..#####....*....#####.....T",
    "T..#d###....*....###d#.....T",
    "T...=......======...=......T",
    "T...==================,,...T",
    "T...,......==~~~~.....,....T",
    "T..........==~~~~..........T",
    "T..........==============.=.",
    "T..........==...............",
    "T..........==.......#####..T",
    "T..........==.......#####..T",
    "T..........==.......##d##..T",
    "T.....,,...============....T",
    "T..........==.......,,.....T",
    "T..........==..............T",
    "T..........................T",
    "T..........................T",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTT",
]

WHISPER_GRID = [
    "TTTTTTTTTTTTTT..TTTTTTTTTTTTTT",
    "T.............==.............T",
    "T.............==.............T",
    "T..\"\"\"\"\"...TT.==.............T",
    "T..\"\"\"\"\"...TT.==.............T",
    "T..\"\"\"\"\"......=======........T",
    "T..\"\"\"\"\"............=........T",
    "T...................=.\"\"\"\"\"\".T",
    "T...........\"\"\"\"\"\"\".=.\"\"\"\"\"\".T",
    ".=========..\"\"\"\"\"\"\".=.\"\"\"\"\"\".T",
    ".........=..\"\"\"\"\"\"\".=========.",
    "T.\"\"\"\"\"\"\"=..\"\"\"\"\"\"\".=.\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"\"=..\"\"\"\"\"\"\".=.\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"\"=..\"\"\"\"\"\"\".=.\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"\"=..\"\"\"\"\"\"\".=........T",
    "T.\"\"\"\"\"\"\"=..........=........T",
    "T........=..........=..~~~~~.T",
    "T........============..~~~~~.T",
    "T................R.R...~~~~~.T",
    "T................RRR...~~~~~.T",
    "T............................T",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
]

GROVE_GRID = [
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "TRRR=fRR=RRRRRggRRRRRRRRRRRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRffffffffffffffffffffffRRRT",
    "TRRRRRRRRRRRffffffRRRRRfRRRRRT",
    "T...........ffffff...........T",
    "T...........ffffff....~~~~~~.T",
    "T........\"\"\"\"f==f\"\"\"\".~~~~~~.T",
    "T........\"\"\"\".==.\"\"\"\".~~~~~~.T",
    "T........\"\"\"\".==.\"\"\"\".~~~~~~.T",
    "T........\"\"\"\".==.\"\"\"\"........T",
    "T.......==============.......T",
    "T.\"\"\"\"\"\"......==..\"\"\"\"\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"......==..\"\"\"\"\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"......==..\"\"\"\"\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"......==..\"\"\"\"\"\"\"\"\"\".T",
    "T.\"\"\"\"\"\"......==..\"\"\"\"\"\"\"\"\"\".T",
    "T.............==.............T",
    "TTTTTTTTTTTTTT..TTTTTTTTTTTTTT",
]

SPRING_GRID = [
    "RRRRRRRRRRRRRRRRRRRRRRRR",
    "RXXXXXXXXXXXXXXXXXXXXXXR",
    "RXffffffffffffffffffffXR",
    "RXffffffSSSSSSSSffffffXR",
    "RXffffffSSSSSSSSffffffXR",
    "RXffffffSSSSSSSSffffffXR",
    "RXffffffSSSSSSSSffffffXR",
    "RXffffffffffffffffffffXR",
    "RXffffffffffffffffffffXR",
    "RXffRffffffffffffffRffXR",
    "RXffffffffffffffffffffXR",
    "RXffffffffffffffffffffXR",
    "RXfffffffff==fffffffffXR",
    "RXfffRfffff==fffffRfffXR",
    "RXfffffffff==fffffffffXR",
    "RXfffffffff==fffffffffXR",
    "RXXXXXXXXXX==XXXXXXXXXXR",
    "RRRRRRRRRRR..RRRRRRRRRRR",
]


# --- Building interiors (13 wide x 9 tall: fills the viewport, no void) ---
SHOP_GRID = [
    "WWwWWWWWWwWWW",
    "WhhhFFFFFhhhW",
    "WFFFFFFFFFFFW",
    "WFKKKFFFKKKFW",
    "WFFFFFFFFFFFW",
    "WFFFFFFFFFFFW",
    "WFFrrrrrrrFFW",
    "WFFFFFFFFFFFW",
    "WWWWWWeWWWWWW",
]

CLINIC_GRID = [
    "WWwWWWWWwWWWW",
    "WbbFpFFpFbbFW",
    "WFFFFFFFFFFFW",
    "WFKKKFFFKKKFW",
    "WFFFFFFFFFFFW",
    "WpFFFFFFFFFpW",
    "WFFrrrrrrrFFW",
    "WFFFFFFFFFFFW",
    "WWWWWWeWWWWWW",
]

HOUSE_GRID = [
    "WWwWWWWWWwWWW",
    "WbFFmFFFhhFFW",
    "WFFFFFFFFFFFW",
    "WFcttcFFFFFFW",
    "WFFFFFFFFppFW",
    "WFFFFFFFFFFFW",
    "WFrrrrrFFFFFW",
    "WFrrrrrFFFFFW",
    "WWWWWWeWWWWWW",
]


# ===========================================================================
# Map definitions (warps, encounter tables, npcs, chests)
#
# warp value: {"to","tx","ty","face", optional "need_item","locked"}
# npc:        {"x","y","face","pal"|"creature","name","lines",
#              optional "script","heal","shop","battle","win_lines",
#              "defeat_flag","gives","gives_flag","sign","reward","card_upgrade"}
# chest:      {"x","y","item","qty","flag"}
# ===========================================================================
MAP_DEFS = {
    "vale": {
        "name": "Vale Village",
        "grid": VALE_GRID,
        "fixtures": [
            {"x": 13, "y": 8, "art": "fish", "name": "Listen at the pond",
             "need_quest": "pond_echo", "flag": "heard_pond", "companion": True,
             "lines": ["The ripples form little rings. Someone at the clinic might know why."],
             "success": "{name} taps out two beats. A tiny voice beneath the water taps back. It's a lullaby!",
             "after": ["The pond hums the two notes your companion taught it."]},
        ],
        "buildings": [(3, 2, 5, "clinic", 4), (17, 2, 5, "home", 20),
                      (20, 11, 5, "shop", 22)],
        "encounters": [],
        "warps": {
            (27, 9):  {"to": "whisper", "tx": 1, "ty": 9, "face": "right"},
            (27, 10): {"to": "whisper", "tx": 1, "ty": 10, "face": "right"},
            (4, 4):   {"to": "clinic_in", "tx": 6, "ty": 7, "face": "up"},
            (20, 4):  {"to": "house_in",  "tx": 6, "ty": 7, "face": "up"},
            (22, 13): {"to": "shop_in",   "tx": 6, "ty": 7, "face": "up"},
        },
        "npcs": [
            {"x": 19, "y": 5, "face": "down", "pal": "mentor", "name": "Mentor Wren",
             "script": "starter", "card_upgrade": True,
             "lines": [
                 "Ah, there you are. The Aether Spring at the heart of Aetheria has gone quiet.",
                 "Its guardian, Nullith, has fallen hollow, and Aetheria's spirits are scattering.",
                 "You have the knack for bonding, I can tell. Choose a companion and go to it.",
             ],
             "gives": [("bond_crystal", 5)], "gives_flag": "got_starter_kit",
             "win_lines": ["Your Aethers are rested. Have any cards you'd like me to refine?"]},
            {"x": 5, "y": 5, "face": "down", "pal": "elder", "name": "Elder Mara", "offers": ["bem_patrol"],
             "lines": [
                 "In my youth the Spring sang at dawn. Now there is only static on the wind.",
                 "If anyone can mend the bond, it is one who bonds freely. Be careful up there.",
             ]},
            {"x": 14, "y": 15, "face": "down", "pal": "villager", "name": "Villager",
             "lines": [
                 "Tomas runs the supply shop - the building with the door down the southeast path.",
                 "And Tender Iris sees to weary Aethers in the clinic, the house up the northwest.",
             ]},
            {"x": 16, "y": 16, "face": "down", "pal": "kid", "name": "Kid",
             "lines": ["When I'm older I'm gonna bond a Voltkit! They stick to your head, you know."]},
            {"x": 17, "y": 7, "face": "left", "pal": "fisher", "name": "Fisher Pell",
             "offers": ["pell_salves", "chasing_skies"],
             "reactions": [
                 {"stat": "luck", "min": 5, "once": "pell_gift",
                  "give": ("bond_crystal", 2),
                  "lines": ["Well now - the current washed these right up at your feet.",
                            "Lucky sort, aren't you? Go on, they're yours."]},
             ],
             "lines": [
                 "Finnow used to crowd this pond. Lately they spook at the static in the air.",
                 "Bond a fast one and it'll evolve into a Marlance. Now that's a catch.",
             ]},
            {"x": 16, "y": 12, "face": "down", "pal": "scholar", "name": "Scholar Aldo", "offers": ["catalog_reward"],
             "reactions": [
                 {"stat": "insight", "min": 4,
                  "lines": ["You've a sharp eye - so here's the deeper trick:",
                            "Physical moves test a foe's Defense; elemental ones test its Sp. Def. Aim at the weaker wall.",
                            "And a nimble Aether lands more critical hits - Agility bites where Speed only races."]},
             ],
             "lines": [
                 "Six elements, two cycles. Ember bows to Tide, yet scorches Verdant. Round and round.",
                 "Match your move's element against the foe's weakness and you'll hit twice as hard.",
             ]},
            {"x": 9, "y": 7, "face": "down", "sign": True,
             "name": "Sign",
             "lines": ["VALE VILLAGE  -  A quiet corner of Aetheria, home of the Spring-tenders. Please don't feed the Magmaw."]},
        ],
        "chests": [],
    },

    "shop_in": {
        "name": "Tomas's Supplies",
        "grid": SHOP_GRID,
        "theme": "shop",
        "fixtures": [
            {"x": 3, "y": 1, "name": "Field remedies", "lines": ["Salves on the left, Ether on the right. Tomas labeled every bottle by hand."]},
            {"x": 9, "y": 1, "name": "Card rack", "lines": ["The gold-bordered Prime Cards sit behind glass. The plain ones are for everyday bonds."]},
            {"x": 4, "y": 3, "name": "Shop counter", "talk_to": "Tomas"},
            {"x": 8, "y": 3, "name": "Shop counter", "talk_to": "Tomas"},
        ],
        "encounters": [],
        "warps": {
            (6, 8): {"to": "vale", "tx": 22, "ty": 14, "face": "down"},
        },
        "npcs": [
            {"x": 6, "y": 3, "face": "down", "pal": "shop", "name": "Tomas",
             "shop": True,
             "reactions": [
                 {"stat": "charisma", "min": 4,
                  "lines": ["Ah, a friendly face! My prices always bend for folks I like.",
                            "Take a look - you'll find them kinder than the tag says."]},
             ],
             "lines": ["Welcome in! Heading into the wild? Stock up first - a bonded Aether is a hungry one."]},
            {"x": 2, "y": 7, "face": "right", "sign": True, "name": "Notice",
             "lines": ["TOMAS'S SUPPLIES  -  Cards, salves, and curios for the road ahead."]},
        ],
        "chests": [],
    },

    "clinic_in": {
        "name": "Vale Clinic",
        "grid": CLINIC_GRID,
        "theme": "clinic",
        "fixtures": [
            {"x": 2, "y": 3, "name": "Aether Sanctuary", "art": "sanctuary", "sanctuary": True},
            {"x": 2, "y": 1, "name": "Recovery cot", "lines": ["The blanket is still warm. Iris keeps a cot ready for injured Aethers."]},
            {"x": 4, "y": 3, "name": "Clinic counter", "talk_to": "Tender Iris"},
            {"x": 8, "y": 3, "name": "Clinic counter", "talk_to": "Tender Iris"},
        ],
        "encounters": [],
        "warps": {
            (6, 8): {"to": "vale", "tx": 4, "ty": 5, "face": "down"},
        },
        "npcs": [
            {"x": 6, "y": 3, "face": "down", "pal": "nurse", "name": "Tender Iris",
             "heal": True,
             "reactions": [
                 {"stat": "charisma", "min": 5, "once": "iris_gift",
                  "give": ("greater_salve", 1),
                  "lines": ["There - rested and ready. You've a kind way about you.",
                            "Here, take this. I save a few for travellers I trust."]},
             ],
             "lines": [
                 "You look road-worn. Here - let me see to your Aethers.",
                 "Rested and ready. The mint crystal on the left opens the Sanctuary. You can exchange partners there.",
             ]},
            {"x": 10, "y": 5, "face": "down", "pal": "villager", "name": "Patient",
             "offers": ["pond_echo"],
             "lines": ["My Pebblit won't sleep without the song of Vale pond. Take your partner to the rings on its west bank and listen for me."],
             "report": ["Two little taps? There, look! Pebblit's eyes are closing already. Pim at Vale Home collects songs like that."]},
        ],
        "chests": [],
    },

    "house_in": {
        "name": "Vale Home",
        "grid": HOUSE_GRID,
        "theme": "home",
        "fixtures": [
            {"x": 4, "y": 1, "name": "Hearth", "lines": ["A kettle hisses over the embers. Someone has set out a second cup."]},
            {"x": 8, "y": 1, "name": "Family bookshelf", "lines": ["An old coastal saying fills the page. One light for the dunes, one for the walkers, and one for those at sea."]},
            {"x": 5, "y": 3, "name": "Kitchen table", "lines": ["Gran Edda left a little dish of honey cakes here for Pim."]},
        ],
        "encounters": [],
        "warps": {
            (6, 8): {"to": "vale", "tx": 20, "ty": 5, "face": "down"},
        },
        "npcs": [
            {"x": 8, "y": 5, "face": "down", "pal": "elder", "name": "Gran Edda",
             "offers": ["edda_finnow"],
             "lines": [
                 "Make yourself at home, dear. The kettle's always on for a bonder.",
                 "They say the Spring chose this valley because the folk here share so freely.",
             ]},
            {"x": 3, "y": 5, "face": "right", "pal": "kid", "name": "Little Pim",
             "offers": ["shell_song"],
             "lines": ["I can't have an Aether yet. Could you and your partner bring me the sound of the sea? Try the striped shell south of Saltwind pier."],
             "report": ["I can hear it! The pond was singing the same tune as the sea. When I turn ten, I'll follow it all the way there."]},
            {"x": 9, "y": 2, "face": "down", "pal": "scholar", "name": "Bookkeeper Toll",
             "reactions": [
                 {"stat": "insight", "min": 4,
                  "lines": ["A reader, are you? Then here's a margin note:",
                            "An Aether's element decides which wall its moves test - aim at the weaker one and the bond comes quicker, too."]},
             ],
             "lines": ["I keep three weather ledgers: the Spring's waterline, Saltwind's tides, and the first snow on Frostmere.",
                       "All three went wrong the week the Spring fell quiet. I keep the books side by side now."]},
        ],
        "chests": [
            {"x": 1, "y": 6, "item": "salve", "qty": 2, "flag": "house_chest"},
        ],
    },

    "whisper": {
        "name": "Whisper Route",
        "grid": WHISPER_GRID,
        "fixtures": [echo.cracked(18, 18, echo.ENTRY),
                     adventure.cracked(21, 17, adventure.MILL_ENTRY),
                     fieldwork.practice(5, 8, 'Whisper', [(4, 'mawbug', 'pebblit'), (7, 'voltkit', 'breezel')],
                                        'Put two partners up front in Party. Practice before taking on Kade.'),
                     fieldwork.device(10, 3, 'Flowering vines', 'vines', fieldwork.VINECALL, 'whisper_bloom',
                                      'A small chest rests beneath the blossoms.', passage=True)],
        'weather_favorites': {'sun': ('mawbug', 'thornkin'), 'rain': ('sparrk', 'voltkit')},
        "encounters": [
            ("thornkin", 26, 3, 6),
            ("sparrk",   22, 3, 6),
            ("zephlit",  22, 3, 6),
            ("pebblit",  18, 4, 6),
            ("mawbug",   20, 3, 6),
            ("voltkit",  18, 4, 6),
            ("breezel",  16, 4, 6),
        ],
        "warps": {
            (0, 9):   {"to": "vale", "tx": 25, "ty": 9, "face": "left"},
            (0, 10):  {"to": "vale", "tx": 25, "ty": 10, "face": "left"},
            (14, 0):  {"to": "grove", "tx": 14, "ty": 22, "face": "up"},
            (15, 0):  {"to": "grove", "tx": 15, "ty": 22, "face": "up"},
            (29, 10): {"to": "saltwind", "tx": 1, "ty": 8, "face": "right"},
            (18, 18): echo.passage('echo_cut', 8, 10, 'up', echo.ENTRY),
            (21, 17): adventure.passage('hushwater', 10, 10, 'up', adventure.MILL_ENTRY),
        },
        "npcs": [
            {"x": 9, "y": 12, "face": "down", "pal": "rival", "name": "Rival Kade",
             "reactions": [
                 {"stat": "charisma", "min": 5,
                  "lines": ["So the whole route's talking about you now. Figures.",
                            "Reputation won't save you here - let's see those Aethers!"]},
             ],
             "lines": [
                 "Knew I'd run into you out here. Caught anything worth bragging about yet?",
                 "Let's see what your bond is made of. Don't hold back!",
             ],
             "battle": [("zephlit", 6), ("magmaw", 7)],
             "reward": 240,
             "defeat_flag": "rival1_beaten",
             "offers": ["kade_starter_lesson"],
             "win_lines": [
                 "Tch. Your team actually listens to you. Respect.",
                 "Lower HP makes a bond easier. A Prime Card helps even when an Aether's fresh.",
                 "Go on, the Grove's just north. Watch the cavern; the wild ones there hit harder.",
             ]},
            {"x": 24, "y": 14, "face": "down", "pal": "hiker", "name": "Hiker Bem",
             "lines": [
                 "Been tromping these routes since sunup. Found a Voltkit stuck to my pack!",
                 "You look like a bonder. Quick scrap before you move on?",
             ],
             "battle": [("voltkit", 6), ("mawbug", 7)],
             "reward": 200,
             "defeat_flag": "hiker1_beaten",
             "hunt": {"sight": 4, "speed": 0.16,
                      "alert": "A challenger! You're not slipping past me!"},
             "win_lines": [
                 "Hah! Lighter on your feet than you look. Off you go.",
             ]},
            {"x": 6, "y": 20, "face": "down", "pal": "rival", "name": "Masked Bandit",
             "lines": [
                 "Heh. Nice Aethers. Be a shame if someone... relieved you of them.",
                 "Lose to me and I take the lot. Still want to try your luck?",
             ],
             "battle": [("duneworm", 8), ("cinderbat", 9)],
             "reward": 320,
             "defeat_flag": "bandit_beaten",
             "robber": "masked_bandit",
             "parley": {"min": 5, "lines": ["You’re the first to ask why I’m out here.",
                        "Fine. I’ll leave the route alone. Tell the village I can still carry my own pack."]},
             "recover_lines": [
                 "Argh - fine, fine! Take your stuff back, it's cursed luck anyway.",
                 "Your stolen items and Aethers are returned to you!",
             ],
             "win_lines": [
                 "You actually beat me. Don't let it go to your head.",
             ]},
            {"x": 22, "y": 9, "sign": True, "name": "Trail marker",
             "lines": ["East: Saltwind Harbor. North: Hollow Grove. West: Vale Village.",
                       "Old ranger trail: follow the road south to the split rock west of the pond."]},
            {"x": 2, "y": 16, "face": "down", "sign": True, "name": "Sign",
             "lines": ["WHISPER ROUTE. Wild Aethers stir in the tall grass. Lower their HP to improve your odds.",
                       "Found a Sigil Shard? Take it and a Bond Card to Mentor Wren in Vale."]},
        ],
        "chests": [
            {'x': 10, 'y': 3, 'item': 'bond_charm', 'qty': 1, 'flag': 'chest_whisper_bloom',
             'hidden_until': 'whisper_bloom'},
            {"x": 26, "y": 19, "item": "bond_crystal", "qty": 3, "flag": "chest_whisper_1"},
            {"x": 27, "y": 5, "item": "sigil_shard", "qty": 1, "flag": "chest_whisper_sigil"},
        ],
    },

    "grove": {
        "name": "Hollow Grove",
        "grid": GROVE_GRID,
        "fixtures": [echo.arch(23, 9, 'Echo Cut'),
                     fieldwork.device(8, 1, 'Dormant lift', 'coil', fieldwork.VOLT_CHARGE, fieldwork.LIFT,
                                      'The lift descends to the Grove Coilworks. Read the pump plans inside.', passage=True)],
        "weather": "sandstorm",
        "double_chance": 0.22,
        "encounters": [
            ("coralisk", 16, 9, 13),
            ("plumage",  16, 9, 13),
            ("tunneler", 16, 9, 13),
            ("magmaw",   14, 10, 14),
            ("voltagon",  8, 12, 14),
            ("galecrest", 8, 12, 14),
            ("cinderbat", 14, 9, 13),
            ("duneworm",  14, 10, 14),
            ("craghorn",  12, 10, 14),
            ("puffcap",   14, 9, 13),
            ("saltoad",   12, 9, 13),
            ("finnow",    12, 9, 13),
            ("glimmer",    8, 12, 14),
        ],
        "warps": {
            (14, 23): {"to": "whisper", "tx": 14, "ty": 1, "face": "down"},
            (23, 9): echo.passage('echo_cut', 3, 3, 'down'),
            (8, 1): adventure.passage('coilworks', 9, 13, 'up', fieldwork.LIFT),
            (15, 23): {"to": "whisper", "tx": 15, "ty": 1, "face": "down"},
            (4, 1): {"to": "frostmere", "tx": 12, "ty": 16, "face": "up",
                     "need_flag": "bellreign_calmed", "locked": "Calm the Tidevault guardian to reopen the mountain trail."},
            (14, 2):  {"to": "spring", "tx": 11, "ty": 15, "face": "up",
                       "need_item": "spring_key",
                       "locked": "A sealed gate hums with old Aether. It needs the Spring Key."},
            (15, 2):  {"to": "spring", "tx": 11, "ty": 15, "face": "up",
                       "need_item": "spring_key",
                       "locked": "A sealed gate hums with old Aether. It needs the Spring Key."},
        },
        "npcs": [
            {"x": 22, "y": 10, "face": "down", "pal": "ranger", "name": "Ranger Sela",
             "lines": [
                 "Hold there. The grove's wild ones are jumpy with the Spring gone sour.",
                 "If you mean to reach the gate, prove your team can handle the climb.",
             ],
             "battle": [("cinderbat", 12), ("craghorn", 13), ("duneworm", 12)],
             "active": 2,
             "reward": 360,
             "defeat_flag": "ranger1_beaten",
             "win_lines": [
                 "Good. Your Aethers trust you - they'll need to, up at the Spring.",
                 "The Key was lost somewhere in this grove. Search the far corners.",
                 "I'll teach you Stonebreak. Any rested partner can split a gold-veined rock. Face it and press Z or A.",
                 "Our old trail collapsed west of the south pond on Whisper Route. Can you get the crystals singing again?",
             ],
             "offers": ["echo_trail"],
             "report": [
                 "I can hear the sea through the stone again. Now we can bring supplies straight up from the Breakwater!",
                 "Step into the arch beside me. The far arch in Echo Cut leads to the coast.",
             ]},
            {"x": 8, "y": 16, "face": "down", "sign": True, "name": "Sign",
             "lines": ["HOLLOW GROVE  -  The sealed gate north leads to the Spring. The Key was lost in the grove long ago."]},
        ],
        "chests": [
            {"x": 25, "y": 17, "item": "spring_key", "qty": 1, "flag": "got_spring_key"},
            {"x": 3, "y": 17, "item": "greater_salve", "qty": 2, "flag": "chest_grove_1"},
            {"x": 24, "y": 6, "item": "prime_crystal", "qty": 1, "flag": "chest_grove_2"},
            {"x": 4, "y": 7, "item": "sigil_shard", "qty": 1, "flag": "chest_grove_sigil"},
        ],
    },

    "spring": {
        "name": "Aether Spring",
        "grid": SPRING_GRID,
        "encounters": [],
        "warps": {
            (11, 17): {"to": "grove", "tx": 14, "ty": 3, "face": "down"},
            (12, 17): {"to": "grove", "tx": 14, "ty": 3, "face": "down"},
        },
        "npcs": [
            {"x": 11, "y": 7, "face": "down", "creature": "nullith", "name": "Nullith",
             "lines": [
                 "The hollow guardian turns toward you. Static crackles where its voice should be.",
                 "It does not know you. It remembers only the Spring, and the silence that took it.",
             ],
             "battle": [("nullith", 25)], "challenge": (16, 4),
             "training_hint": "Train in Hollow Grove, just south of the Spring.",
             "boss": True, "credits": True,
             "defeat_flag": "nullith_beaten",
             "win_lines": [
                 "As the last spark fades, Nullith's form softens - and the Spring draws a long, clear breath.",
                 "Light returns to the water. Somewhere far below, the land remembers how to sing.",
                 "From far downriver, a bell answers. Someone in Saltwind Harbor must have heard it, too.",
             ]},
        ],
        "chests": [],
    },
    **COAST_MAPS,
    **HIGHLAND_MAPS,
    'echo_cut': echo.ECHO_CUT,
    **ADVENTURE_MAPS,
}

# Combine the itineraries once so the Atlas, renderer and collision system
# all reference the same NPC identities, without editing the source regions.
for _mid in living.VISITORS.keys() | living.STOPS.keys():
    _area = MAP_DEFS[_mid]
    MAP_DEFS[_mid] = {**_area, 'npcs': [*_area.get('npcs', ()), *living.VISITORS.get(_mid, ())],
                      'fixtures': [*_area.get('fixtures', ()), *living.STOPS.get(_mid, ())]}


# ===========================================================================
# Map class
# ===========================================================================
_CHUNK_TILES = 8
_GRASS_KINDS = {"grass", "grass2", "tall", "flower", "tree"}
_WALL_KINDS = {"void", "cwall", "wall", "gate", "rock"}
_WATER_PERIODS = {"water": 220, "sea": 240, "spring": 200}
_BIOMES = {"whisper": "route", "grove": "grove", "spring": "spring",
           "hushwater": "route", "verdant_village": "grove", "verdant_sanctuary": "sanctuary"}


class Map:
    def __init__(self, map_id):
        d = MAP_DEFS[map_id]
        self.id = map_id
        self.name = d["name"]
        self.grid = d["grid"]
        self.h = len(self.grid)
        self.w = max(len(r) for r in self.grid)
        # pad rows defensively (all our grids are already rectangular)
        self.grid = [r.ljust(self.w, "X") for r in self.grid]
        self.warps = d.get("warps", {})
        self.bridges = d.get('bridges', {})
        self.encounters = d.get("encounters", [])
        self.approach_flag = d.get('approach_flag')
        self.approach_encounters = d.get('approach_encounters')
        self.npcs = d.get("npcs", [])
        self.chests = d.get("chests", [])
        self.fixtures = {(f["x"], f["y"]): f for f in d.get("fixtures", [])}
        self.theme = d.get("theme")
        self.biome = d.get("biome", _BIOMES.get(map_id, self.theme if self.theme in ("coast", "vault", "snow") else "vale"))
        self.night_encounters = d.get("night_encounters")
        self.weather_encounters = dict(d.get('weather_encounters', {}))
        # Favor local species without removing any quest targets or mutating the base table.
        for sky, favorites in d.get('weather_favorites', {}).items():
            self.weather_encounters[sky] = [(sid, weight * (3 if sid in favorites else 1), lo, hi)
                                            for sid, weight, lo, hi in self.encounters]
        self.block_puzzle = d.get("block_puzzle")
        self.dark_until = d.get('dark_until')
        self.buildings = d.get("buildings", [])
        self._dressing = None
        self.weather = d.get("weather")     # optional ambient battle weather id
        self.double_chance = d.get("double_chance", 0.0)  # chance of a 2-foe wild pack
        self.tidewalk = d.get("tidewalk", False)
        self._terrain_chunks = {}

    # --- queries -----------------------------------------------------------
    def char_at(self, x, y):
        if 0 <= y < self.h and 0 <= x < self.w:
            return self.grid[y][x]
        return "X"

    def in_bounds(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def tile_walkable(self, x, y):
        return _walkable_char(self.char_at(x, y))

    def is_tall(self, x, y):
        return _kind(self.char_at(x, y)) == "tall"

    def warp_at(self, x, y):
        return self.warps.get((x, y))

    def sign_at(self, x, y):
        for n in self.npcs:
            if n.get("sign") and n["x"] == x and n["y"] == y:
                return n
        return None

    def npc_at(self, x, y):
        for n in self.npcs:
            if n["x"] == x and n["y"] == y:
                return n
        return None

    def chest_at(self, x, y):
        for ch in self.chests:
            if ch["x"] == x and ch["y"] == y:
                return ch
        return None

    def wild_table(self, night, sky=None, flags=()):
        if self.approach_flag and self.approach_flag not in flags:
            return self.approach_encounters
        if night and self.night_encounters:
            return self.night_encounters
        return self.weather_encounters.get(sky, self.encounters)

    @staticmethod
    def fishing_table(spot, sky):
        return spot.get(f'{sky}_encounters', spot['encounters'])

    def roll_encounter(self, table=None):
        """Pick (species_id, level) from the map or an interactable's table."""
        table = self.encounters if table is None else table
        if not table:
            return None
        total = sum(e[1] for e in table)
        r = random.uniform(0, total)
        upto = 0
        for sid, weight, lo, hi in table:
            upto += weight
            if r <= upto:
                return sid, random.randint(lo, hi)
        sid, _, lo, hi = table[-1]
        return sid, random.randint(lo, hi)

    # --- validation (used by tests) ---------------------------------------
    def validate(self, opened_flags=()):
        """Sanity-check authored placements. Returns a list of problems."""
        problems = []
        for (wx, wy) in self.warps:
            if not self.in_bounds(wx, wy):
                problems.append(f"{self.id}: warp at ({wx},{wy}) out of bounds")
        def has_walk_neighbor(x, y):
            return any(self.tile_walkable(x + dx, y + dy)
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for n in self.npcs:
            x, y = n["x"], n["y"]
            if not self.in_bounds(x, y):
                problems.append(f"{self.id}: npc '{n.get('name')}' at ({x},{y}) out of bounds")
            elif not has_walk_neighbor(x, y):
                problems.append(f"{self.id}: npc '{n.get('name')}' at ({x},{y}) unreachable")
        for c in self.chests:
            x, y = c["x"], c["y"]
            if not self.in_bounds(x, y):
                problems.append(f"{self.id}: chest at ({x},{y}) out of bounds")
            elif not has_walk_neighbor(x, y):
                problems.append(f"{self.id}: chest at ({x},{y}) unreachable")
        for x, y in self.fixtures:
            if not self.in_bounds(x, y) or not has_walk_neighbor(x, y):
                problems.append(f"{self.id}: fixture at ({x},{y}) unreachable")
        return problems

    # --- rendering ---------------------------------------------------------
    def _terrain_chunk(self, left, top):
        key = (left, top)
        if key not in self._terrain_chunks:
            right = min(left + _CHUNK_TILES, self.w)
            bottom = min(top + _CHUNK_TILES, self.h)
            tile = C.TILE
            layer = pygame.Surface(((right-left)*tile, (bottom-top)*tile))
            animated = []
            chunk = pygame.Rect(left * tile, top * tile, *layer.get_size())
            # Each interior already supplies a single opaque room painting.
            indoor = self.theme in world_art.ROOMS
            crowns = None
            if not indoor:
                for ty in range(top, bottom):
                    for tx in range(left, right):
                        x, y = (tx-left)*tile, (ty-top)*tile
                        kind = _kind(self.char_at(tx, ty))
                        seed = terrain_art.variant_at(tx, ty)
                        if kind in _WATER_PERIODS and self.biome != "snow":
                            mask = self._edge_mask(tx, ty, lambda neighbor: neighbor not in (kind, "void"))
                            animated.append((x, y, terrain_art.water(kind, mask, seed % 4), _WATER_PERIODS[kind]))
                        else:
                            layer.blit(self._static_tile(tx, ty, kind, seed), (x, y))
                # Include neighboring trunks whose crowns overhang this chunk.
                for ty in range(top, min(bottom + 1, self.h)):
                    for tx in range(max(left - 1, 0), min(right + 1, self.w)):
                        if self.char_at(tx, ty) == "T":
                            if crowns is None:
                                crowns = pygame.Surface(layer.get_size(), pygame.SRCALPHA)
                            sprite = terrain_art.canopy(self.biome, terrain_art.variant_at(tx, ty))
                            crowns.blit(sprite, ((tx-left)*tile - 3, (ty-top)*tile - 14))
            if self._dressing is None:
                self._dressing = world_art.map_dressing(self)
            for image, bounds in self._dressing:
                if chunk.colliderect(bounds):
                    layer.blit(image, (bounds.x - chunk.x, bounds.y - chunk.y))
            self._terrain_chunks[key] = layer, animated, crowns
        return self._terrain_chunks[key]

    def _edge_mask(self, x, y, predicate):
        return sum(1 << i for i, (dx, dy) in enumerate(terrain_art.EDGES)
                   if predicate(_kind(self.char_at(x + dx, y + dy))))

    def _static_tile(self, x, y, kind, seed):
        mask = 0
        if kind in ("wall", "door") and any(bx <= x < bx + width and by <= y < by + 3
                                           for bx, by, width, _, _ in self.buildings):
            kind = "grass"
        if kind == "path":
            mask = self._edge_mask(x, y, _GRASS_KINDS.__contains__)
        elif kind == "dock":
            mask = self._edge_mask(x, y, {"sea", "water"}.__contains__)
        elif kind in ("cwall", "wall"):
            mask = self._edge_mask(x, y, lambda neighbor: neighbor not in _WALL_KINDS)
        return terrain_art.static_tile(kind, self.biome, seed, mask)

    def draw(self, surf, cam_px, cam_py):
        """Blit cached terrain chunks and animate the visible water and spring tiles."""
        t = C.TILE
        span = _CHUNK_TILES * t
        w, h = surf.get_size()
        now = pygame.time.get_ticks()
        if cam_px < 0 or cam_py < 0 or cam_px + w > self.w*t or cam_py + h > self.h*t:
            surf.fill(C.C_VOID)
        for top in range(max(0, cam_py // span) * _CHUNK_TILES,
                         min(self.h, (cam_py + h - 1) // t + 1), _CHUNK_TILES):
            y = top*t - cam_py
            for left in range(max(0, cam_px // span) * _CHUNK_TILES,
                              min(self.w, (cam_px + w - 1) // t + 1), _CHUNK_TILES):
                x = left*t - cam_px
                layer, animated, crowns = self._terrain_chunk(left, top)
                surf.blit(layer, (x, y))
                for ax, ay, frames, period in animated:
                    sx, sy = x+ax, y+ay
                    if -t < sx < w and -t < sy < h:
                        surf.blit(frames[(now // period) % len(frames)], (sx, sy))
                if crowns is not None:
                    surf.blit(crowns, (x, y))


def get_map(map_id):
    return Map(map_id)


ALL_MAP_IDS = list(MAP_DEFS.keys())
