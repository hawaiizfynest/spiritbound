"""Authored v2.0 adventure maps: Hushwater Mill and Verdant Hollow.

Written by LJ "HawaiizFynest" Eblacas
"""

from . import adventure, fieldwork


def _grid(width, height, water=(), paths=()):
    rows = [['O' if x in (0, width - 1) or y in (0, height - 1) else 'f'
             for x in range(width)] for y in range(height)]
    for x, y, w, h in water:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 < xx < width - 1 and 0 < yy < height - 1:
                    rows[yy][xx] = '~'
    for x, y, w, h in paths:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 < xx < width - 1 and 0 < yy < height - 1:
                    rows[yy][xx] = '='
    return [''.join(row) for row in rows]


HUSHWATER = _grid(
    21, 15,
    water=((7, 3, 7, 3), (8, 8, 5, 4)),
    paths=((2, 11, 17, 1), (10, 2, 1, 10), (2, 5, 5, 1), (14, 5, 6, 1),
           (10, 6, 5, 1), (19, 1, 1, 5), (9, 12, 1, 2), (10, 13, 1, 1)),
)
HUSHWATER[1] = 'O' + 'f' * 9 + 'OOO' + 'f' * 6 + '=O'
# The upper mill is divided from the yard by a full millrace.
HUSHWATER[7] = 'O' + '~' * 9 + '=' + '~' * 9 + 'O'
HUSHWATER[3] = HUSHWATER[3][:9] + '=' + HUSHWATER[3][10:]
HUSHWATER[4] = 'O*f*' + HUSHWATER[4][4:]
HUSHWATER[6] = HUSHWATER[6][:3] + '"' * 5 + HUSHWATER[6][8:]
HUSHWATER[10] = HUSHWATER[10][:14] + '"' * 4 + HUSHWATER[10][18:]

VERDANT_VILLAGE = _grid(
    27, 17,
    water=((18, 5, 5, 4),),
    paths=((1, 8, 24, 1), (13, 2, 1, 13), (12, 14, 1, 2), (4, 4, 8, 1), (15, 12, 8, 1)),
)
# A gate-house and a small grove make the settlement read as a place, not a
# generic grass field. All obstacles retain a walkable route around them.
for y in range(2, 6):
    VERDANT_VILLAGE[y] = VERDANT_VILLAGE[y][:2] + 'T' * 4 + VERDANT_VILLAGE[y][6:]
VERDANT_VILLAGE[1] = 'O' + 'f' * 11 + 'OOO' + 'f' * 11 + 'O'
for y, start, chars in ((3, 18, '""""'), (11, 16, '"""""'), (12, 5, 'f"""'), (13, 5, '""""')):
    VERDANT_VILLAGE[y] = VERDANT_VILLAGE[y][:start] + chars + VERDANT_VILLAGE[y][start+len(chars):]

SANCTUARY = _grid(
    25, 17,
    water=((3, 10, 5, 3), (17, 3, 5, 4)),
    paths=((2, 8, 21, 1), (12, 2, 1, 13), (4, 4, 7, 1), (14, 12, 7, 1)),
)
for x in range(7, 18):
    SANCTUARY[2] = SANCTUARY[2][:x] + ('O' if x not in (12,) else '=') + SANCTUARY[2][x+1:]
SANCTUARY[15] = 'O' + 'f' * 11 + '=' + 'f' * 11 + 'O'
# A rock spine divides the bell hall from the spring wing. A bridge opens at
# (16, 8); the guardian's northern chamber is across a separate flooded sill.
for y in range(3, 16):
    SANCTUARY[y] = SANCTUARY[y][:16] + ('=' if y == 8 else 'O') + SANCTUARY[y][17:]
SANCTUARY[3] = 'O' * 11 + '~=~' + 'O' * 11
for y in range(10, 14):
    SANCTUARY[y] = SANCTUARY[y][:8] + '"' * 4 + SANCTUARY[y][12:]


