"""Frostmere and the Starwell dungeon. Written by LJ "HawaiizFynest" Eblacas."""


from . import fieldwork


def _grid(width, height, wall, floor, patches):
    rows = [[wall if x in (0, width - 1) or y in (0, height - 1) else floor
             for x in range(width)] for y in range(height)]
    for y, start, tiles in patches:
        rows[y][start:start + len(tiles)] = tiles
    return [''.join(row) for row in rows]


FROSTMERE = _grid(26, 18, 'T', '.', [
    (0, 9, '#######'), (1, 9, '#######'), (2, 9, '###d###'), (17, 12, '='),
    (3, 3, 'TTTR'), (4, 17, 'RRRTT'), (5, 3, '"""""'),
    (6, 3, '"""""'), (9, 17, '"""""'), (10, 17, '"""""'),
    (11, 5, 'RRRT'), (13, 3, '"""""'), (14, 3, '"""""'),
    (13, 18, '~~~'), (14, 17, '~~~~'), (15, 17, '~~~~'), (16, 18, '~~~'),
    *((y, 12, '=') for y in range(3, 17)),
])
PASS = _grid(19, 12, 'W', 'F', [(11, 9, 'e'), (0, 9, 'd'), (0, 4, 'w'),
    (0, 14, 'w'), (4, 4, 'KKK'), (3, 3, 'h'), (2, 14, 'm'),
    (6, 8, 'rrr'), (7, 8, 'rrr'), (8, 8, 'rrr'), (8, 4, 'ctc')])
STARWELL = _grid(23, 16, 'O', 'o', [
    (15, 11, 'e'), (10, 1, 'OOOOOOOOOOoOOOOOOOOOO'),
    (5, 1, 'OOOOOOOOOOoOOOOOOOOOO'),
    (12, 3, 'Av'), (13, 18, 'vA'), (8, 2, 'vOv'), (8, 18, 'vOv'),
    (3, 3, 'vOv'), (3, 17, 'vOv'),
])

