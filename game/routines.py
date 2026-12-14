"""Clock-based routes for residents. Positions never mutate shared maps.

Written by LJ "HawaiizFynest" Eblacas
"""
from .ai import facing_toward

# Per-resident waypoints are adjacent tiles starting at the authored home.
# The timetable selects a waypoint, not a teleport, while the area is loaded.
ROUTES = {
    'Fisher Pell': (((17,7),(18,7),(19,7),(20,7)), ((0,0),(55,1),(105,0),(140,3),(220,1))),
    'Kid': (((16,16),(15,16),(14,16),(13,16)), ((0,0),(30,3),(65,1),(105,3),(140,0))),
    'Villager': (((14,15),(15,15),(16,15),(17,15),(18,15),(19,15)), ((0,0),(48,5),(110,3),(140,0))),
    'Tavi': (((29,9),(28,9),(27,9),(26,9),(25,9)), ((0,0),(40,2),(80,0),(140,4),(180,0))),
}
FIELD_ROUTES = {
    'Reedpip': (((9,6),(8,6),(8,5),(7,5)), ((0,0),(40,1),(85,2),(140,3),(195,0))),
}
_ALL_ROUTES = ROUTES | FIELD_ROUTES


def destination(name, clock):
    path, timetable = _ALL_ROUTES[name]
    return path[next(i for start, i in reversed(timetable) if start <= clock % 240)]


def seed(region, save):
    residents = {}
    for npc in region.npcs:
        name = npc['name']
        if name not in _ALL_ROUTES:
            continue
        path = _ALL_ROUTES[name][0]
        wanted = destination(name, save.world_clock)
        # A player can load right on the resident's usual daytime or night stop.
        x, y = min((p for p in path if p != (save.px, save.py)),
                   key=lambda p: abs(p[0]-wanted[0]) + abs(p[1]-wanted[1]))
        residents[id(npc)] = {'npc': npc, 'x': x, 'y': y, 'facing': npc['face'],
                              'target': None, 'elapsed': 0.0}
    return residents


STEP = .34


def advance(world, dt):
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
        goal = destination(name, world.save.world_clock)
        if abs(world.px-start[0]) + abs(world.py-start[1]) == 1:
            r['facing'] = facing_toward(*start, world.px, world.py)
            continue
        if start == goal:
            r['facing'] = npc['face']
            continue
        path = _ALL_ROUTES[name][0]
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
