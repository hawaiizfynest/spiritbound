"""Echo Cut: Stonebreak, the crystal relay and the old ranger passage.

Written by LJ "HawaiizFynest" Eblacas
"""

from itertools import combinations

from . import quests

# Skills belong to the journey, not to a species or a particular move slot.
STONEBREAK = 'ranger1_beaten'
ENTRY = 'echo_entry'
LINK = 'echo_link'
CACHE = 'echo_cache'
LIGHTS = ('echo_west', 'echo_heart', 'echo_east')
NAMES = ('West', 'Heart', 'East')


def cracked(x, y, flag):
    return {'x': x, 'y': y, 'name': 'Cracked rock', 'art': 'cracked', 'barrier': flag,
            'flag': flag, 'stonebreak': True}


def arch(x, y, destination):
    hint = ('Look for a split rock west of the south pond on Whisper Route.' if destination == 'Echo Cut'
            else 'Light all three crystals together. The ranger tablet explains how.')
    return {'x': x, 'y': y, 'name': destination, 'art': 'arch', 'barrier': LINK, 'lit_flag': LINK,
            'lines': ['Three crystals are carved into the seal. ' + hint]}


def passage(area, x, y, face, flag=LINK):
    return {'to': area, 'tx': x, 'ty': y, 'face': face, 'need_flag': flag,
            'locked': 'The old passage is sealed.'}


def sealed(save, fixture):
    return 'barrier' in fixture and not save.has_flag(fixture['barrier'])


def stonebreak(save, rock):
    if not sealed(save, rock):
        return []
    if not save.has_flag(STONEBREAK):
        return ['A gold seam runs through the rock. Defeat Ranger Sela in Hollow Grove to learn Stonebreak.']
    lead = save.party.lead
    if not lead:
        return ['Bring a rested partner to use Stonebreak. Any Aether can help.']
    flag = rock['flag']
    save.set_flag(flag)
    lines = [f'{lead.name} used Stonebreak!']
    if flag == ENTRY:
        save.set_flag(LIGHTS[1])
        lines.append('Steps wind down into Echo Cut. A single crystal shines in the dark. Read the tablet inside.')
        # Returning players may have already won the ranger battle in an older build.
        lines += quests.start(save, 'echo_trail') or []
    else:
        lines.append('Behind the rubble is a little storeroom!')
    return lines + quests.notify(save, 'flag', flag=flag)


def lights(save):
    return tuple(save.has_flag(flag) for flag in LIGHTS)


def _affected(index):
    return LIGHTS[max(0, index-1):index+2]


def next_move(save):
    """Find one move on a shortest solution. Strikes commute and undo themselves."""
    for length in range(1, len(LIGHTS)+1):
        for moves in combinations(range(len(LIGHTS)), length):
            lit = save.flags.intersection(LIGHTS)
            for index in moves:
                lit.symmetric_difference_update(_affected(index))
            if len(lit) == len(LIGHTS):
                return moves[0]
    return None


def hint(save):
    index = next_move(save)
    if index is None:
        return 'The west arch leads to Hollow Grove. The east arch leads to the Breakwater.'
    save.set_flag('echo_hint')
    return f'Try the {NAMES[index]} crystal next. Watch which other lights change.'


def strike(save, index):
    """A crystal toggles itself and its immediate neighbors. Solved gates never close."""
    if save.has_flag(LINK):
        return ['The crystals sing in unison. Both arches and the treasury are open.']
    save.flags.discard('echo_hint')
    save.flags.symmetric_difference_update(_affected(index))
    if not all(lights(save)):
        return []
    save.set_flag(LINK)
    return ['The three notes ring as one. The treasury opens to the north!',
            'The west arch leads to Hollow Grove. The east arch leads to the Breakwater. Both work in either direction.',
            *quests.notify(save, 'flag', flag=LINK)]


ECHO_CUT = {
    'name': 'Echo Cut', 'theme': 'vault', 'biome': 'echo',
    'grid': [
        'OOOOOOOOOOOOOOOOO',
        'OvvOOOvooovOOOvvO',
        'Ooo=ooOoooOoo=ooO',
        'Ooo=ooOO=OOoo=ooO',
        'Ov===ooooooo===vO',
        'Oo~ooooo=ooooo~oO',
        'O~~o=ooo=ooo=o~~O',
        'O~~ooooooooooo~~O',
        'Oovoo===o===oovoO',
        'OOOOoooo=o==ooooO',
        'Ooo=oooo=oooovooO',
        'OOOOooov=voooAAoO',
        'OOOOOOOOeOOOOOOOO',
    ],
    'warps': {
        # A return to the route is always possible, even with no healthy lead.
        (8, 12): {'to': 'whisper', 'tx': 18, 'ty': 17, 'face': 'up'},
        (3, 2): passage('grove', 23, 10, 'down'),
        (13, 2): passage('breakwater', 8, 10, 'down'),
    },
    'npcs': [],
    'fixtures': [
        arch(3, 2, 'Hollow Grove'), arch(13, 2, 'Saltwind Breakwater'),
        {'x': 8, 'y': 3, 'name': 'Relay seal', 'art': 'seal', 'lit_flag': LINK, 'barrier': LINK,
         'lines': ['Light all three crystals at once to open the treasury.']},
        {'x': 6, 'y': 9, 'name': 'Ranger tablet', 'art': 'tablet', 'block': True, 'relay_hint': True,
         'lines': ['Strike a crystal to flip its light and the light of each neighbor.',
                   'The middle crystal reaches both others. A side crystal reaches only the middle.',
                   'Light all three together. The west arch leads to Hollow Grove, the east to Saltwind Breakwater.']},
        *({'x': x, 'y': 6, 'name': name + ' crystal', 'art': 'relay', 'block': True,
           'crystal': i, 'lit_flag': LIGHTS[i]}
          for i, (x, name) in enumerate(zip((4, 8, 12), NAMES))),
        cracked(3, 10, CACHE),
    ],
    'chests': [
        {'x': 8, 'y': 1, 'item': 'prime_crystal', 'qty': 2, 'flag': 'chest_echo_relay'},
        {'x': 1, 'y': 10, 'item': 'sigil_shard', 'qty': 2, 'flag': 'chest_echo_cache', 'hidden_until': CACHE},
    ],
}
