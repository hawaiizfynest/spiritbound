"""Field atlas: resolve missions against the actual world and its open exits.

Written by LJ "HawaiizFynest" Eblacas
"""
from collections import deque
from dataclasses import dataclass

from . import dex, quests, forecast, routines, echo, adventure, fieldwork
from .data import SPECIES
from .maps import MAP_DEFS, get_map


@dataclass(frozen=True)
class Pin:
    area: str
    tile: tuple | None
    action: str
    walk: bool = False  # step onto this tile rather than face it
    approach: tuple | None = None  # push from this side of the stone


def unlocked(save, warp):
    return ((not warp.get('need_flag') or save.has_flag(warp['need_flag']))
            and (not warp.get('need_item') or save.inventory.has(warp['need_item'])))


def routes(origin, save=None):
    """Shortest open chains; without a save this describes physical connections."""
    paths = {origin: [origin]}
    todo = deque([origin])
    while todo:
        area = todo.popleft()
        for warp in MAP_DEFS[area]['warps'].values():
            dest = warp['to']
            if dest not in paths and (save is None or unlocked(save, warp)):
                paths[dest] = paths[area] + [dest]
                todo.append(dest)
    return paths


def record_position(save):
    if not save.explored:
        # Legacy saves record outcomes, not footsteps. Only infer regions with
        # evidence, plus the unique connecting trail from the starting village.
        known = {save.map_id}
        for mid, data in MAP_DEFS.items():
            for group in ('npcs', 'chests', 'fixtures'):
                for obj in data.get(group, ()):
                    if any(save.has_flag(obj[k]) for k in ('flag', 'defeat_flag') if obj.get(k)):
                        known.add(mid)
                    if any(q in save.quests for q in obj.get('offers', ())):
                        known.add(mid)
        if 'coast_main' in save.quests:
            known.add('saltwind')
        if save.has_flag('first_clinic_visit'):
            known.add('clinic_in')
        for qid, q in quests.QUESTS.items():
            for obj in q['objectives'][:quests.step_index(save, qid)]:
                if obj['kind'] == 'reach':
                    known.add(obj['map'])
        paths = routes('vale')
        for dest in known:
            for mid in paths.get(dest, ()):
                save.explored.setdefault(mid, set())
    save.explored.setdefault(save.map_id, set()).add((save.px, save.py))


def _objects(group):
    for mid, data in MAP_DEFS.items():
        for obj in data.get(group, ()):
            yield mid, obj


def _xy(obj):
    return obj['x'], obj['y']


def _person(name, action, hunters):
    mid, npc = next((mid, n) for mid, n in _objects('npcs') if n['name'] == name)
    live = hunters.get(id(npc), npc)
    return Pin(mid, _xy(live), action)


def _item(item, action):
    for group, field in (('chests', 'item'), ('fixtures', 'find')):
        for mid, obj in _objects(group):
            if obj.get(field) == item:
                return Pin(mid, _xy(obj), action)


def missions(save):
    """Main story, active errands, then reachable offers, in journal order."""
    reachable = routes(save.map_id, save)
    offers = set()
    for mid, n in _objects('npcs'):
        if mid not in reachable:
            continue
        if n.get('script') == 'starter' and not save.started:
            offers.add('main')
        story = n.get('story')
        if story and save.has_flag(story['need_flag']):
            offers.add(story['offer'])
        for qid in n.get('offers', ()):
            if quests.can_offer(save, qid):
                offers.add(qid)
    ids = [q for q in quests.QUESTS if quests.current_objective(save, q)
           or (q in offers and quests.status(save, q) == quests.NOT_STARTED)]
    return sorted(ids, key=lambda q: (not quests.QUESTS[q]['main'], not quests.is_active(save, q)))


