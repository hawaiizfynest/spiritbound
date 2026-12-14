"""Clock-based routes for residents. Positions never mutate shared maps.

Written by LJ "HawaiizFynest" Eblacas
"""
from .ai import facing_toward
from . import living

# Per-resident waypoints are adjacent tiles starting at the authored home.
# The timetable selects a waypoint, not a teleport, while the area is loaded.
ROUTES = {
    'Fisher Pell': (((17,7),(18,7),(19,7),(20,7)), ((0,0),(55,1),(105,0),(140,3),(220,1))),
    'Kid': (((16,16),(15,16),(14,16),(13,16)), ((0,0),(30,3),(65,1),(105,3),(140,0))),
    'Villager': (((14,15),(15,15),(16,15),(17,15),(18,15),(19,15)), ((0,0),(48,5),(110,3),(140,0))),
    'Scholar Aldo': (((16,12),(15,12),(14,12),(14,11)), ((0,0),(55,3),(100,1),(140,0),(200,2))),
    'Guide Luma': (((15,7),(16,7),(17,7),(18,7),(18,8)), ((0,0),(55,2),(90,0),(140,4),(210,2))),
    'Canopy Child': (((5,12),(5,11),(6,11),(7,11),(8,11)), ((0,0),(45,4),(95,2),(140,0),(195,1))),
    'Tavi': (((29,9),(28,9),(27,9),(26,9),(25,9)), ((0,0),(40,2),(80,0),(140,4),(180,0))),
}
FIELD_ROUTES = {
    'Reedpip': (((9,6),(8,6),(8,5),(7,5)), ((0,0),(40,1),(85,2),(140,3),(195,0))),
}
_ALL_ROUTES = ROUTES | FIELD_ROUTES


def destination(name, clock):
    path, timetable = _ALL_ROUTES[name]
    return path[next(i for start, i in reversed(timetable) if start <= clock % 240)]


def _trail_stop(path, clock):
    # Patrol back and forth, never jump from one end to the other.
    last = len(path)-1
    return path[last - abs(int(clock // 3) % (2*last) - last)]


def seed(region, save):
    residents = {}
    for npc in region.npcs:
        name = npc['name']
        if 'trail' in npc:
            path = npc['trail']
            wanted = _trail_stop(path, save.world_clock)
        elif name in _ALL_ROUTES:
            path = _ALL_ROUTES[name][0]
            wanted = destination(name, save.world_clock)
        else:
            continue
        # A player can load right on the resident's usual daytime or night stop.
        x, y = min((p for p in path if p != (save.px, save.py)),
                   key=lambda p: abs(p[0]-wanted[0]) + abs(p[1]-wanted[1]))
        residents[id(npc)] = {'npc': npc, 'x': x, 'y': y, 'facing': npc['face'],
                              'target': None, 'elapsed': 0.0}
    return residents


STEP = .34


def refresh_visitors(world):
    """When weather changes, never materialize a visitor on an occupied tile."""
    world.waiting_visitors = False
    for r in world.residents.values():
        npc = r['npc']
        if 'trail' not in npc:
            continue
        if not living.available(world.save, npc, world.sky):
            r.update(target=None, hidden=True)
            continue
        if not r.get('hidden'):
            continue
        for p in npc['trail']:
            if (p != (world.px, world.py) and not (world.moving and p == world.move_to)
                    and p != world.companion_tile and not world._blocked(*p)):
                r.update(x=p[0], y=p[1], hidden=False)
                break
        else:
            # A runner and partner can briefly reserve a whole three-tile stall.
            world.waiting_visitors = True


def _trail_goal(world, npc, start, running):
    path = npc['trail']
    def distance(tile):
        return abs(world.px-tile[0]) + abs(world.py-tile[1])
    if npc.get('behavior') == 'curious' and distance(start) <= 5:
        return min(path, key=distance)
    if npc.get('behavior') == 'shy' and distance(start) <= 4:
        if running and not living.calm_steps(world.save):
            # Retreat one step rather than crossing the player to reach a distant end.
            return max((p for p in path if abs(p[0]-start[0])+abs(p[1]-start[1]) <= 1), key=distance)
        return start
    return _trail_stop(path, world.save.world_clock)


def advance(world, dt, running=False):
    if world.waiting_visitors:
        refresh_visitors(world)
    for r in world.residents.values():
        if not world._npc_visible(r['npc']):
            continue
        start = r['x'], r['y']
        if r['target']:
            r['elapsed'] += dt
            if r['elapsed'] >= STEP:
                r['x'], r['y'] = r['target']
                r['target'] = None
            continue
        npc = r['npc']
        name = npc['name']
        if 'trail' in npc:
            path = npc['trail']
            goal = _trail_goal(world, npc, start, running)
        else:
            path = _ALL_ROUTES[name][0]
            goal = destination(name, world.save.world_clock)
        fleeing = npc.get('behavior') == 'shy' and goal != start
        if not fleeing and abs(world.px-start[0]) + abs(world.py-start[1]) == 1:
            r['facing'] = facing_toward(*start, world.px, world.py)
            continue
        if start == goal:
            r['facing'] = npc['face']
            continue
        index = path.index(start)
        nxt = path[index + (1 if path.index(goal) > index else -1)]
        if (nxt == (world.px,world.py) or (world.moving and nxt == world.move_to)
                or (world.save.show_follower and world.save.party.lead and nxt == world.companion_tile)
                or nxt in world.map.warps or nxt in world.map.fixtures or world._blocked(*nxt)):
            continue
        r.update(target=nxt, elapsed=0.0, facing=facing_toward(*start, *nxt))


def position(r):
    x, y = r['x'], r['y']
    if r['target']:
        dx, dy = r['target']
        t = min(1, r['elapsed']/STEP)
        return x+(dx-x)*t, y+(dy-y)*t
    return x,y
