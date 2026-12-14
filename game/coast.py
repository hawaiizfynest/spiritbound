"""Authored maps for the Saltwind Coast. IDs and story flags are save keys."""

from . import echo, fieldwork

HARBOR_GRID = [
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTZZZZ",
    "T..*.....TT......*..........ZZZZ",
    "T..#####.........TT..*......ZZZZ",
    "T..#####...*...............zZZZZ",
    "T..##d##...................zZZZZ",
    "T....=..........*.......ssszZZZZ",
    "T....==============....sssszZZZZ",
    "T....=............=...ssBsszZZZZ",
    ".=====================sssssDDDDZ",
    "T..............*....=ssssssDDDDD",
    "T..*.........=......=ssBssszZZZZ",
    "T......*.....========sssssszZZZZ",
    "T..TT....==.........ssPsssszZZZZ",
    'T..T.....=.......""""ssslsszZZZZ',
    'T........=...."""""""sssssszZZZZ',
    'T.......*=...."""""""slBssszZZZZ',
    "T..TT....============sssssszZZZZ",
    "T...........*.......=ssPssszZZZZ",
    "TTTTTTTTTTTTTTTTTTTT=sssssszZZZZ",
]

BREAKWATER_GRID = [
    "TTTTTTTTTTTTTTTTTTTT=zzzZZZZZZZZ",
    "T...*.......T......==sssZZZZZZZZ",
    "T....TT.....T...====sssszZZZZZZZ",
    "T...*TT.........=.ssPPsszzZZZZZZ",
    "T.......*...=====ssssssssszzZZZZ",
    "T....=======..sssBslssssBsszZZZZ",
    "T....=...ssPsssszzzzsssssDzzZZZZ",
    "T....=..sssssszzzZZzzssssDzzZZZZ",
    "T....=sssssszzzZZZZZzzsssDDDDZZZ",
    "T....==sssszzZZZZZZZzzssssssDZZZ",
    "T.....=sszzZZZZZZZZZZzzsssssDDZZ",
    "T..*..==zzZZZZZZZZZZZZzzssszDZZZ",
    "T....ssDDDDDDDDDDDDDDDDDDDDDDZZZ",
    "T..PssssszZZZZZZZZZZZZZZZzsszZZZ",
    "T..ssBssszZZZZZZZZZZZzzzzsszzZZZ",
    "T..ssssssszzzZZZZzzzzzssssszZZZZ",
    "T..sslssssssssssssssssssszzZZZZZ",
    "T....sssssssBsssssssszzzzzZZZZZZ",
    "T..*...sssssssssszzzzzZZZZZZZZZZ",
    "TTTTTTTTTTTTTTTTTTTTTTZZZZZZZZZZ",
]

VAULT_GRID = [
    "OOOOOOOOOOOOOOOOOOOOOOO",
    "OovoooooOOOOOOOooooovoO",
    "OoooooovOOvvvOvoooooooO",
    "OooooooofffffffoooooooO",
    "OooooovofffffffovoooooO",
    "OooAoooofffffffoooAoooO",
    "OoooooooofffffooooooooO",
    "OOOOoooofffffffoooOOOOO",
    "OoooooovfooooofvooooooO",
    "OooooooofffffffoooooooO",
    "OooAooooof===fooooAoooO",
    "Oooooooooo===oooooooooO",
    "Oovooooooof=fooooooovoO",
    "OOOOOOOOOOOeOOOOOOOOOOO",
]

CHANDLERY_GRID = [
    "WWwWWWWWWwWWW",
    "WhhhFFFFFhphW",
    "WFFFFFFFFFFFW",
    "WFKKKFFFKKKFW",
    "WFFFFFFFFFFFW",
    "WFFrrrrrrrFFW",
    "WFFrrrrrrrFFW",
    "WpFFFFFFFFFpW",
    "WWWWWWeWWWWWW",
]