def _habitat(save, sid, paths):
    # Prefer grass in the current region. Dusk/dawn changes which table is live.
    for mid in paths:
        m = get_map(mid)
        if any(s == sid for s, *_ in m.wild_table(save.night, forecast.outlook(mid, save.world_clock)[0], save.flags)):
            name = SPECIES[sid]['name']
            terrain = {'snow': 'snow reeds', 'coast': 'tracks', 'vault': 'crystals'}.get(m.biome, 'tall grass')
            return Pin(mid, None, f'Bond {name} in the {terrain}.', True)
    if 'frost_lodge' in paths:
        m = get_map('frostmere')
        if any(s == sid for s, *_ in m.wild_table(not save.night)):
            when = 'day' if save.night else 'night'
            rest = next(f for f in MAP_DEFS['frost_lodge']['fixtures'] if f.get('rest_at') == when)
            return Pin('frost_lodge', _xy(rest), f"{rest['name']} for {SPECIES[sid]['name']}.")


def _catalog(save, hunters):
    if dex.is_complete(save):
        return _person('Scholar Aldo', 'Show Aldo your completed iDentifi.', hunters)
    paths = routes(save.map_id, save)
    missing = set(dex.bondable_species()) - save.dex_bonded
    for mid in paths:
        for sid, *_ in get_map(mid).wild_table(save.night, forecast.outlook(mid, save.world_clock)[0], save.flags):
            if sid in missing:
                return _habitat(save, sid, paths)
    for sid, species in SPECIES.items():
        if not species['evolve'] or species['evolve'][1] not in missing:
            continue
        level, evolved = species['evolve']
        if any(a.species_id == sid for a in save.party.members):
            return Pin('whisper', None, f"Train {species['name']} to Lv {level} for {SPECIES[evolved]['name']}.", True)
        if any(a.species_id == sid for a in save.party.reserve):
            mid, fixture = next((mid, f) for mid, f in _objects('fixtures') if f.get('sanctuary'))
            return Pin(mid, _xy(fixture), f"Withdraw {species['name']} for training.")
        catch = _habitat(save, sid, paths)
        if catch:
            return catch
    for sid in dex.bondable_species():
        if sid in missing:
            catch = _habitat(save, sid, paths)
            if catch:
                return catch
    return _person('Scholar Aldo', 'Advance the story to open more habitats.', hunters)


