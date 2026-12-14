"""The Lantern Run: companion tools, field lessons and the two old pump houses."""
from . import adventure, quests

VINECALL = 'vinecall'
EMBERLIGHT = 'emberlight'
VOLT_CHARGE = 'volt_charge'
CELLAR = 'wickroot_open'
WEST = 'wickroot_west'
EAST = 'wickroot_east'
LIFT = 'coilworks_open'
PLATE = 'coilworks_plate'
PUMP = 'hollow_pump'

# Flag -> name, illustrated example, source, use. Also drives interaction prompts.
ABILITIES = {
    adventure.STONEBREAK: ('Stonebreak', 'cracked', 'Defeat Ranger Sela in Hollow Grove.',
                           'Split gold-veined rubble. Look near the south pond on Whisper Route.'),
    adventure.BOND_THREAD: ('Bond Thread', 'ring', 'Read the shrine in the lower yard of Hushwater Mill.',
                            'Anchor at a ring. Walk past a bell so the thread crosses it, then face the bell and confirm.'),
    adventure.TIDEWALK: ('Tidewalk', 'well', 'Raise the root bridge and visit the spring in Rootsong Sanctuary.',
                        'Walk onto water in Verdant Hollow or Rootsong Sanctuary. This is automatic, not a way across the open sea.'),
    VINECALL: ('Vinecall', 'vines', 'After the Rootsong Guardian, meet Herbalist Fen beside the pond in Verdant Hollow.',
               'Part vines with pink blossoms. Look in the upper mill yard and among the trees on Whisper Route.'),
    EMBERLIGHT: ('Emberlight', 'brazier', 'Read the flame shrine just inside the vine-covered cellar at the mill.',
                 'Carry a circle of light in dark rooms. Kindle copper torches and braziers, even in the snow.'),
    VOLT_CHARGE: ('Volt Charge', 'coil', 'Light both cellar torches and kindle the north brazier.',
                  'Power copper coils. Look for a lift in the north wall of Hollow Grove, west of the Spring gate.'),
}

# One-time puzzle milestones, paid only when an interaction actually sets the flag.
PUZZLE_XP = {'echo_link': 90, 'coast_lantern_sea': 100, adventure.MILL_BRIDGE: 80, adventure.MILL_RESTORED: 100,
             adventure.ROOT_BRIDGE: 120, 'starwell_plate': 180, CELLAR: 90,
             WEST: 90, EAST: 90, VOLT_CHARGE: 150, LIFT: 120, PLATE: 180, PUMP: 200,
             'whisper_bloom': 90, 'frost_brazier': 120}


def device(x, y, name, art, tool, flag, success, *, need=None, hint=None, passage=False):
    fixture = {'x': x, 'y': y, 'name': name, 'art': art, 'field_tool': tool, 'flag': flag,
               'success': success, 'need_flag': need, 'hint': hint}
    if passage:
        fixture.update(barrier=flag, secret=True)
    else:
        fixture['block'] = True
    return fixture


def activate(save, fixture):
    """Return a new milestone and dialogue, or just a hint. Never spend a move or MP."""
    flag, tool = fixture['flag'], fixture['field_tool']
    name, _, source, _ = ABILITIES[tool]
    if save.has_flag(flag):
        return None, [f"The {fixture['name'].lower()} is already active."]
    if not save.has_flag(tool):
        return None, [f'This needs {name}. {source}']
    if fixture['need_flag'] and not save.has_flag(fixture['need_flag']):
        return None, [fixture['hint']]
    if not save.party.lead:
        return None, [f'Bring a rested Aether to use {name}. Any partner can help.']
    lines = [f'{save.party.lead.name} used {name}! {fixture["success"]}']
    if flag in ABILITIES:
        lines += adventure.learn_tool(save, flag, ABILITIES[flag][0])
    else:
        save.set_flag(flag)
        lines += quests.notify(save, 'flag', flag=flag)
    return flag, lines


def within_track(puzzle, tile):
    if 'bounds' not in puzzle:
        return True
    left, top, right, bottom = puzzle['bounds']
    return left <= tile[0] <= right and top <= tile[1] <= bottom


def stone_position(save, area):
    puzzle = area.block_puzzle
    if save.has_flag(puzzle['flag']):
        return puzzle['plate']
    tile = save.blocks.get(area.id, puzzle['start'])
    if (not within_track(puzzle, tile) or not area.tile_walkable(*tile)
            or tile in area.warps or tile in area.fixtures or tile in (puzzle['gate'], puzzle['plate'])):
        return puzzle['start']
    return tile


def practice(x, y, region, pairs, tip):
    from .data import SPECIES
    return {'x': x, 'y': y, 'name': 'Practice doubles / Rest', 'art': 'sign', 'block': True,
            'region': region,
            'practice': [(SPECIES[a]['name'] + ' & ' + SPECIES[b]['name'], [(a, lv), (b, lv)])
                         for lv, a, b in pairs],
            'tips': ['Your first two healthy Aethers fight. Only participants still standing when a foe falls earn EXP.',
                     tip, 'Rest for free. Losing practice heals your team here. No coin or bonding.']}