COAST_MAPS = {
    "saltwind": {
        "name": "Saltwind Harbor", "grid": HARBOR_GRID, "theme": "coast",
        "buildings": [(3, 2, 5, "chandlery", 5)],
        "weather_encounters": {
            "rain": [("kelpup", 32, 6, 8), ("shoalfin", 30, 5, 7), ("brineback", 22, 5, 8),
                     ("duneworm", 8, 5, 7), ("breezel", 8, 5, 7)],
            "storm": [("breezel", 40, 5, 7), ("brineback", 26, 5, 8), ("shoalfin", 22, 5, 7),
                      ("duneworm", 12, 5, 7)]},
        "encounters": [("shoalfin", 35, 5, 7), ("brineback", 30, 5, 8),
                       ("duneworm", 18, 5, 7), ("breezel", 18, 5, 7)],
        "warps": {
            (0, 8): {"to": "whisper", "tx": 28, "ty": 10, "face": "left"},
            (5, 4): {"to": "chandlery_in", "tx": 6, "ty": 7, "face": "up"},
            (20, 18): {"to": "breakwater", "tx": 20, "ty": 1, "face": "down"},
        },
        "npcs": [
            {"x": 2, "y": 9, "sign": True, "name": "Harbor sign",
             "lines": ["SALTWIND HARBOR. Supplies north. Fishing pier east. The Breakwater trail runs south along the beach.",
                       "Rainbell Derby: check the blue board just west of the pier. You can wait for rain there."]},
            {"x": 18, "y": 7, "face": "down", "pal": "fisher", "name": "Keeper Fen",
             "lines": ["I tend the lanterns along the Breakwater. They've gone dark since the Spring fell quiet.",
                       "The pier is still safe. If you're new to the coast, talk to Tavi at the end of it."],
             "story": {"need_flag": "nullith_beaten", "offer": "coast_main",
                       "active": ["When the Spring woke, something below the Breakwater rang back. The old lanterns can open the Tidevault.",
                                  "Read the tide chart by the trail. Light the three lanterns in its order, cross the boardwalk, and see what's answering us."],
                       "report": ["That was the vault's keeper calling to the Spring? Then we can keep the coast lit together.",
                                  "I'll leave the Tidevault open for anyone the keeper trusts. You gave this harbor back its night lights."],
                       "done": ["The Breakwater lights are holding. Look for the trail at the northwest corner of Hollow Grove. Frostmere should be open now."]}},
            {"x": 29, "y": 9, "face": "up", "pal": "kid", "name": "Tavi",
             "offers": ["tavi_shoalfin", "rainbell"],
             "lines": ["See those rings off the end of the pier? Face them and press A to cast. Press A again when the float dips.",
                       "If you bond a Shoalfin, come back and show me. I want to see where their scales light up."]},
        ],
        "fixtures": [
            {"x": 17, "y": 7, "art": "tablet", "name": "Play Signal Corner", "signal_game": True},
            {"x": 24, "y": 7, "art": "derby", "name": "Rainbell Derby", "derby": True},
            {"x": 24, "y": 13, "art": "cache", "name": "Striped shell", "companion": True,
             "need_quest": "shell_song", "flag": "heard_shell", "friendship": 5,
             "lines": ["A striped shell. Someone has scratched a little musical note into its side."],
             "success": "You hold the shell up to {name}. Together you hum the two notes from Vale. The sea answers with a third.",
             "after": ["A three-note melody drifts up from the sand."]},
            {"x": 31, "y": 8, "art": "fish", "name": "Cast a line",
             "lines": ["Borrow a line from Tavi before you try the fishing spot."], "need_quest": "tavi_shoalfin",
             "rain_encounters": [("finnow", 50, 5, 6), ("shoalfin", 35, 5, 5), ("brineback", 15, 5, 6)],
             "encounters": [("shoalfin", 65, 5, 5), ("finnow", 25, 5, 6), ("brineback", 10, 5, 6)]},
        ],
        "chests": [{"x": 25, "y": 15, "item": "bond_crystal", "qty": 3, "flag": "chest_saltwind_cards"}],
    },
    "chandlery_in": {
        "name": "Harbor Chandlery", "grid": CHANDLERY_GRID, "theme": "chandlery",
        "warps": {(6, 8): {"to": "saltwind", "tx": 5, "ty": 5, "face": "down"}},
        "npcs": [
            {"x": 6, "y": 3, "face": "down", "pal": "shop", "name": "Mira",
             "shop": ["bond_crystal", "prime_crystal", "salve", "ether", "revive", "greater_salve",
                      "keen_charm", "bond_charm", "moss_charm"],
             "lines": ["Welcome to the chandlery. I keep cards, remedies, and enough lamp oil for a long winter."]},
            {"x": 9, "y": 4, "face": "left", "pal": "hiker", "name": "Dockhand Olin",
             "offers": ["olin_cargo"],
             "lines": ["The last storm took my satchel. If it floated south, check the beach below the Breakwater boardwalk.",
                       "Bring it here if you find it. Mira's got me counting stock till those shipping records turn up."]},
        ],
        "fixtures": [
            {"x": 2, "y": 1, "name": "Lamp oil display",
             "lines": ["Small clay bottles of lamp oil. Each has a wax seal stamped with a lantern."]},
            {"x": 8, "y": 3, "name": "Shop counter", "talk_to": "Mira"},
            {"x": 4, "y": 3, "name": "Shop counter", "talk_to": "Mira"},
        ],
    },
    "breakwater": {
        "name": "Saltwind Breakwater", "grid": BREAKWATER_GRID, "theme": "coast",
        "warps": {
            (20, 0): {"to": "saltwind", "tx": 20, "ty": 17, "face": "up"},
            (8, 9): echo.passage('echo_cut', 13, 3, 'down'),
            (28, 8): {"to": "tidevault", "tx": 11, "ty": 12, "face": "up",
                      "need_flag": "coast_lantern_sea",
                      "locked": "The Tidevault door is sealed. Three lanterns stand dark along the Breakwater."},
        },
        "npcs": [
            {"x": 18, "y": 2, "sign": True, "name": "Tide chart",
             "lines": ["The old chart reads: DUNE first, BOARDWALK second, SEA last.",
                       "The dune lamp stands inland. Follow the long boardwalk to its west end for the second. The sea lamp stands at the far end, by the vault landing.",
                       "If the lanterns won't answer, speak to Keeper Fen after restoring the Spring."]},
            {"x": 7, "y": 14, "face": "up", "pal": "ranger", "name": "Scout Neri",
             "lines": ["I'm checking on wild Aethers that washed into the shallows. How about a practice bout?"],
             "battle": [("brineback", 9), ("kelpup", 10)], "reward": 340,
             "defeat_flag": "neri_beaten",
             "win_lines": ["Well held. See the tracks below the boardwalk? Try them if you're looking for a Kelpup."]},
        ],
        "fixtures": [
            echo.arch(8, 9, 'Echo Cut'),
            fieldwork.practice(17, 3, 'Breakwater', [(10, 'kelpup', 'shoalfin'), (14, 'coilume', 'brineback')],
                               'Swap your team around to try different matchups before entering the Tidevault.'),
            {"x": 12, "y": 5, "art": "lantern", "name": "Dune Lantern", "block": True,
             "need_quest": "coast_main", "flag": "coast_lantern_dune",
             "lines": ["The dune lantern is cold. Keeper Fen handles the Breakwater lights."],
             "success": "The Dune Lantern flares. A light answers from the west end of the boardwalk."},
            {"x": 7, "y": 11, "art": "lantern", "name": "Boardwalk Lantern", "block": True,
             "need_flag": "coast_lantern_dune", "flag": "coast_lantern_walk",
             "lines": ["The glass is etched with a dune. The Dune Lantern must shine first."],
             "success": "The Boardwalk Lantern catches. Its light runs along the pier toward the Tidevault."},
            {"x": 29, "y": 10, "art": "lantern", "name": "Sea Lantern", "block": True,
             "need_flag": "coast_lantern_walk", "flag": "coast_lantern_sea",
             "lines": ["The glass is etched with a pier. Light the Boardwalk Lantern first."],
             "success": "The Sea Lantern lights. The Tidevault seal opens at the north end of the landing."},
            {"x": 28, "y": 8, "art": "seal", "name": "Tidevault door", "lit_flag": "coast_lantern_sea",
             "lines": ["Three dark sockets mark the seal. Ask Keeper Fen about the Breakwater lanterns after restoring the Spring."],
             "after": ["The Tidevault is open. Step onto the threshold to descend."]},
        ],
        'weather_favorites': {'rain': ('saltoad', 'shoalfin'), 'storm': ('brineback',)},
        "encounters": [("kelpup", 45, 7, 9), ("brineback", 26, 7, 9),
                       ("shoalfin", 15, 7, 8), ("saltoad", 14, 7, 9)],
        "chests": [
            {"x": 24, "y": 16, "item": "trade_satchel", "qty": 1, "flag": "coast_satchel_found"},
            {"x": 4, "y": 18, "item": "sigil_shard", "qty": 1, "flag": "chest_breakwater_sigil"},
        ],
    },
    "tidevault": {
        "name": "Tidevault", "grid": VAULT_GRID, "theme": "vault", "weather": "rain",
        "encounters": [("coilume", 38, 12, 14), ("kelpup", 30, 10, 13),
                       ("brineback", 20, 10, 13), ("palewing", 20, 11, 14)],
        "warps": {(11, 13): {"to": "breakwater", "tx": 28, "ty": 9, "face": "down"}},
        "npcs": [
            {"x": 11, "y": 4, "creature": "bellreign", "face": "down", "name": "Bellreign",
             "boss": True, "stays": True,
             "lines": ["The bell rings without moving. Its note is the same one Nullith was trying to sing.",
                       "Bellreign lowers its head. The vault fills with rain, and the guardian steps forward."],
             "battle": [("bellreign", 26)], "reward": 800, "defeat_flag": "bellreign_calmed",
             "challenge": (18, 3), "training_hint": "Train among the Tidevault crystals. Rest at the shelter to the south.",
             "win_lines": ["The rain eases. Bellreign sounds one clear note, and the lanterns above answer in turn.",
                           "The guardian settles into the quiet. Tell Keeper Fen what you heard."]},
        ],
        "fixtures": [
            {"x": 11, "y": 9, "art": "well", "name": "Rest at the shelter", "heal": True, "block": True,
             "lines": ["Warm air rises from the old shelter. Your Aethers rest and recover their HP and MP."]},
            {"x": 8, "y": 4, "name": "Vault inscription", "art": "tablet", "block": True,
             "lines": ["When the inland Spring sings, let the sea bell answer. Keep the lamps lit for the journey between."]},
        ],
        "chests": [{"x": 4, "y": 4, "item": "prime_crystal", "qty": 2, "flag": "chest_tidevault_cards"}],
    },
}

# Hand-authored patches of tracks and kelp. Clear sand and boardwalks are safe.
for row, cells in {14: (4, 5, 6, 7), 15: (4, 5, 6, 7), 16: (9, 10, 11, 12),
                   17: (14, 15, 16, 17), 5: (22, 23, 24)}.items():
    tile_row = list(BREAKWATER_GRID[row])
    for col in cells:
        tile_row[col] = '"'
    BREAKWATER_GRID[row] = "".join(tile_row)

for row, spans in {2: ((2, 6), (17, 21)), 3: ((2, 6), (17, 21)), 4: ((2, 6), (17, 21)),
                   8: ((2, 6), (17, 21)), 9: ((2, 7), (16, 21))}.items():
    tile_row = list(VAULT_GRID[row])
    for start, stop in spans:
        tile_row[start:stop] = '"' * (stop - start)
    VAULT_GRID[row] = "".join(tile_row)