def objective(save, qid, hunters=None):
    """Resolve a journal entry to a real NPC, fixture, chest or habitat."""
    # Remote residents use the timetable; on the current map use their live
    # position instead (they may be waiting for the player to pass).
    positions = {id(n): dict(zip(('x','y'), routines.destination(n['name'], save.world_clock)))
                 for _, n in _objects('npcs') if n['name'] in routines.ROUTES}
    positions.update(hunters or {})
    hunters = positions
    q = quests.QUESTS[qid]
    obj = quests.current_objective(save, qid)
    if not obj:
        if quests.status(save, qid) != quests.NOT_STARTED:
            return None
        if qid == 'echo_trail' and save.has_flag(echo.STONEBREAK) and save.map_id != 'grove':
            # Sela's pre-update students can start at the rock without backtracking.
            obj = q['objectives'][0]
            rock = next(f for f in MAP_DEFS['whisper']['fixtures'] if f.get('flag') == echo.ENTRY)
            return Pin('whisper', _xy(rock), obj['text'])
        name = q['giver']
        verb = 'Challenge' if qid in ('kade_starter_lesson', 'starwell_main') else 'Speak to'
        return _person(name, f'{verb} {name}.', hunters)
    kind, text = obj['kind'], obj['text']
    flag = obj.get('flag')
    # The bandit can steal a key after its one-time chest is already open.
    required = obj.get('take') or obj.get('item')
    if obj.get('map') == 'spring':
        required = 'spring_key'
    elif flag == 'starwell_door':
        required = 'starwell_key'
    if required and not save.inventory.has(required):
        for _, npc in _objects('npcs'):
            if npc.get('robber') and required in save.stashes.get(npc['robber'], {}).get('items', {}):
                return _person(npc['name'], 'Recover your supplies from the bandit.', hunters)
    if kind == 'reach':
        return Pin(obj['map'], None, text, True)
    if kind == 'bond' and obj.get('species') == 'reedpip':
        if not save.has_flag(adventure.MILL_BRIDGE):
            return _mill_pin(save)
        return _person('Reedpip', text, hunters)
    if kind == 'talk' or flag == 'got_starter_kit':
        return _person(obj.get('who', q['giver']), text, hunters)
    if kind == 'defeat':
        npc = next(n for _, n in _objects('npcs') if n.get('defeat_flag') == flag)
        return _person(npc['name'], text, hunters)
    if kind == 'collect':
        if obj['item'] == 'salve':
            return _person('Tomas', 'Buy Salves at the supply counter.', hunters)
        return _item(obj['item'], text)
    if kind == 'bond':
        if obj['species'] in ('shoalfin', 'finnow') and (qid == 'tavi_shoalfin' or
                (save.map_id == 'saltwind' and 'tavi_shoalfin' in save.quests)):
            spot = next(f for f in MAP_DEFS['saltwind']['fixtures'] if f.get('encounters'))
            return Pin('saltwind', _xy(spot), f"Fish at the pier. {text}")
        return _habitat(save, obj['species'], routes(save.map_id, save))
    if flag == adventure.MILL_ENTRY and not save.has_flag(adventure.MILL_ENTRY):
        rock = next(f for f in MAP_DEFS['whisper']['fixtures'] if f.get('flag') == adventure.MILL_ENTRY)
        return Pin('whisper', _xy(rock), 'Use Stonebreak to reach Hushwater Mill.')
    if flag == adventure.MILL_BRIDGE:
        fixture = next(f for f in MAP_DEFS['hushwater']['fixtures'] if f.get('flag') == adventure.MILL_BRIDGE)
        return Pin('hushwater', _xy(fixture), 'Anchor Bond Thread and ring the first bell.')
    if flag == adventure.MILL_RESTORED:
        return _mill_pin(save)
    if flag == adventure.VERDANT_ENTRY:
        fixture = next(f for f in MAP_DEFS['verdant_village']['fixtures'] if f.get('barrier') == adventure.VERDANT_ENTRY)
        return Pin('verdant_village', _xy(fixture), 'Open the root gate.')
    if flag == adventure.ROOT_BRIDGE:
        fixture = next(f for f in MAP_DEFS['verdant_sanctuary']['fixtures'] if f.get('flag') == adventure.ROOT_BRIDGE)
        return Pin('verdant_sanctuary', _xy(fixture), 'Raise the root bridge with Bond Thread.',
                   approach=(13, 4) if adventure.anchored(save, 'verdant_sanctuary') else None)
    if flag == adventure.TIDEWALK:
        fixture = next(f for f in MAP_DEFS['verdant_sanctuary']['fixtures'] if f.get('learn') == adventure.TIDEWALK)
        return Pin('verdant_sanctuary', _xy(fixture), 'Learn Tidewalk at the sanctuary spring.')
    if flag == echo.LINK:
        fixtures = echo.ECHO_CUT['fixtures']
        if save.has_flag('echo_hint'):
            index = echo.next_move(save)
            if index is not None:
                crystal = next(f for f in fixtures if f.get('crystal') == index)
                return Pin('echo_cut', _xy(crystal), f"Tablet hint: strike the {crystal['name']}.")
        tablet = next(f for f in fixtures if f.get('relay_hint'))
        return Pin('echo_cut', _xy(tablet), f'Light all three crystals ({sum(echo.lights(save))}/3). Tablet: rules or hint.')
    if flag == 'rainbell_won':
        raining = forecast.outlook('saltwind', save.world_clock)[0] == 'rain'
        key = 'encounters' if raining else 'derby'
        spot = next(f for f in MAP_DEFS['saltwind']['fixtures'] if f.get(key))
        action = (f'Bond at the pier. Stamps: {save.derby_count % forecast.DERBY_GOAL}/{forecast.DERBY_GOAL}.'
                  if raining else 'Wait for rain at the blue board.')
        return Pin('saltwind', _xy(spot), action)
    if flag == 'bonded_wild_aether':
        area = save.map_id if MAP_DEFS[save.map_id].get('encounters') else 'whisper'
        return Pin(area, None, text, True)
    if flag == 'catalog_complete':
        return _catalog(save, hunters)
    if flag == 'starwell_plate':
        return _stone_target(save, 'starwell')
    if flag == fieldwork.PLATE:
        return _stone_target(save, 'coilworks')
    if flag == fieldwork.EMBERLIGHT:
        shrine = next(f for f in MAP_DEFS['wickroot']['fixtures'] if f.get('learn') == flag)
        return Pin('wickroot', _xy(shrine), text)
    if flag == 'starwell_door' and not save.inventory.has('starwell_key'):
        return _item('starwell_key', 'Open the chest for the Starwell Key.')
    for mid, f in _objects('fixtures'):
        if f.get('flag') == flag:
            return Pin(mid, _xy(f), 'Open the inner door.' if flag == 'starwell_door' else text)


