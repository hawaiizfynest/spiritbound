"""Authored trails and one-time discoveries on the four-minute field clock.

Travelers share map data, never positions or progress. All conditions concern
this save, not the PC clock. Written by LJ "HawaiizFynest" Eblacas.
"""
from . import adventure, quests
from .data import SPECIES


def _roamer(sid, low, high, behavior, path, *, sky=None, night=None, need=None, quest=None, rare=False):
    name = SPECIES[sid]['name']
    return {'x': path[0][0], 'y': path[0][1], 'face': 'down', 'name': name,
            'id': 'trail_' + sid, 'wild': True, 'creature': sid, 'levels': (low, high),
            'trail': path, 'behavior': behavior, 'sky': sky, 'night': night,
            'need_flag': need, 'after_quest': quest, 'rare': rare, 'lines': [f'A wild {name} answers your call!']}


def _trader(name, path, night, stock, lines):
    return {'x': path[0][0], 'y': path[0][1], 'face': 'down', 'pal': 'shop', 'name': name,
            'trail': path, 'night': night, 'shop': stock, 'lines': lines}


# Short trails off the main roads. There is always a free side to approach on foot.
VISITORS = {
    'vale': [
        _trader('Trader Moss', ((6,10),(7,10),(8,10)), True, ['trail_treat','ether','moss_charm','bond_crystal'],
                ['I bring the grove to Vale each night. By daylight I am back south of Ranger Sela.']),
    ],
    'whisper': [
        _roamer('breezel', 4, 6, 'curious', ((3,7),(4,7),(5,7),(6,7),(7,7))),
        _roamer('voltkit', 5, 6, 'shy', ((16,15),(15,15),(14,15),(13,15)), sky='rain', rare=True),
    ],
    'grove': [
        _roamer('puffcap', 9, 12, 'shy', ((6,13),(6,14),(6,15),(7,15))),
        _roamer('glimmer', 12, 14, 'curious', ((18,5),(19,5),(20,5),(21,5)),
                night=True, quest='chasing_skies', rare=True),
        _trader('Trader Moss', ((21,15),(22,15),(23,15),(24,15)), False,
                ['greater_salve','revive','trail_treat','moss_charm','prime_crystal'],
                ['I pack the grove stall at dusk. Look for my green hat south of Vale Clinic tonight.']),
    ],
    'saltwind': [
        _trader('Trader Suri', ((13,7),(14,7),(15,7),(16,7)), False,
                ['bond_crystal','prime_crystal','bond_charm','ether','trail_treat'],
                ['The sea supplies the best charms. At night I trade west of the lily pond in Verdant Hollow.']),
        _roamer('brineback', 5, 8, 'shy', ((21,14),(22,14),(23,14),(24,14))),
        _roamer('kelpup', 6, 8, 'curious', ((21,6),(22,6),(23,6),(24,6)), sky='rain', rare=True),
    ],
    'breakwater': [
        _roamer('saltoad', 7, 9, 'curious', ((9,6),(9,7),(10,7),(11,7))),
        _roamer('coilume', 10, 12, 'shy', ((19,4),(20,4),(21,4),(22,4)), sky='storm', rare=True),
    ],
    'verdant_village': [
        _trader('Trader Suri', ((10,6),(11,6),(12,6)), True,
                ['greater_salve','prime_crystal','keen_charm','bond_charm','revive'],
                ['A night market under the leaves! Come morning I head west of the harbor pier.']),
        _roamer('pipvine', 13, 16, 'curious', ((14,10),(15,10),(16,10),(17,10))),
        _roamer('tuftlet', 15, 17, 'shy', ((17,4),(18,4),(19,4),(20,4)),
                night=True, need='hollow_pump', rare=True),
    ],
    'frostmere': [
        _roamer('rimehare', 17, 19, 'shy', ((6,8),(7,8),(8,8),(9,8))),
        _roamer('noctisk', 17, 20, 'curious', ((14,11),(15,11),(16,11),(17,11)), night=True, rare=True),
    ],
}


def available(save, npc, sky):
    if npc.get('need_flag') and not save.has_flag(npc['need_flag']):
        return False
    if npc.get('after_quest') and not quests.is_done(save, npc['after_quest']):
        return False
    if npc.get('night') is not None and npc['night'] != save.night:
        return False
    if npc.get('sky') and npc['sky'] != sky:
        return False
    return not (npc.get('wild') and save.has_flag(adventure.visible_key(npc)))


def _vane(x, y, name, sky, flag, song):
    return {'x': x, 'y': y, 'name': name, 'art': 'vane', 'vane': sky,
            'flag': flag, 'block': True, 'success': song}


STOPS = {
    'vale': [_vane(14, 5, 'Reed vane', 'rain', 'vane_reed', 'A low note ripples across the pond. The reeds tap back.')],
    'whisper': [_vane(8, 7, 'Petal vane', 'sun', 'vane_petal', 'Warm petals unfold around a tiny brass whistle.')],
    'breakwater': [
        _vane(15, 4, 'Shell vane', 'storm', 'vane_shell', 'The shell catches the gale. A high, clear note sails home.'),
        {'x': 15, 'y': 11, 'art': 'fish', 'name': 'Boardwalk shoal', 'need_quest': 'tavi_shoalfin',
         'lines': ['Ask Tavi at Saltwind pier for a fishing line.'], 'catch_prize': ('shoal_bond', 'prime_crystal', 2),
         'encounters': [('saltoad', 50, 7, 9), ('brineback', 35, 7, 9), ('shoalfin', 15, 7, 8)],
         'rain_encounters': [('kelpup', 60, 7, 9), ('saltoad', 40, 7, 9)],
         'storm_encounters': [('coilume', 65, 10, 12), ('brineback', 35, 8, 9)]},
    ],
    'verdant_village': [
        {'x': 22, 'y': 7, 'art': 'fish', 'name': 'Lily pool', 'need_quest': 'tavi_shoalfin',
         'need_flag': 'hollow_pump', 'lines': ['These waters need the old pump and a line from Tavi at Saltwind pier.'],
         'catch_prize': ('lily_bond', 'bond_charm', 1),
         'encounters': [('mosaikoi', 45, 14, 16), ('skimlet', 40, 14, 17), ('spoutusk', 15, 14, 17)]},
    ],
}


