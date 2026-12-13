"""Player color ramps and per-slot appearance IDs, independent of pygame.

Written by LJ "HawaiizFynest" Eblacas
"""

# First entry in each row is the color key in the original player PNGs.
PALETTES = {
    'Coat': {
        'Lagoon': '85f3d4 27a9a0 255076 407283 649795',
        'Berry': 'ffb6ad cd436d 643052 873857 bc7181',
        'Moss': 'd9ef91 62a74b 295948 45794c 8cbb67',
        'Twilight': 'd9ccff 8963cd 433770 664b93 a795d8',
        'Sand': 'fff1b4 e5964f 844453 994f45 bf8556',
        'Rainbell': 'cbfff3 4393ed 233271 2e5baf 8fe3f5',
    },
    'Scarf': {
        'Tangerine': 'ff8b45 dc5446 a74046 ffdf86',
        'Mint': '63f4d7 20a9ac 285580 c8fff4',
        'Rose': 'fa6389 c93965 852953 ffd1ca',
        'Ivory': 'fff6de c9c6cd 8480a0 ffffff',
        'Lemon': 'ffd850 d99833 994539 fff5ac',
    },
    'Hair': {
        'Midnight': '34304c 715d61 2e2940',
        'Chestnut': '79402e b3714b 482937',
        'Silver': 'c3c9dc f9edd5 707393',
        'Honey': 'cf8938 ffe694 854333',
        'Ocean': '285573 5dacae 213650',
    },
    'Skin': {
        'Amber': 'e19868 efbd8a c27965',
        'Peach': 'f5c19e ffdfbb c5897b',
        'Bronze': 'b86e4d db9760 894b48',
        'Umber': '814936 aa6a4a 593043',
        'Espresso': '5f3540 925444 41243b',
    },
    'Headwear': {
        'None': '262133', 'Trail cap': '27a9a0', 'Bandana': 'ff8b45', 'Lodge knit': 'fff1bc',
    },
}
DEFAULT = tuple(next(iter(options)) for options in PALETTES.values())


def read_style(raw, derby_won):
    if not isinstance(raw, dict):
        return DEFAULT
    result = []
    for key, options in PALETTES.items():
        value = raw.get(key)
        if not isinstance(value, str) or value not in options or (value == 'Rainbell' and not derby_won):
            value = next(iter(options))
        result.append(value)
    return tuple(result)