ADVENTURE_MAPS = {
    **fieldwork.PUMP_HOUSES,
    'hushwater': {
        'name': 'Hushwater Mill', 'grid': HUSHWATER, 'theme': 'mill', 'biome': 'route',
        'bridges': {(10, 7): adventure.MILL_BRIDGE},
        'warps': {
            (2, 4): adventure.passage('wickroot', 8, 12, 'up', fieldwork.CELLAR),
            (10, 13): {'to': 'whisper', 'tx': 22, 'ty': 17, 'face': 'up'},
            (19, 1): {'to': 'verdant_village', 'tx': 3, 'ty': 8, 'face': 'right',
                      'need_flag': adventure.MILL_RESTORED,
                      'locked': 'The gate is overgrown. Ring the mill heart bell to restore the wheel.'},
        },
        'npcs': [
            {'x': 4, 'y': 11, 'face': 'right', 'pal': 'villager', 'name': 'Miller Toma',
             'offers': ['hollow_beyond'],
             'lines': ['The wheel stopped years ago, but the bell under the mill still answers footsteps.',
                       'If you restore the flow, the old trail to the green hollow may open again.'],
             'win_lines': ['The wheel is turning! The fields can drink again.',
                           'Follow the path to the gate in the upper-right corner for Verdant Hollow.']},
            {'x': 17, 'y': 8, 'face': 'left', 'pal': 'villager', 'name': 'Miller Apprentice',
             'offers': ['mill_reedpip'], 'lines': ['One ring holds a partner. The thread between you is the key - not a weapon.'],
             'bridge_lines': ['The first bell drained the millrace. The east bond ring is in the upper-right yard, above the water.']},
            {'x': 9, 'y': 6, 'face': 'right', 'creature': 'reedpip', 'wild': True,
             'id': 'mill_reedpip', 'need_flag': adventure.MILL_BRIDGE, 'name': 'Reedpip', 'levels': (10, 12),
             'lines': ['The Reedpip chirps from the drained reeds. It may join you if you can bond it.']},
            {'x': 10, 'y': 12, 'sign': True, 'name': 'Mill trail marker',
             'lines': ['South: Whisper Route. Northeast: Verdant Hollow. The gate opens when the wheel turns.']},
        ],
        'fixtures': [
            fieldwork.device(2, 4, 'Flowering vines', 'vines', fieldwork.VINECALL, fieldwork.CELLAR,
                             'Stairs lead down to Wickroot Cellar. Read the flame shrine just left of the entrance.', passage=True),
            {'x': 5, 'y': 9, 'name': 'Thread shrine', 'art': 'tablet', 'learn': adventure.BOND_THREAD,
             'learn_name': 'Bond Thread', 'block': True,
             'lines': ['A ring carved into the millstone glows when your companion steps near.']},
            adventure.thread_anchor(3, 11, 'West bond ring'),
            adventure.thread_target(10, 11, adventure.MILL_BRIDGE, 'First resonance bell',
                                    need_flag=adventure.BOND_THREAD),
            adventure.thread_anchor(17, 3, 'East bond ring', need_flag=adventure.MILL_BRIDGE),
            adventure.thread_target(10, 3, adventure.MILL_RESTORED, 'Mill heart bell',
                                    need_flag=adventure.MILL_BRIDGE),
            {'x': 6, 'y': 9, 'name': 'Mill tablet', 'art': 'tablet', 'block': True,
             'lines': ['The west ring raises the bridge when the thread passes through the low bell.',
                       'The east ring reaches the mill heart. When both bells answer, the water will flow again.']},
            adventure.cracked(18, 12, 'mill_cache', 'the miller\'s cache'),
            {'x': 12, 'y': 2, 'name': 'Mill wheel', 'art': 'mill_wheel',
             'lit_flag': adventure.MILL_RESTORED, 'lines': ['The wheel is still.'],
             'after': ['Water turns the wheel again.']},
        ],
        'chests': [
            {'x': 18, 'y': 12, 'item': 'trail_treat', 'qty': 2, 'flag': 'chest_mill_cache',
             'hidden_until': 'mill_cache'},
            {'x': 2, 'y': 2, 'item': 'bond_crystal', 'qty': 2, 'flag': 'chest_mill_cards'},
        ],
        'encounters': [('reedpip', 18, 10, 12), ('wicklet', 12, 10, 12),
                       ('knothush', 10, 10, 12), ('flintkid', 12, 9, 11),
                       ('foamcalf', 12, 9, 11), ('pinray', 10, 10, 12),
                       ('clodlet', 10, 9, 11)],
        'night_encounters': [('sootsnout', 18, 10, 12), ('ashdrift', 12, 10, 12),
                             ('dewcoil', 10, 10, 12), ('crickit', 10, 10, 12)],
    },
    'verdant_village': {
        'name': 'Verdant Hollow', 'grid': VERDANT_VILLAGE, 'theme': 'verdant', 'biome': 'grove',
        'tidewalk': True,
        'warps': {
            (1, 8): {'to': 'hushwater', 'tx': 18, 'ty': 2, 'face': 'left'},
            (12, 15): {'to': 'verdant_sanctuary', 'tx': 12, 'ty': 14, 'face': 'up',
                       'need_flag': adventure.VERDANT_ENTRY,
                       'locked': 'The root gate is sealed. Speak with Keeper Aria.'},
        },
        'npcs': [
            {'x': 8, 'y': 8, 'face': 'down', 'pal': 'ranger', 'name': 'Keeper Aria',
             'offers': ['root_song'],
             'lines': ['The hollow used to sing through every root and stone.',
                       'Follow the main path south. The arch at the bottom leads to Rootsong Sanctuary.',
                       'Inside, the sign beside the grass lets you practice double battles or rest.'],
             'report': ['You returned the song to the roots. Verdant Hollow remembers your footsteps.',
                        'Herbalist Fen is by the east pond. Ask about the old water line.']},
            {'x': 21, 'y': 10, 'face': 'left', 'pal': 'villager', 'name': 'Herbalist Fen',
             'offers': ['lantern_run'], 'teaches': fieldwork.VINECALL,
             'lesson': ['The roots sing, but my water lilies still sleep. The old pump in Hollow Grove once fed this pond.',
                        'Listen to the flowering vines, and they will part. Try it in the upper-left mill yard, just south of the chest.'],
             'report': ['The lilies are open! Their roots carry cool water all the way to the village gardens.'],
             'lines': ['The pond is shallow, but the far bank is safer after the sanctuary teaches you Tidewalk.',
                       'A Reedpip call is supposed to bring the dusk flock home.']},
            {'x': 5, 'y': 12, 'face': 'down', 'pal': 'villager', 'name': 'Canopy Child',
             'lines': ['Some paths are hidden by leaves. Look for flowers growing in a straight line.']},
        ],
        'fixtures': [
            {'x': 12, 'y': 15, 'name': 'Root gate', 'art': 'arch',
             'lit_flag': adventure.VERDANT_ENTRY,
             'need_flag': 'root_song_started', 'barrier': adventure.VERDANT_ENTRY,
             'lines': ['Keeper Aria must open the first root gate.']},
            {'x': 20, 'y': 7, 'name': 'Hushwater pond', 'art': 'well', 'block': True,
             'lit_flag': fieldwork.PUMP, 'after': ['The old pump runs again. Pink lilies drift on the current.'],
             'lines': ['The far bank is just out of reach. A current runs beneath the reeds.']},
        ],
        'chests': [
            {'x': 23, 'y': 3, 'item': 'sigil_shard', 'qty': 2, 'flag': 'chest_verdant_pond'},
        ],
        'encounters': [('pipvine', 18, 13, 16), ('budillo', 16, 13, 16),
                       ('loamlet', 14, 13, 16), ('nimblit', 12, 13, 16),
                       ('mosaikoi', 8, 14, 16), ('calderruk', 8, 15, 18),
                       ('spoutusk', 10, 14, 17), ('skimlet', 10, 14, 17),
                       ('tapspin', 8, 14, 17), ('terracub', 8, 14, 17)],
        'night_encounters': [('reedpip', 22, 14, 17), ('dandeluft', 14, 14, 17),
                             ('rootsnuffle', 10, 14, 17), ('candelume', 10, 15, 17),
                             ('flarefowl', 8, 15, 17), ('magnetail', 8, 15, 17),
                             ('tuftlet', 8, 15, 17), ('cloudram', 6, 16, 18),
                             ('pepperchick', 8, 15, 17)],
    },
    'verdant_sanctuary': {
        'name': 'Rootsong Sanctuary', 'grid': SANCTUARY, 'theme': 'sanctuary', 'biome': 'sanctuary',
        'tidewalk': True, 'bridges': {(16, 8): adventure.ROOT_BRIDGE},
        'warps': {
            (12, 15): {'to': 'verdant_village', 'tx': 13, 'ty': 14, 'face': 'up'},
        },
        'npcs': [
            {'x': 12, 'y': 2, 'face': 'down', 'creature': 'briarhart', 'name': 'Rootsong Guardian',
             'battle': [('briarhart', 23), ('arborang', 21)], 'active': 2,
             'challenge': (17, 3), 'guardian_moves': ('vinewhip', 'strike'),
             'training_hint': 'Both guardians are Verdant. Train an Ember partner at the sign by the south entrance.',
             'boss': True, 'defeat_flag': adventure.ROOT_GUARDIAN, 'reward': 1500,
             'lines': ['The guardian lowers its flowering antlers. The roots tighten around the chamber.'],
             'win_lines': ['The roots loosen. A deep chord travels through the sanctuary and into the village.',
                           'Stronger Aethers have returned to the grass (Lv 20-28). The practice sign still works.',
                           'Report to Keeper Aria, then visit Herbalist Fen by the east pond in Verdant Hollow.']},
        ],
        'fixtures': [
            {'x': 13, 'y': 12, 'name': 'Practice doubles / Rest', 'art': 'sign', 'block': True,
             'tips': ['Your first two healthy Aethers fight. Only participants still standing when a foe falls earn EXP.',
                      'Choose Party to swap an Ember Aether into the front pair. Ember is strong against both guardians.',
                      'Rest here for free. Losing practice brings you back to this sign. The guardians stay at their current levels.'],
             'practice': [('Budillo & Reedpip', [('budillo', 13), ('reedpip', 13)]),
                          ('Whorlusk & Cairnox', [('whorlusk', 16), ('cairnox', 16)])]},
            {'x': 4, 'y': 5, 'name': 'Rootsong tablet', 'art': 'tablet', 'block': True,
             'lines': ['The sanctuary has three voices: companion, current, and stone.',
                       'Restore the root bridge. Then the water will teach you how to walk with it.']},
            adventure.thread_anchor(4, 4, 'West root ring'),
            adventure.thread_target(12, 4, adventure.ROOT_BRIDGE, 'Root resonance bell',
                                    need_flag=adventure.BOND_THREAD),
            {'x': 18, 'y': 8, 'name': 'Tidewalk spring', 'art': 'well', 'block': True,
             'learn': adventure.TIDEWALK, 'learn_name': 'Tidewalk', 'need_flag': adventure.ROOT_BRIDGE,
             'lines': ['The water remembers every shore.']},
            {'x': 12, 'y': 3, 'name': 'Guardian seal', 'art': 'seal',
             'barrier': adventure.TIDEWALK, 'lines': ['The guardian waits beyond the water.']},
            {'x': 19, 'y': 10, 'name': 'Rootsong rest stone', 'art': 'well', 'block': True,
             'heal': True, 'lines': ['Your Aethers rest beneath the roots.']},
        ],
        'chests': [
            {'x': 20, 'y': 13, 'item': 'prime_crystal', 'qty': 2, 'flag': 'chest_rootsong_prime',
             'hidden_until': adventure.TIDEWALK},
            {'x': 3, 'y': 13, 'item': 'aether_crystal', 'qty': 1, 'flag': 'chest_rootsong_aether'},
        ],
        'approach_flag': adventure.ROOT_GUARDIAN,
        'approach_encounters': [('fossilk', 20, 15, 17), ('whorlusk', 16, 15, 18),
                                ('cairnox', 12, 16, 18), ('budillo', 14, 15, 17),
                                ('reedpip', 12, 15, 17), ('wicklet', 10, 15, 17)],
        'encounters': [('fossilk', 18, 20, 24), ('whorlusk', 14, 20, 24),
                       ('thistleback', 12, 20, 24), ('cairnox', 8, 21, 25),
                       ('strikram', 8, 21, 25), ('drizznail', 10, 20, 24),
                       ('keelcrest', 10, 20, 24), ('chirrvolt', 8, 21, 25),
                       ('jettyclaw', 8, 21, 25), ('triloshield', 8, 22, 25),
                       ('arborang', 5, 24, 27), ('briarhart', 5, 24, 27),
                       ('cloudram', 5, 24, 27), ('cragolith', 5, 24, 27),
                       ('kitefin', 7, 23, 26), ('maeloryn', 4, 25, 28),
                       ('scaldron', 7, 23, 26), ('solmane', 4, 25, 28),
                       ('stratosail', 6, 23, 26)],
    },
}