def _mill_pin(save):
    if not save.has_flag(adventure.BOND_THREAD):
        return Pin('hushwater', (5, 9), 'Learn Bond Thread at the shrine.')
    east = save.has_flag(adventure.MILL_BRIDGE)
    ring, bell, stand = ((17, 3), (10, 3), (9, 3)) if east else ((3, 11), (10, 11), (11, 11))
    if adventure.anchor_position(save, 'hushwater') != ring:
        return Pin('hushwater', ring, 'Face the ring and anchor your partner.')
    return Pin('hushwater', bell, 'Stand on the far side and face the bell.', approach=stand)


def _stone_target(save, area):
    m = get_map(area)
    puzzle = m.block_puzzle
    x, y = fieldwork.stone_position(save, m)
    sx, sy = puzzle['plate']
    for dx,dy,direction in ((1,0,'east'),(-1,0,'west'),(0,1,'south'),(0,-1,'north')):
        if (sx-x)*dx + (sy-y)*dy <= 0:
            continue
        stand, target = (x-dx,y-dy), (x+dx,y+dy)
        if any(not m.tile_walkable(*p) or p in m.warps or p == puzzle['gate']
               or (m.chest_at(*p) and not save.has_flag(m.chest_at(*p)['flag']))
               for p in (stand, target)):
            continue
        if (fieldwork.within_track(puzzle, target) and target not in m.fixtures
                and not m.fixtures.get(stand, {}).get('block')):
            return Pin(m.id, (x,y), f'Push the stone {direction} toward the plate.', approach=stand)
    reset = next(p for p,f in m.fixtures.items() if f.get('reset_block'))
    return Pin(m.id, reset, 'Reset the stone, then push it east.')


def _shortest_walk(world, goals):
    """Use real collision rules, including hunters and barriers. Don't cut across warps."""
    origin = world.px, world.py
    previous = {origin: None}
    todo = deque([origin])
    while todo:
        pos = todo.popleft()
        if pos in goals:
            path = []
            while pos is not None:
                path.append(pos)
                pos = previous[pos]
            return path[::-1]
        x, y = pos
        for p in ((x+1,y), (x-1,y), (x,y-1), (x,y+1)):
            if p in previous or (p in world.map.warps and p not in goals):
                continue
            if not world._blocked(*p):
                previous[p] = pos
                todo.append(p)
    return []


def guidance(world, pin):
    """Next on-foot destination and route, ending beside interactable objects."""
    if not pin:
        return None, [], 'Explore Aetheria.'
    m, save = world.map, world.save
    if m.id != pin.area:
        chain = routes(m.id, save).get(pin.area)
        if not chain:
            return None, [], 'Route sealed. Check the story missions.'
        nxt = chain[1]
        goals = {p for p,w in m.warps.items() if w['to'] == nxt and unlocked(save, w)}
        action = 'Go to ' + MAP_DEFS[nxt]['name'] + '.'
    elif pin.tile is not None:
        if pin.approach:
            goals = {pin.approach}
        elif pin.walk:
            goals = {pin.tile}
        else:
            x, y = pin.tile
            goals = {(x+1,y),(x-1,y),(x,y+1),(x,y-1)} - m.warps.keys()
        action = pin.action
    else:
        goals = {(x,y) for y in range(m.h) for x in range(m.w) if m.is_tall(x,y)}
        action = pin.action
    path = _shortest_walk(world, goals)
    dest = pin.tile if m.id == pin.area and pin.tile else path[-1] if path else None
    if not path:
        action = 'Path blocked. Check nearby gates or obstacles.'
    return dest, path, action
