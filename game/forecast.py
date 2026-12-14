"""Local skies follow the save's four-minute clock, never the PC clock.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache
from math import ceil

import pygame

from . import config as C
from .core import State, draw_bar, draw_panel, draw_text
from .data import WEATHER

# End time and condition. The adjacent coastal maps share one weather front.
COAST = ((40, None), (80, 'sun'), (140, 'rain'), (180, 'storm'), (240, 'rain'))
VALLEY = ((55, None), (100, 'sun'), (135, 'rain'), (200, None), (240, 'rain'))
SKIES = {'saltwind': COAST, 'breakwater': COAST, 'vale': VALLEY, 'whisper': VALLEY}
DERBY_GOAL = 2


def outlook(area, clock):
    """Return current condition, next condition and seconds left in this phase."""
    schedule = SKIES.get(area)
    if not schedule:
        return None, None, 0
    clock %= 240
    for i, (end, sky) in enumerate(schedule):
        if clock < end:
            return sky, schedule[(i+1) % len(schedule)][1], ceil(end-clock)


def name(sky):
    return WEATHER[sky]['name'] if sky else 'Clear'


def next_phase(area, clock, wanted):
    """Beginning of the next matching phase, including wraparound at dawn."""
    start = 0
    starts = []
    for end, sky in SKIES[area]:
        if sky == wanted:
            starts.append(start)
        start = end
    return next((tick for tick in starts if tick > clock % 240), starts[0])


def next_rain(clock):
    start = 0
    for end, sky in COAST:
        if sky == 'rain' and clock < end:
            return max(clock, start)
        start = end
    return 0


def derby_result(save, outcome):
    """Called only for a rainy pier cast. Never score a knockout or escape."""
    if outcome != 'caught':
        return []
    save.derby_count += 1
    if save.derby_count % DERBY_GOAL:
        return ['Rainbell Derby: one of two bonds! Your stamp stays valid through clear weather.']
    save.inventory.add('prime_crystal')
    save.inventory.add('trail_treat', 2)
    lines = [f'Rainbell Derby round {save.derby_count // DERBY_GOAL} complete!',
             'You earned a Prime Card and two Trail Treats. The next round is open.']
    if save.derby_count == DERBY_GOAL:
        save.set_flag('rainbell_won')
        lines.append('Rainbell coat unlocked! Find it in Pause > Wardrobe.')
    return lines


@lru_cache(maxsize=8)
def _tint(size, sky):
    layer = pygame.Surface(size, pygame.SRCALPHA)
    layer.fill({'rain': (25, 57, 109, 43), 'storm': (35, 31, 89, 65),
                'sun': (250, 191, 84, 25)}[sky])
    return layer


def draw_sky(s, sky, t, cam_x, cam_y):
    if not sky:
        return
    w, h = s.get_size()
    s.blit(_tint((w,h), sky), (0,0))
    if sky == 'sun':
        for i in range(18):
            x = (i*73 + int(t*5) - cam_x) % w
            y = (i*i*19 - int(t*9) - cam_y) % h
            if (i+int(t*4)) % 5 < 3:
                s.fill('#ffed9c', (x,y,2,1))
        return
    gale = sky == 'storm'
    for i in range(86 if gale else 62):
        x = (i*79 - int(t*(121 if gale else 43)) - cam_x) % w
        y = (i*i*31 + int(t*(154+i%8*12)) - cam_y) % h
        col = '#b1d2ee' if i%3 else '#86afcb'
        length = 3+i%4
        pygame.draw.line(s, col, (x,y), (x-(length if gale else 1), y+length))
    for i in range(19):
        phase = (i + int(t*10)) % 8
        if phase < 3:
            x, y = (i*41-cam_x) % w, (i*67-cam_y) % h
            pygame.draw.ellipse(s, '#bbd9e0', (x-phase,y,3+2*phase,2+phase),1)


def symbol(s, sky, x, y):
    if sky in (None, 'sun'):
        pygame.draw.circle(s, C.GOLD, (x,y-4), 10)
        pygame.draw.circle(s, C.WHITE, (x-3,y-7), 4)
    if sky != 'sun':
        cloud = C.BORDER if sky == 'storm' else C.GREY
        for dx,dy,r in ((-9,0,7),(0,-5,9),(10,0,6)):
            pygame.draw.circle(s,cloud,(x+dx,y+dy),r)
        s.fill(cloud, (x-10,y,22,6))
    if sky == 'rain':
        for dx in (-9,0,9):
            pygame.draw.line(s, C.BLUE, (x+dx,y+9), (x+dx-3,y+15), 2)
    if sky == 'storm':
        pygame.draw.polygon(s,C.GOLD,[(x,y+2),(x-6,y+11),(x,y+11),(x-3,y+19),(x+7,y+7),(x+2,y+7)])


class PierBoard(State):
    opaque = False

    def __init__(self, app, refresh):
        super().__init__(app)
        self.refresh = refresh
        self.dim = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
        self.dim.fill(C.BLACK)
        self.dim.set_alpha(148)

    def update(self, inp, dt):
        if inp.pressed('cancel'):
            self.app.pop()
        elif inp.pressed('confirm'):
            save = self.app.save
            save.world_clock = next_rain(save.world_clock)
            self.refresh()
            self.app.pop()

    def draw(self, s):
        save = self.app.save
        sky, after, seconds = outlook('saltwind', save.world_clock)
        s.blit(self.dim, (0,0))
        draw_panel(s, (79,63,642,441), C.NEAR_BLACK, C.GOLD)
        draw_text(s, 'RAINBELL DERBY', 112, 93, 32, C.GOLD, bold=True)
        draw_text(s, 'SALTWIND PIER', 685, 99, 18, C.ACCENT, right=True)
        draw_panel(s, (111,142,578,78), C.PANEL, C.BORDER, width=1)
        symbol(s,sky,148,183)
        draw_text(s, name(sky),180,171,23,C.WHITE,bold=True)
        symbol(s,after,413,183)
        draw_text(s, f'{name(after)} in {seconds}s',447,173,21,C.GREY)
        draw_text(s, 'Bond two Aethers at the end of this pier during Rain.', 113,247,22,C.WHITE)
        draw_text(s, 'Keep your stamps between showers. Gale Storms do not count.', 113,276,19,C.GREY)
        prize = '1 Prime Card and 2 Trail Treats'
        if not save.has_flag('rainbell_won'):
            prize += '   +   Rainbell coat'
        draw_text(s, 'Prize: ' + prize, 113,315,21,C.GOLD)
        count = save.derby_count % DERBY_GOAL
        draw_text(s, f'Stamps   {count} / {DERBY_GOAL}',113,358,20,C.ACCENT)
        draw_text(s, f'Rounds won   {save.derby_count // DERBY_GOAL}',685,358,20,C.ACCENT,right=True)
        draw_bar(s,113,384,572,10,count/DERBY_GOAL,C.ACCENT)
        hint = 'Speak to Tavi for a fishing line.' if 'tavi_shoalfin' not in save.quests else 'Face the rings at the east end of the pier to cast.'
        draw_text(s, hint,400,423,19,C.WHITE,center=True)
        action = 'Return to pier' if sky == 'rain' else 'Wait for rain'
        draw_text(s, f'Z / A   {action}           X / B   Leave',400,466,22,C.ACCENT,center=True)