PUMP_HOUSES = {
    'wickroot': {
        'name': 'Wickroot Cellar', 'theme': 'vault', 'dark_until': VOLT_CHARGE, 'secret': CELLAR,
        'grid': [
            'OOOOOOOOOOOOOOOOO',
            'OOvOOoooooooOOvOO',
            'OOOoooovovooooOOO',
            'OOoo=========ooOO',
            'OOvooooo=ooooovOO',
            'OOOOOOoo=ooOOOOOO',
            'OOOOOOOO=OOOOOOOO',
            'OvoooAoo=ooAooovO',
            'Ooo===========ooO',
            'Oo~~~oOo=oOo~~~oO',
            'Oo~~~ooo=ooo~~~oO',
            'Oooooo=====oooooO',
            'OvvOOooo=oooOOvvO',
            'OOOOOOOOeOOOOOOOO',
        ],
        'warps': {(8, 13): adventure.passage('hushwater', 2, 5, 'down')},
        'npcs': [],
        'fixtures': [
            {'x': 6, 'y': 11, 'name': 'Flame shrine', 'art': 'flame_shrine', 'block': True,
             'learn': EMBERLIGHT, 'learn_name': 'Emberlight', 'lit_flag': EMBERLIGHT,
             'after': ['Follow the copper path. West torch first, then east. The north brazier holds a spark.']},
            device(3, 8, 'West torch', 'torch', EMBERLIGHT, WEST,
                   'A copper wick runs under the floor to the east torch.'),
            device(13, 8, 'East torch', 'torch', EMBERLIGHT, EAST,
                   'The north seal sinks into the floor. Light the great brazier beyond it.',
                   need=WEST, hint='The wick is cold. Light the west torch first.'),
            {'x': 8, 'y': 6, 'name': 'Soot seal', 'art': 'seal', 'barrier': EAST,
             'lines': ['Two torches flank this hall. Carry the flame from west to east.']},
            device(8, 3, 'Great brazier', 'brazier', EMBERLIGHT, VOLT_CHARGE,
                   'Sparks leap between the coals. A carving shows a lift west of the Spring gate in Hollow Grove.',
                   need=EAST, hint='Both torches must burn first.'),
        ],
        'chests': [{'x': 4, 'y': 3, 'item': 'moss_charm', 'qty': 1, 'flag': 'wickroot_charm'},
                   {'x': 12, 'y': 3, 'item': 'prime_crystal', 'qty': 3, 'flag': 'wickroot_cards'}],
    },
    'coilworks': {
        'name': 'Grove Coilworks', 'theme': 'vault', 'dark_until': PUMP, 'secret': LIFT,
        'grid': [
            'OOOOOOOOOOOOOOOOOOO',
            'OOvOOOoooooooOOOvOO',
            'Ooo~~ooAoooAoo~~ooO',
            'Ooo~~oo==o==oo~~ooO',
            'Ooo=============ooO',
            'Ovv~~oooo=oooo~~vvO',
            'OOOOOOOOO=OOOOOOOOO',
            'Ovooooooo=ooooooovO',
            'OoooooooOo==ooooooO',
            'OoAoooooOoo=ooooAoO',
            'Oooooo======ooooooO',
            'Ooooooooo=ooooooooO',
            'OvvOOo=======oOOvvO',
            'OOOOOoooo=ooooOOOOO',
            'OOOOOOOOOeOOOOOOOOO',
        ],
        'warps': {(9, 14): adventure.passage('grove', 8, 2, 'down')},
        'npcs': [],
        'block_puzzle': {'start': (6, 10), 'plate': (11, 8), 'gate': (9, 6), 'flag': PLATE,
                         'bounds': (5, 8, 13, 11)},
        'fixtures': [
            {'x': 6, 'y': 12, 'name': 'Reset the stone', 'art': 'reset', 'block': True,
             'reset_block': True, 'lines': ['The stone returns to its starting point. Push along the copper strip, then turn north.']},
            {'x': 12, 'y': 12, 'name': 'Pump plans', 'art': 'tablet', 'block': True,
             'lines': ['Face the carved stone and confirm to push it a tile. Walk up to it again for the next push.',
                       'Follow the copper strip to the diamond plate. The round arrow by the entrance resets a misplaced stone.',
                       'The plate opens the pump hall. Charge the great coil there to send water to the hollow.']},
            device(9, 3, 'Hollow pump', 'pump', VOLT_CHARGE, PUMP,
                   'The pump turns! Water rushes toward Verdant Hollow. Tell Herbalist Fen beside the pond.',
                   need=PLATE, hint='The pressure plate needs a weight.'),
        ],
        'chests': [{'x': 2, 'y': 3, 'item': 'keen_charm', 'qty': 1, 'flag': 'coilworks_charm'},
                   {'x': 16, 'y': 3, 'item': 'aether_crystal', 'qty': 2, 'flag': 'coilworks_cards'}],
    },
}