# Optional bouts use their own first-win flags, never a guardian or story callback.
# (name, level, active slots, opponents, first-clear reward)
REMATCHES = {
    'Rival Kade': [('Ridge race', 10, 1, ('zephlit','voltkit','magmaw'), 'prime_crystal')],
    'Hiker Bem': [('Trail pair', 11, 2, ('pebblit','breezel'), 'greater_salve')],
    'Scout Neri': [('Tide change', 14, 2, ('kelpup','coilume','brineback'), 'revive')],
    'Ranger Sela': [('Grove patrol', 15, 2, ('puffcap','saltoad','craghorn'), 'keen_charm'),
                    ('Ranger relay', 20, 2, ('rimehare','glimmer','cinderbat','craghorn'), 'aether_crystal')],
}


def clear_key(label):
    return 'rematch:' + label.lower().replace(' ', '_')


def listen(save, fixture, sky, weather_name):
    flag = fixture['flag']
    if save.has_flag(flag):
        return ['Your note is safe in the brass reeds. You can still wait here.']
    if not quests.is_active(save, 'chasing_skies'):
        return ['Fisher Pell keeps a book of wind songs. Ask him at the pond in Vale Village.']
    objective = quests.current_objective(save, 'chasing_skies')
    if objective.get('flag') != flag:
        return ['The notes must be played in order.', objective['text']]
    if not save.party.lead:
        return ['Bring a rested Aether to sing with the vane.']
    if fixture['vane'] != sky:
        return [f"Wait here for {weather_name}, then listen again."]
    lead = save.party.lead
    lead.befriend('quest')
    save.set_flag(flag)
    lines = [f'{lead.name} echoes the wind. ' + fixture['success']]
    lines += quests.notify(save, 'flag', flag=flag)
    lines.append(quests.current_objective(save, 'chasing_skies')['text'])
    return lines


# Extra dialogue never replaces a quest report, starter, story gate or gift.
MEMORIES = {
    'Kid': ('bem_patrol', 'Bem let me walk the trail with him! A shy Voltkit comes out south of the grass when it rains.'),
    'Villager': ('pond_echo', 'The Pebblit sleeps through the night now. I can finally hear the rain on our roof.'),
    'Elder Mara': ('main', 'I woke to the Spring singing this morning. I had forgotten the last verse.'),
    'Canopy Child': ('lantern_run', 'I counted five lilies! At night a Tuftlet skips along the north bank.'),
    'Miller Apprentice': ('mill_reedpip', 'I heard your Reedpip call from across the wheel. The whole flock answered.'),
    'Guide Luma': ('luma_night', 'Two sparks, then a long pause. Your Noctisk taught me how to answer the flock.'),
    'Scout Neri': ('coast_main', 'The Sea Lantern held through the last gale. Watch for Coilume east of the practice sign.'),
    'Ranger Sela': ('echo_trail', 'The shortcut is busy again. Trader Moss sets up south of here by day.'),
    'Fisher Pell': ('chasing_skies', 'Hear that chord? Glimmer still dances east of the Spring gate after dark.'),
}


def local_story(save, name):
    if name == 'Fisher Pell' and (quests.is_active(save, 'chasing_skies') or
                                  (quests.can_offer(save, 'chasing_skies') and 'chasing_skies' not in save.quests)):
        obj = quests.current_objective(save, 'chasing_skies')
        if obj and obj['kind'] == 'talk':
            return ['Three notes! The vanes sing as one. Glimmer has returned to the grove, east of the Spring gate at night.']
        return ['My old wind song has lost its notes. Can your partner call them back?',
                'Face a brass vane and wait for its weather. Listen together when the blade shines.',
                obj['text'] if obj else 'Try the vane just north of this pond in the rain.']
    if name == 'Miller Toma' and save.has_flag(adventure.MILL_RESTORED):
        return ['The wheel turns again. The trail to Verdant Hollow is open in the northeast.']
    if name == 'Canopy Child' and save.has_flag('hollow_pump') and not quests.is_done(save, 'lantern_run'):
        return ['The first lily opened! Tell Herbalist Fen by the pond.']
    if name in MEMORIES:
        quest, line = MEMORIES[name]
        if quests.is_done(save, quest):
            return [line]
    return []


PLAY_STEPS = 32


def play(save):
    lead = save.party.lead
    if not lead:
        return ['Your partner needs a rest.']
    left = calm_steps(save)
    if left:
        return [f'{lead.name} wants to walk {left} more steps before the next game.']
    before = lead.friendship
    lead.befriend('care')
    save.adventure['play_wait'] = PLAY_STEPS
    reward = f'Friendship +{lead.friendship-before}.' if before < 100 else 'Your bond is unbreakable.'
    return [f'{lead.name} copies your whistle and spins around. {reward}',
            'For the next 32 steps, shy Aethers stay calm even if you run.']


def calm_steps(save):
    left = save.adventure.get('play_wait')
    return left if type(left) is int and 0 < left <= PLAY_STEPS else 0