HIGHLAND_MAPS = {
    'frostmere': {
        'name': 'Frostmere Trail', 'grid': FROSTMERE, 'theme': 'snow', 'double_chance': .22,
        'buildings': [(9, 0, 7, 'snow_lodge', 12)],
        'warps': {(12, 17): {'to': 'grove', 'tx': 4, 'ty': 2, 'face': 'down'},
                  (12, 2): {'to': 'frost_lodge', 'tx': 9, 'ty': 10, 'face': 'up'}},
        'npcs': [
            {'x': 10, 'y': 14, 'sign': True, 'name': 'Snow marker',
             'lines': ['FROSTMERE. North to the pass lodge. South to the Hollow Grove.',
                       'After nightfall, look for blue wings among the snow reeds.']},
            {'x': 15, 'y': 7, 'face': 'left', 'pal': 'ranger', 'name': 'Guide Luma',
             'offers': ['luma_survey', 'luma_night'],
             'lines': ['I used to map the pass by starlight. A cold night turns every track into another trail.',
                       'Find my survey lens near the frozen pond and I can finish the map.']},
        ],
        'fixtures': [
            fieldwork.practice(13, 5, 'Frostmere', [(17, 'rimehare', 'pebblit'), (20, 'noctisk', 'plumage')],
                               'Train here before challenging Warden Isel or the Starwell Sentinel.'),
            fieldwork.device(22, 4, 'Frost brazier', 'brazier', fieldwork.EMBERLIGHT, 'frost_brazier',
                             'A chest emerges from the snow just east of the brazier.'),
            {'x': 17, 'y': 12, 'name': 'Search the pond bank', 'art': 'cache', 'find': 'survey_lens',
             'flag': 'found_survey_lens', 'min_luck': 0, 'success': 'You found Luma’s Survey Lens!'},
            {'x': 5, 'y': 4, 'name': 'Search the drift', 'art': 'cache', 'find': 'insight_tonic',
             'flag': 'found_frost_tonic', 'min_luck': 4, 'success': 'You found an Insight Tonic!'},
        ],
        'chests': [{'x': 23, 'y': 4, 'item': 'max_revive', 'qty': 2, 'flag': 'chest_frost_brazier',
                    'hidden_until': 'frost_brazier'}],
        'encounters': [('rimehare', 49, 17, 20), ('pebblit', 20, 16, 19), ('plumage', 22, 16, 19),
                       ('cindle', 3, 14, 16), ('sprigit', 3, 14, 16), ('driblet', 3, 14, 16)],
        'night_encounters': [('noctisk', 57, 17, 20), ('rimehare', 28, 17, 19), ('glimmer', 15, 16, 18)],
    },
    'frost_lodge': {
        'name': 'Frostmere Lodge', 'grid': PASS, 'theme': 'lodge', 'biome': 'snow',
        'warps': {(9, 11): {'to': 'frostmere', 'tx': 12, 'ty': 3, 'face': 'down'},
                  (9, 0): {'to': 'starwell', 'tx': 11, 'ty': 14, 'face': 'up', 'need_flag': 'frost_badge',
                           'locked': 'Warden Isel keeps the north door locked until you earn the Frost Badge.'}},
        'npcs': [
            {'x': 5, 'y': 3, 'face': 'down', 'pal': 'shop', 'name': 'Host Valea',
             'shop': ['prime_crystal', 'greater_salve', 'full_restore', 'max_revive', 'insight_tonic'],
             'lines': ['The wind drops here. Take whatever you need before you head beyond the pass.']},
            {'x': 9, 'y': 3, 'face': 'down', 'pal': 'ranger', 'name': 'Warden Isel',
             'battle': [('rimehare', 21), ('noctisk', 21), ('boulderon', 23)], 'active': 2,
             'defeat_flag': 'frost_badge', 'badge': 'Frost Badge', 'reward': 580, 'offers': ['starwell_main'],
             'lines': ['Before the trail had lamps, travelers followed the Starwell beam through the snow. The keeper is awake, but the markers are still dark.',
                       'Show me your team can hold the pass together and I’ll open the north door.'],
             'win_lines': ['You earned the Frost Badge. The north door is yours to open.',
                           'Take the Starwell map from its chest. There is a place inside for a stone to hold a switch down.']},
        ],
        'fixtures': [
            {'x': 5, 'y': 4, 'name': 'Lodge counter', 'talk_to': 'Host Valea'},
            {'x': 14, 'y': 6, 'art': 'well', 'name': 'Rest until morning', 'block': True, 'heal': True,
             'rest_at': 'day', 'lines': ['The stove burns through the night. Your party wakes rested.']},
            {'x': 14, 'y': 8, 'art': 'lantern', 'name': 'Rest until nightfall', 'block': True, 'heal': True,
             'rest_at': 'night', 'lines': ['You wake at dusk. Tracks have begun to glow outside.']},
        ],
    },
    'starwell': {
        'name': 'The Starwell', 'grid': STARWELL, 'theme': 'vault', 'weather': 'storm',
        'warps': {(11, 15): {'to': 'frost_lodge', 'tx': 9, 'ty': 1, 'face': 'down'}},
        'block_puzzle': {'start': (9, 12), 'plate': (13, 12), 'gate': (11, 10), 'flag': 'starwell_plate'},
        'npcs': [
            {'x': 11, 'y': 2, 'creature': 'craghorn', 'name': 'Starwell Sentinel', 'stays': True, 'boss': True,
             'battle': [('craghorn', 30), ('noctisk', 28)], 'active': 2, 'challenge': (23, 3),
             'training_hint': 'Train in the snow reeds south of Frostmere Lodge. Rest in the lodge.',
             'defeat_flag': 'starwell_guardian', 'reward': 900,
             'lines': ['The Sentinel turns its horns toward the open roof. Starlight gathers between them.'],
             'win_lines': ['The horns dip. The beam turns out over the pass, where the old trail markers wait for it.']},
        ],
        'fixtures': [
            {'x': 11, 'y': 5, 'name': 'Starwell key door', 'art': 'seal', 'unlock': 'starwell_key',
             'block': True, 'flag': 'starwell_door', 'lines': ['A small star-shaped key fits this lock.'],
             'success': 'The Starwell key turns. The door opens.', 'after': ['The key door stands open.']},
            {'x': 4, 'y': 11, 'name': 'Reset the stone', 'art': 'plate', 'reset_block': True,
             'lines': ['The reset mechanism returns the stone to its starting place until the gate opens.']},
            {'x': 4, 'y': 13, 'name': 'Starwell map stand', 'art': 'tablet', 'block': True,
             'lines': ['The old wardens carved these plans by hand. If you find the Starwell Map, use it from the Bag to see the layout.']},
        ],
        'chests': [
            {'x': 6, 'y': 13, 'item': 'starwell_map', 'qty': 1, 'flag': 'chest_starwell_map'},
            {'x': 17, 'y': 7, 'item': 'starwell_key', 'qty': 1, 'flag': 'chest_starwell_key'},
        ],
    },
}
