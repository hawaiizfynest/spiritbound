"""Aetheria's field atlas and the non-blocking wild Aether report.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache
from random import Random

import pygame

from . import audio, config as C, navigation as nav, quests, forecast, echo, adventure, living
from .core import State, draw_panel, draw_text, text_width, wrap_text
from .data import SPECIES
from .maps import MAP_DEFS, get_map
from .ui import draw_creature

# Positions on the illustrated regional chart. Roads come from the real warps.
LANDMARKS = {
    'vale': (96, 317, 'Vale Village'), 'clinic_in': (59, 239, 'Clinic'),
    'house_in': (142, 239, 'Home'), 'shop_in': (96, 402, 'Supplies'),
    'whisper': (236, 317, 'Whisper Route'), 'grove': (236, 205, 'Hollow Grove'),
    'spring': (274, 113, 'Spring'), 'frostmere': (142, 143, 'Frostmere'),
    'frost_lodge': (57, 127, 'Lodge'), 'starwell': (73, 76, 'Starwell'),
    'saltwind': (387, 317, 'Saltwind'), 'chandlery_in': (420, 238, 'Chandlery'),
    'breakwater': (364, 403, 'Breakwater'), 'tidevault': (454, 376, 'Tidevault'),
    'echo_cut': (300, 251, 'Echo Cut'),
    'hushwater': (310, 346, 'Hushwater Mill'),
    'verdant_village': (346, 205, 'Verdant Hollow'),
    'verdant_sanctuary': (380, 126, 'Rootsong Sanctuary'),
    'wickroot': (236, 397, 'Wickroot'), 'coilworks': (190, 73, 'Coilworks'),
}


def _diamond(s, x, y, r, color):
    pygame.draw.polygon(s, color, [(x,y-r),(x+r,y),(x,y+r),(x-r,y)])


def _badge(s, x, y, color, symbol):
    pygame.draw.circle(s, C.NEAR_BLACK, (x,y), 10)
    pygame.draw.circle(s, color, (x,y), 8)
    draw_text(s, symbol, x, y, 19, C.NEAR_BLACK, bold=True, center=True)


def _here(s, pos):
    pygame.draw.circle(s, C.NEAR_BLACK, pos, 8)
    pygame.draw.circle(s, C.ACCENT, pos, 6)
    pygame.draw.circle(s, C.WHITE, pos, 3)


def wildlife(region, night, sky=None, flags=()):
    return sorted(region.wild_table(night, sky, flags), key=lambda row: -row[1])


def draw_report(screen, region, night, sky=None, flags=()):
    table = wildlife(region, night, sky, flags)
    entries = table[:3]
    if not entries:
        return
    left = C.SCREEN_W - 12 - len(entries)*99
    draw_panel(screen, (left, 12, len(entries)*99, 90), fill=C.NEAR_BLACK, border=C.ACCENT)
    label = 'Nearby Aethers' + ('  /  Night' if night else '  /  Day')
    label += f'  /  Lv {min(row[2] for row in table)}-{max(row[3] for row in table)}'
    draw_text(screen, label, left+14, 21, 18, C.ACCENT, bold=True)
    for i, (sid, *_) in enumerate(entries):
        x = left + 49 + i*99
        draw_creature(screen, sid, x, 57, 26)
        draw_text(screen, SPECIES[sid]['name'], x, 87, 18, center=True)


@lru_cache(maxsize=1)
def _coastline():
    # A low-resolution relief painting: shallow turquoise shelf, foothills,
    # forest and a winding river. Drawn once, then magnified with crisp pixels.
    s = pygame.Surface((244, 191))
    s.fill('#194966')
    rng = Random(189)
    for _ in range(160):
        x,y = rng.randrange(244), rng.randrange(191)
        s.fill('#2d6981', (x,y,rng.randrange(2,9),1))
    outline = [(0,0),(141,0),(155,13),(149,25),(179,35),(178,60),(164,67),
               (178,83),(206,76),(224,93),(216,113),(195,116),(201,129),
               (185,154),(168,176),(138,169),(104,158),(91,174),(59,183),
               (24,173),(0,181)]
    for w,c in ((12,'#29798b'),(7,'#65afa0'),(4,'#ebc477')):
        pygame.draw.lines(s, c, True, outline, w)
    pygame.draw.polygon(s, '#759d60', outline)
    pygame.draw.polygon(s, '#619675', [(0,0),(142,0),(128,40),(159,64),(129,103),(84,92),(70,75),(0,81)])
    pygame.draw.polygon(s, '#97b8bb', [(0,0),(104,0),(91,32),(68,64),(36,58),(0,66)])
    for i in range(46):
        x, y = rng.randrange(2,164), rng.randrange(9,155)
        if x < 98 and y < 57:
            pygame.draw.polygon(s, '#50647e', [(x-11,y),(x,y-18),(x+11,y)])
            pygame.draw.polygon(s, '#ebf1df', [(x-8,y-6),(x,y-18),(x+4,y-9),(x,y-11),(x-2,y-7)])
        elif y < 132:
            for j in range(4):
                u,v = x+j*4,y+rng.randrange(-3,4)
                pygame.draw.polygon(s,'#295c50',[(u-4,v),(u,v-9),(u+4,v)])
                pygame.draw.lines(s,'#9bc773',False,[(u-3,v-3),(u,v-8),(u+1,v-7)])
    river = [(128,18),(112,30),(111,58),(90,82),(102,108),(91,129),(101,146),(122,162)]
    pygame.draw.lines(s, '#44889d', False, river, 5)
    pygame.draw.lines(s, '#85dfd1', False, river, 2)
    for x,y in ((217,151),(228,163),(213,169)):
        pygame.draw.ellipse(s, '#66b9bc', (x-11,y-7,22,14))
        pygame.draw.ellipse(s, '#dac482', (x-8,y-5,16,10))
        pygame.draw.ellipse(s, '#759d60', (x-6,y-4,12,7))
    return pygame.transform.scale(s, (488,382))


def _road(s, a, b, color, width):
    x,y = LANDMARKS[a][:2]
    u,v = LANDMARKS[b][:2]
    pygame.draw.lines(s, color, False, [(x,y), ((x+u)//2+4,(y+v)//2-7),(u,v)], width)


def _hidden(save, mid):
    key = echo.ENTRY if mid == 'echo_cut' else MAP_DEFS[mid].get('secret')
    return key and mid not in save.explored and not save.has_flag(key)


def _world(s, save, area, pins, selected):
    s.blit(_coastline(), (19,51))
    for mid, data in MAP_DEFS.items():
        for dest in {w['to'] for w in data['warps'].values()}:
            if mid < dest:
                if _hidden(save, mid) or _hidden(save, dest):
                    continue
                if 'echo_cut' in (mid, dest):
                    flag = echo.ENTRY if 'whisper' in (mid, dest) else echo.LINK
                    if not save.has_flag(flag):
                        continue
                if 'hushwater' in (mid, dest) and not save.has_flag(adventure.MILL_ENTRY):
                    continue
                if 'verdant_village' in (mid, dest) and not save.has_flag(adventure.MILL_RESTORED):
                    continue
                if 'verdant_sanctuary' in (mid, dest) and not save.has_flag(adventure.VERDANT_ENTRY):
                    continue
                _road(s, mid, dest, '#253950', 6)
                col = '#e1cf9f' if mid in save.explored and dest in save.explored else '#718597'
                _road(s, mid, dest, col, 2)
    if selected:
        path = nav.routes(save.map_id, save).get(selected.area, [])
        for a, b in zip(path, path[1:]):
            _road(s, a, b, C.GOLD, 4)
    for mid, (x, y, label) in LANDMARKS.items():
        known = mid in save.explored
        if _hidden(save, mid):
            label = '???'
        if mid == area:
            pygame.draw.circle(s, C.WHITE, (x,y), 16, 2)
        if mid == save.map_id:
            _here(s, (x,y))
        else:
            _diamond(s, x,y,10,C.NEAR_BLACK)
            _diamond(s, x,y,7,C.WHITE if known else C.DIM)
            if not known:
                _diamond(s, x,y,5,C.NEAR_BLACK)
        w = text_width(label, 17)+12
        pygame.draw.rect(s, C.NEAR_BLACK, (x-w//2,y+11,w,18), border_radius=4)
        draw_text(s, label, x, y+20, 17, C.WHITE if known else C.GREY, center=True)
        here = [q for q,p in pins.items() if p.area == mid]
        active = any(quests.is_active(save, q) for q in here)
        if active:
            _badge(s, x+13, y-11, C.GOLD, '!')
        if any(not quests.is_active(save, q) for q in here):
            _badge(s, x+32 if active else x+13, y-11, C.ACCENT, '+')
        if selected and selected.area == mid:
            _diamond(s, x-13, y-11, 8, C.NEAR_BLACK)
            _diamond(s, x-13, y-11, 6, C.GOLD)
    draw_text(s, 'N', 470, 76, 19, C.WHITE, center=True, bold=True)
    pygame.draw.polygon(s, C.GOLD, [(470,87),(461,110),(470,104),(479,110)])


def _local(s, save, m, pins, selected, dest, path, world):
    frame = pygame.Rect(19,51,488,382)
    s.fill(C.NEAR_BLACK, frame)
    if m.id not in save.explored:
        draw_text(s, 'Unvisited', 263, 215, 32, C.GOLD, center=True, bold=True)
        draw_text(s, 'Enter this area to begin surveying it.', 263, 250, 21, C.GREY, center=True)
        return
    size = min(24, 474//m.w, 366//m.h)
    left, top = frame.centerx-size*m.w//2, frame.centery-size*m.h//2
    def center(p):
        return left+p[0]*size+size//2, top+p[1]*size+size//2
    walked = save.explored[m.id]
    if not walked:
        draw_text(s, 'Visited before the atlas was drawn.', 263, 215, 21, C.GOLD, center=True)
        draw_text(s, 'Return to start charting this area.', 263, 246, 19, C.GREY, center=True)
        return
    # Reveal the nearby landscape, retaining a separate breadcrumb for every
    # actual footstep. Looking at another area never changes its history.
    seen = {(x+dx,y+dy) for x,y in walked for dx in range(-5,6) for dy in range(-4,5)
            if abs(dx)+abs(dy) <= 7}
    for y, row in enumerate(m.grid):
        for x, ch in enumerate(row):
            px, py = left+x*size, top+y*size
            rect = (px,py,size,size)
            if (x,y) not in seen:
                s.fill('#233653' if (x+y)%2 else '#243956', rect)
                continue
            if ch in 'TZ~SP':
                col = '#306c62' if ch in 'TP' else '#3289ac'
            elif ch in '=derD':
                col = '#efc588'
            elif not m.tile_walkable(x,y):
                col = '#525875'
            elif m.is_tall(x,y):
                col = '#399165'
            else:
                col = {'snow':'#c6e0df','vault':'#9390ad','echo':'#648297','coast':'#d1b384',
                       'spring':'#8789aa'}.get(m.biome, '#c49570' if ch == 'F' else '#8aba76')
            s.fill(col, rect)
            cx,cy = center((x,y))
            if ch in 'TP':
                pygame.draw.polygon(s, '#77b974', [(px+2,cy+4),(cx,py+1),(px+size-2,cy+4)])
            elif ch in '~SZ':
                s.fill('#7ad3d6', (cx-3,cy,6,1))
            elif m.is_tall(x,y):
                pygame.draw.lines(s, '#9ee570', False, [(cx-4,cy-2),(cx,cy+3),(cx+3,cy-3)], 2)
            if (x,y) in walked:
                pygame.draw.circle(s, '#234948', (cx,cy), 3)
                pygame.draw.circle(s, C.WHITE, (cx,cy), 2)
    for p, fixture in m.fixtures.items():
        if p in seen and 'crystal' in fixture:
            cx, cy = center(p)
            _diamond(s, cx, cy, 8, C.NEAR_BLACK)
            _diamond(s, cx, cy, 6, C.ACCENT if save.has_flag(fixture['lit_flag']) else C.DIM)
        if p in seen and 'barrier' in fixture and p not in m.warps and echo.sealed(save, fixture):
            cx, cy = center(p)
            s.fill(C.RED, (cx-6,cy-3,12,6))
        if p in seen and fixture.get('practice'):
            _badge(s, *center(p), C.ACCENT, 'P')
        if p in seen and (fixture.get('field_tool') or fixture.get('learn')) and p not in m.warps:
            flag = fixture.get('flag') or fixture.get('learn')
            _diamond(s, *center(p), 5, C.GREEN if save.has_flag(flag) else C.GOLD)
        if p in seen and fixture.get('vane'):
            _badge(s, *center(p), C.ACCENT if save.has_flag(fixture['flag']) else C.GOLD, 'V')
        if p in seen and fixture.get('encounters') and living.available(save, fixture, None):
            _badge(s, *center(p), C.BLUE, 'F')
        if fixture.get('derby') and p in seen:
            cx, cy = center(p)
            pygame.draw.rect(s, C.NEAR_BLACK, (cx-7,cy-6,15,13), border_radius=2)
            pygame.draw.rect(s, C.BLUE, (cx-5,cy-4,11,9), border_radius=2)
            pygame.draw.ellipse(s, C.WHITE, (cx-3,cy-2,7,5))
    if m.block_puzzle:
        puzzle = m.block_puzzle
        cx, cy = center(puzzle['plate'])
        _diamond(s, cx, cy, 7, C.ACCENT)
        _diamond(s, cx, cy, 4, C.DARK)
        gates = {p: f['flag'] for p,f in m.fixtures.items() if f.get('unlock')}
        gates[puzzle['gate']] = puzzle['flag']
        for p, flag in gates.items():
            cx, cy = center(p)
            s.fill(C.GREEN if save.has_flag(flag) else C.RED, (cx-6,cy-3,12,6))
    if m.id == save.map_id and len(path) > 1:
        line = [center(p) for p in path]
        pygame.draw.lines(s, C.NEAR_BLACK, False, line, 6)
        pygame.draw.lines(s, C.GOLD, False, line, 3)
    for p, warp in m.warps.items():
        if _hidden(save, warp['to']) or (warp['to'] == 'echo_cut' and p not in seen and not nav.unlocked(save, warp)):
            continue
        cx,cy = center(p)
        pygame.draw.rect(s, C.NEAR_BLACK, (cx-5,cy-6,11,13))
        s.fill(C.WHITE if nav.unlocked(save, warp) else C.RED, (cx-3,cy-4,7,10))
    if m.id == save.map_id:
        for r in world.residents.values():
            npc, tile = r['npc'], (r['x'], r['y'])
            if tile in seen and world._npc_visible(npc):
                if npc.get('wild'):
                    _badge(s, *center(tile), C.GOLD if npc.get('rare') else C.GREEN, 'W')
                elif npc.get('shop'):
                    _badge(s, *center(tile), C.GOLD, 'M')
    for qid, pin in pins.items():
        if pin.area == m.id and pin.tile:
            active = quests.is_active(save, qid)
            _badge(s, *center(pin.tile), C.GOLD if active else C.ACCENT, '!' if active else '+')
    if m.id != save.map_id:
        dest = selected.tile if selected and selected.area == m.id else None
    if dest:
        cx,cy = center(dest)
        _diamond(s,cx,cy,13,C.NEAR_BLACK)
        _diamond(s,cx,cy,10,C.GOLD)
        _diamond(s,cx,cy,5,C.NEAR_BLACK)
    if m.id == save.map_id:
        _here(s, center((save.px,save.py)))
        if getattr(m, 'tidewalk', False) and save.has_flag(adventure.TIDEWALK):
            draw_text(s, 'Tidewalk waters open', frame.centerx, frame.bottom - 16, 16, C.ACCENT, center=True)


class AtlasState(State):
    def __init__(self, app, quest=None):
        super().__init__(app)
        self.save = app.save
        from .overworld import OverworldState
        self.world = next(state for state in reversed(app.stack) if isinstance(state, OverworldState))
        self.area = self.save.map_id
        self.local = bool(quest)
        self.page = 0
        self.pins = {}
        positions = self.world.live_positions()
        for qid in nav.missions(self.save):
            pin = nav.objective(self.save, qid, positions)
            if pin:
                self.pins[qid] = pin
        self.ids = list(self.pins)
        self.qid = next((q for q in (quest, self.save.tracked_quest) if q in self.pins),
                        self.ids[0] if self.ids else None)
        self.image = None

    def update(self, inp, dt):
        if inp.pressed('cancel') or inp.pressed('map'):
            audio.sfx('back')
            self.app.pop()
            return
        direction = inp.dir_repeat()
        if direction in ('left','right'):
            areas = list(LANDMARKS)
            self.area = areas[(areas.index(self.area) + (1 if direction == 'right' else -1)) % len(areas)]
            self.page = 0
        elif direction in ('up','down') and self.ids:
            self.qid = self.ids[(self.ids.index(self.qid) + (1 if direction == 'down' else -1)) % len(self.ids)]
            self.area, self.page = self.save.map_id, 0
        elif inp.pressed('menu'):
            self.local = not self.local
        elif inp.pressed('run'):
            self.page += 1
        elif inp.pressed('confirm') and self.qid:
            self.save.tracked_quest = None if self.save.tracked_quest == self.qid else self.qid
            self.local = True
            self.area, self.page = self.save.map_id, 0
            audio.sfx('select')
        else:
            return
        self.image = None

    def draw(self, screen):
        # The overworld is paused. Repaint only after a navigation input.
        if self.image is None:
            self.image = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
            self._paint(self.image)
        screen.blit(self.image, (0,0))

    def _paint(self, s):
        s.fill(C.DARK)
        m = get_map(self.area)
        save, q = self.save, self.qid
        pin = self.pins.get(q)
        dest, path, action = nav.guidance(self.world, pin)
        draw_text(s, 'FIELD ATLAS', 18, 15, 26, C.GOLD, bold=True)
        draw_text(s, 'Local trail' if self.local else 'Aetheria', 182, 16, 23, C.WHITE)
        count = sum(mid in save.explored for mid in LANDMARKS)
        draw_text(s, f'{count} / {len(LANDMARKS)} areas visited', 782, 16, 22, C.ACCENT, right=True)
        draw_panel(s, (14,46,498,392))
        if self.local:
            _local(s, save, m, self.pins, pin, dest, path, self.world)
        else:
            _world(s, save, self.area, self.pins, pin)
        draw_panel(s, (522,46,264,245))
        draw_text(s, 'MISSIONS', 538, 61, 19, C.ACCENT, bold=True)
        if pin:
            draw_text(s, f'{self.ids.index(q)+1} / {len(self.ids)}', 769, 61, 19, C.GREY, right=True)
            draw_text(s, quests.QUESTS[q]['title'], 538, 85, 23, C.GOLD, bold=True)
            status = 'Active' if quests.is_active(save,q) else 'Available'
            if q == save.tracked_quest:
                status += '  /  Tracking'
            draw_text(s, status, 538, 109, 18, C.GREY)
            for i,line in enumerate(wrap_text(pin.action, 19, 230)):
                draw_text(s, line, 538, 132+i*18, 19, C.WHITE)
            draw_text(s, MAP_DEFS[pin.area]['name'], 538, 191, 20, C.ACCENT)
            if pin.area == save.map_id and path:
                if len(path) == 1:
                    action = 'Search this patch.' if pin.walk else 'Face the marker and interact.'
                elif not self.local:
                    action = f'Open Local for the trail ({len(path)-1} steps).'
                elif self.area != save.map_id:
                    action = 'Select your current area for the trail.'
                else:
                    action = f'Follow the gold trail ({len(path)-1} steps).'
            for i,line in enumerate(wrap_text(action, 18, 230)):
                draw_text(s, line, 538, 214+i*17, 18, C.WHITE)
            draw_text(s, 'Z / A   ' + ('Stop tracking' if save.tracked_quest == q else 'Track on foot'),
                      538, 259, 19, C.GOLD)
        else:
            draw_text(s, 'No open missions.', 538, 96, 22, C.WHITE)
        draw_panel(s, (522,299,264,217))
        known = self.area in save.explored
        hidden = _hidden(save, self.area)
        draw_text(s, '???' if hidden else m.name, 538, 313, 22, C.WHITE, bold=True)
        sky, after, seconds = forecast.outlook(m.id, save.world_clock)
        entries = wildlife(m, save.night, sky, save.flags) if known else []
        fishing = [row for f in m.fixtures.values() if f.get('encounters') and living.available(save, f, sky)
                   for row in m.fishing_table(f, sky)] if known else []
        roaming = [(n['creature'], 1, *n['levels']) for n in m.npcs if n.get('wild') and
                   (self.world._npc_visible(n) if self.area == save.map_id else living.available(save, n, sky))] if known else []
        label = 'Here now' if self.area == save.map_id else 'Visited' if known else 'Unvisited'
        if known and seconds:
            forecast.symbol(s, sky, 757, 321)
            phase = 'Night' if save.night else 'Day'
            label = f'{phase}   {forecast.name(sky)} > {forecast.name(after)} in {seconds}s'
        else:
            label += '  /  Night' if save.night else '  /  Day'
        draw_text(s, label, 538, 338, 17 if seconds else 18, C.ACCENT)
        if entries or fishing or roaming:
            tables = (('Wildlife', entries), ('Fishing', fishing), ('Roaming', roaming))
            pages = [(kind, table[i:i+3]) for kind, table in tables
                     for i in range(0, len(table), 3)]
            index = self.page % len(pages)
            kind, rows = pages[index]
            for i, (sid, _, lo, hi) in enumerate(rows):
                cy = 372+39*i
                draw_creature(s, sid, 557, cy, 24)
                name = SPECIES[sid]['name']
                draw_text(s, name, 585, cy-6, 19, C.ACCENT if sid in save.dex_bonded else C.WHITE)
                level = f'Lv {lo}-{hi}' if hi != lo else f'Lv {lo}'
                draw_text(s, level, 770, cy-6, 17, C.GREY, right=True)
            hint = f'Shift / X   {kind} {index+1}/{len(pages)}' if len(pages) > 1 else 'Wild Aethers'
            if kind == 'Fishing' and sky == 'rain' and m.id == 'saltwind':
                hint = f'Rainbell Derby   {save.derby_count % forecast.DERBY_GOAL}/{forecast.DERBY_GOAL}     Shift / X'
            draw_text(s, hint, 538, 484, 18, C.GREY)
        elif known and m.dark_until:
            draw_text(s, 'Field notes', 538, 372, 20, C.GOLD, bold=True)
            stages = [(f['name'], f.get('flag') or f.get('learn')) for f in m.fixtures.values()
                      if f.get('field_tool') or f.get('learn')]
            if m.block_puzzle:
                stages.insert(0, ('Pressure plate', m.block_puzzle['flag']))
            for i, (name, flag) in enumerate(stages):
                draw_text(s, name, 538, 398+24*i, 19, C.WHITE)
                done = save.has_flag(flag)
                draw_text(s, 'Done' if done else 'Pending', 770, 398+24*i, 18, C.ACCENT if done else C.GREY, right=True)
        elif known and m.id == 'echo_cut':
            draw_text(s, 'Crystal relay', 538, 372, 20, C.GOLD, bold=True)
            for i, (name, lit) in enumerate(zip(echo.NAMES, echo.lights(save))):
                x = 573 + 77*i
                _diamond(s, x, 415, 10, C.NEAR_BLACK)
                _diamond(s, x, 415, 7, C.ACCENT if lit else C.DIM)
                draw_text(s, name, x, 440, 18, center=True)
            label = 'Grove and coast open' if save.has_flag(echo.LINK) else 'Read the tablet for a hint.'
            draw_text(s, label, 538, 477, 19, C.ACCENT)
        else:
            draw_text(s, 'No wild encounters.' if known else 'Wildlife not surveyed.', 538, 383, 19, C.GREY)
        _here(s, (29,460))
        draw_text(s, 'You', 42, 453, 18)
        _badge(s, 102,460,C.ACCENT,'+')
        draw_text(s, 'Offer', 116,453,18)
        _badge(s, 186,460,C.GOLD,'!')
        draw_text(s, 'Active', 200,453,18)
        _diamond(s, 279,460,8,C.GOLD)
        draw_text(s, 'Destination', 294,453,18)
        if self.local:
            key = 'W: wild    M: market    V: vane    F: fish    P: practice    Red: sealed'
        else:
            key = 'Solid: visited      Hollow: unvisited      Ring: selected area'
        draw_text(s, key, 20,484,18,C.GREY)
        draw_panel(s, (14,526,772,39), fill=C.NEAR_BLACK)
        switch = 'World' if self.local else 'Local'
        draw_text(s, f'Left / Right  Area       Up / Down  Mission       C / Y  {switch}       G / B  Close',
                  400,546,20,C.WHITE,center=True)
