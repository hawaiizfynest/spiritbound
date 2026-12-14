"""Original overworld pixel art. Architecture is composited into terrain chunks."""
from functools import lru_cache
import random

import pygame

from .config import TILE

INK = '#30283e'
CREAM = '#f2d7a8'
BRASS = '#e3ad57'
WOOD = '#754a45'
PALE_WOOD = '#c89160'

# Roof light/mid/shadow, plaster, trim, and shutter canvas.
FACADES = {
    'home': ('#df8c57', '#b75a44', '#713c46', '#e6ba83', '#784f43', '#75926a'),
    'clinic': ('#ffab87', '#d25568', '#873c5f', '#ffebc7', '#825563', '#b8425a'),
    'shop': ('#ebbc69', '#bc8253', '#805445', '#e5be8a', '#795044', '#689690'),
    'chandlery': ('#87b0ab', '#4d848d', '#315469', '#d9cfb4', '#56697a', '#dd9869'),
    'snow_lodge': ('#e4f0e9', '#8caab6', '#476475', '#dfc6a9', '#62515e', '#81a8b7'),
    'mill': ('#d9ab65', '#9a6547', '#593e43', '#e4c58b', '#704b43', '#75a77d'),
    'verdant': ('#8dc77a', '#4f8f63', '#28544e', '#d9c27f', '#705443', '#9ad17d'),
}

# Wall, floor light/mid/shadow, woodwork, and textile.
ROOMS = {
    'home': ('#d4a97b', '#b28059', '#a67352', '#875746', '#775047', '#a65366'),
    'clinic': ('#d1d8cf', '#97ada9', '#8ca39f', '#718787', '#526f78', '#548b89'),
    'shop': ('#d5b383', '#b28a63', '#a67e59', '#89614e', '#725042', '#538586'),
    'chandlery': ('#bbc9bc', '#a3a39a', '#969b96', '#777e7c', '#4c6672', '#446b82'),
    'lodge': ('#b9bfba', '#bd987b', '#a68774', '#806457', '#664c57', '#648e98'),
}


def _rect(s, color, x, y, w, h):
    s.fill(color, (x, y, w, h))


def _poly(s, color, *points):
    pygame.draw.polygon(s, color, points)


def _line(s, color, *points, width=1):
    pygame.draw.lines(s, color, False, points, width)


def _diamond(s, color, x, y, rx, ry):
    _poly(s, color, (x, y-ry), (x+rx, y), (x, y+ry), (x-rx, y))


def _window(s, x, y, w, h, shutter):
    _rect(s, INK, x-5, y+2, w+10, h-2)
    _rect(s, shutter, x-4, y+3, 3, h-4)
    _rect(s, shutter, x+w+1, y+3, 3, h-4)
    _rect(s, WOOD, x, y, w, h)
    _rect(s, '#527b92', x+2, y+2, w-4, h-4)
    _poly(s, '#7faab6', (x+2, y+2), (x+w-5, y+2), (x+2, y+h-5))
    _rect(s, CREAM, x+w//2, y+2, 1, h-4)
    _rect(s, CREAM, x+2, y+h//2, w-4, 1)
    _rect(s, INK, x-2, y+h-1, w+4, 3)
    _rect(s, CREAM, x-1, y+h-1, w+2, 1)


def _emblem(s, theme, x, y):
    if theme == 'clinic':
        _rect(s, CREAM, x-1, y-4, 3, 9)
        _rect(s, CREAM, x-4, y-1, 9, 3)
    elif theme == 'home':
        _line(s, CREAM, (x-5, y), (x, y-5), (x+5, y), width=2)
        _rect(s, CREAM, x-3, y, 7, 4)
        _rect(s, WOOD, x, y+1, 2, 3)
    elif theme == 'chandlery':
        _line(s, CREAM, (x-5, y+1), (x-3, y+4), (x+3, y+4), (x+5, y+1))
        _rect(s, CREAM, x, y-5, 1, 9)
        _rect(s, CREAM, x-2, y-3, 5, 1)
    else:
        _rect(s, CREAM, x-4, y-3, 9, 8)
        _rect(s, WOOD, x-3, y, 7, 1)
        _rect(s, CREAM, x-2, y-5, 5, 2)


@lru_cache(maxsize=12)
def facade(theme, width, door_col):
    roof_hi, roof, roof_shade, plaster, trim, shutter = FACADES[theme]
    w = width * TILE
    s = pygame.Surface((w, 3*TILE), pygame.SRCALPHA)
    dx = door_col*TILE + TILE//2
    # Entire facade sits inside its collision footprint. The doorstep is open.
    _rect(s, '#263b38', 6, 44, w-12, 49)
    _rect(s, trim, 9, 43, w-18, 48)
    _rect(s, plaster, 13, 53, w-26, 30)
    _rect(s, pygame.Color(plaster).lerp(trim, .48), 13, 53, w-26, 7)
    for x in range(30, w-26, 32):
        _rect(s, trim, x, 54, 3, 31)
        _line(s, trim, (x-10,54),(x+1,65),(x+10,54),width=2)
        _rect(s, PALE_WOOD, x, 63, 1, 17)
    for x in range(19, w-21, 15):
        _line(s, pygame.Color(plaster).lerp(trim, .25), (x, 66+x%7), (x+5, 66+x%7))
    _rect(s, trim, 11, 82, w-22, 9)
    for x in range(12, w-13, 11):
        _rect(s, pygame.Color(trim).lerp(plaster, .4), x, 83, 9, 4)
    for col in range(width):
        if col != door_col and (col in (1, width-2) or (theme == 'clinic' and col == 2)):
            _window(s, col*TILE+7, 63, 18, 15, shutter)
            wx = col*TILE+16
            _rect(s, INK, wx-11, 79, 22, 7)
            _rect(s, WOOD, wx-10, 80, 20, 5)
            _rect(s, PALE_WOOD, wx-10, 81, 20, 1)
            for i in range(-8,10,4):
                _diamond(s, '#317255', wx+i, 79, 4, 3)
                _diamond(s, '#fcefa2' if i%8 else '#ff9169', wx+i, 77+i%3, 2, 2)
    for x in (12, w-16):
        _rect(s, trim, x, 53, 4, 34)
        _rect(s, '#ffffff30', x, 58, 1, 23)
    _rect(s, INK, dx-13, 60, 26, 31)
    _rect(s, trim, dx-11, 61, 22, 29)
    _rect(s, '#432f3d', dx-8, 65, 16, 25)
    _rect(s, '#a37366', dx-7, 66, 14, 10)
    _rect(s, '#67404a', dx-7, 77, 14, 12)
    _diamond(s, INK, dx, 70, 6, 5)
    _diamond(s, '#69d7d4', dx, 70, 4, 4)
    _diamond(s, '#ffefb5', dx-1, 69, 2, 2)
    for x in (dx-5, dx, dx+4):
        _rect(s, WOOD, x, 78, 1, 10)
    _rect(s, BRASS, dx+4, 78, 2, 3)
    _rect(s, '#b69b83', dx-13, 89, 26, 4)
    _rect(s, CREAM, dx-12, 89, 24, 1)
    # Roof silhouette and staggered shingles, clipped to its profile.
    left, right = (23, w-24) if theme == 'home' else (17, w-18)
    shape = ((2, 49), (15, 21), (left, 10), (right, 10), (w-14, 23), (w-3, 48))
    r = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    _poly(r, roof, *shape)
    _poly(r, roof_hi, (15,21), (left,10), (right,10), (w-18,20), (11,31))
    _poly(r, roof_shade, (w-29,11), (right,10), (w-14,23), (w-3,48), (w-23,48))
    rng = random.Random(theme)
    for row, y in enumerate(range(17, 49, 7)):
        for x in range(3+(row%2)*7, w, 15):
            if r.get_at((x, y)).a and x+5 < w and r.get_at((x+5, y)).a:
                _line(r, roof_shade, (x, y-1), (x, y+2), (min(w-1, x+12), y+2))
                if rng.randrange(3):
                    _line(r, roof_hi, (x+2, y+3), (min(w-1, x+8), y+3))
    s.blit(r, (0, 0))
    _line(s, INK, *shape, shape[0], width=2)
    _rect(s, roof_shade, 2, 48, w-4, 6)
    _rect(s, roof_hi, 4, 48, w-8, 2)
    if theme in ('home', 'clinic'):
        x = w-44 if theme == 'home' else 29
        _rect(s, INK, x, 4, 13, 23)
        _rect(s, trim, x+2, 6, 9, 19)
        _rect(s, plaster, x+2, 12, 7, 2)
        _rect(s, plaster, x+1, 6, 12, 3)
        _rect(s, INK, x-2, 2, 17, 4)
    if theme in ('shop', 'chandlery'):
        _poly(s, INK, (dx-32,54), (dx+32,54), (dx+36,62), (dx-36,62))
        for x in range(dx-31, dx+32, 8):
            _rect(s, shutter if (x-dx+31)//8 % 2 == 0 else CREAM, x, 55, 7, 6)
    # Projecting gable with a deep fascia and a lighter inner course.
    for col, top, bottom, half in ((INK, 10, 53, 30), (roof_shade, 13, 51, 27),
                                   (roof_hi, 15, 46, 25), (trim, 20, 47, 22),
                                   (roof, 23, 46, 19)):
        _poly(s, col, (dx-half,bottom),(dx,top),(dx+half,bottom))
    _diamond(s, BRASS, dx, 16, 3, 5)
    if theme == 'snow_lodge':
        for x in range(12, w-12, 9):
            _poly(s, '#ecfffa', (x,48),(x+5,48),(x+2,54+x%7))
    badge_y = 40
    _rect(s, INK, dx-9, badge_y-7, 19, 15)
    _rect(s, shutter, dx-8, badge_y-6, 17, 13)
    _emblem(s, theme, dx, badge_y)
    return s


def _bottle(s, x, y, color):
    _rect(s, INK, x, y+2, 7, 8)
    _rect(s, color, x+1, y+3, 5, 6)
    _rect(s, BRASS, x+2, y, 3, 3)
    _rect(s, CREAM, x+2, y+5, 3, 2)


def _shelf(s, x, y, theme, seed):
    _rect(s, INK, x+2, y+1, 28, 28)
    _rect(s, PALE_WOOD, x+3, y+2, 26, 4)
    _rect(s, WOOD, x+4, y+6, 24, 20)
    rng = random.Random(seed)
    for dy in (6, 16):
        for dx in (6, 13, 20):
            color = rng.choice(('#a95a67', '#65a2a1', '#749474', '#d59668', '#8084a7'))
            if theme in ('shop', 'chandlery') and seed%2:
                _bottle(s, x+dx, y+dy, color)
            else:
                _rect(s, color, x+dx, y+dy+1, 5, 8)
                _rect(s, CREAM, x+dx+1, y+dy+3, 3, 1)
        _rect(s, PALE_WOOD, x+4, y+dy+9, 24, 2)


def _furniture(s, ch, x, y, theme, seed):
    wall, light, floor, dark, trim, textile = ROOMS[theme]
    if ch == 'h':
        _shelf(s, x, y, theme, seed)
    elif ch == 'K':
        _rect(s, INK, x, y+6, 32, 21)
        _rect(s, trim, x, y+12, 32, 14)
        _rect(s, light, x, y+7, 32, 5)
        _rect(s, CREAM, x, y+7, 32, 1)
        _rect(s, dark, x+3, y+15, 26, 8)
        _rect(s, BRASS, x+14, y+15, 4, 1)
        if seed%3 == 2:
            _rect(s, WOOD, x+6, y+2, 15, 9)
            _rect(s, CREAM, x+7, y+2, 12, 6)
            _line(s, trim, (x+9, y+4), (x+16, y+4))
    elif ch == 'b':
        _rect(s, INK, x+4, y+2, 24, 29)
        _rect(s, trim, x+5, y+3, 22, 27)
        _rect(s, '#f2e8d7', x+7, y+5, 18, 10)
        _rect(s, '#b3c1bf', x+9, y+6, 14, 6)
        _rect(s, '#fff5de', x+10, y+6, 12, 4)
        _rect(s, textile, x+6, y+14, 20, 14)
        _rect(s, CREAM, x+6, y+14, 20, 2)
        _line(s, light, (x+9,y+17), (x+9,y+25), (x+23,y+25), (x+23,y+17))
    elif ch == 'm':
        _rect(s, INK, x+1, y+3, 30, 25)
        _rect(s, '#958787', x+2, y+5, 28, 19)
        _rect(s, '#443345', x+7, y+10, 18, 14)
        _poly(s, '#e17c4e', (x+9,y+23), (x+11,y+16), (x+14,y+19), (x+18,y+12), (x+22,y+22))
        _diamond(s, BRASS, x+16, y+21, 4, 3)
        _rect(s, '#a16d59', x, y+3, 32, 4)
        _rect(s, '#b3978a', x+1, y+24, 30, 4)
    elif ch == 't':
        _rect(s, INK, x, y+7, 32, 19)
        _rect(s, WOOD, x, y+17, 32, 7)
        _rect(s, PALE_WOOD, x, y+8, 32, 10)
        _rect(s, CREAM, x, y+8, 32, 1)
        pygame.draw.ellipse(s, textile, (x+8, y+10, 13, 6))
        _rect(s, BRASS, x+13, y+11, 5, 3)
    elif ch == 'c':
        _rect(s, INK, x+8, y+5, 16, 22)
        _rect(s, PALE_WOOD, x+9, y+6, 14, 8)
        _rect(s, textile, x+9, y+14, 14, 8)
        _rect(s, floor, x+11, y+24, 10, 3)
    elif ch == 'p':
        _poly(s, INK, (x+8,y+19), (x+24,y+19), (x+21,y+29), (x+11,y+29))
        _rect(s, PALE_WOOD, x+10, y+20, 12, 6)
        _rect(s, WOOD, x+13, y+26, 7, 2)
        for dx, dy, color in ((-5, -3, '#4f866b'), (3,-8,'#5f9975'), (6,-2,'#397263'), (0,-11,'#90b886')):
            _diamond(s, color, x+16+dx, y+15+dy, 5, 5)
        _line(s, '#356451', (x+16,y+7), (x+16,y+20))


def _room(m):
    theme = m.theme
    wall, light, floor, dark, trim, textile = ROOMS[theme]
    w, h = m.w*TILE, m.h*TILE
    s = pygame.Surface((w, h))
    s.fill(floor)
    rng = random.Random(theme)
    for y in range(0, h, 8):
        shade = light if y%24 == 8 else floor
        _rect(s, shade, 0, y, w, 7)
        _rect(s, dark, 0, y+7, w, 1)
        for x in range((y//8%3)*17, w, 51):
            _rect(s, dark, x, y, 1, 7)
            gx = x+rng.randrange(5, 29)
            _rect(s, light, gx, y+2, rng.randrange(4, 14), 1)
    for y, row in enumerate(m.grid):
        for x, ch in enumerate(row):
            px, py = x*TILE, y*TILE
            if ch in 'Ww':
                if y == 0:
                    _rect(s, trim, px, py, 32, 32)
                    _rect(s, wall, px, py+5, 32, 19)
                    _rect(s, light, px, py+26, 32, 2)
                    if ch == 'w':
                        _window(s, px+7, py+5, 18, 17, textile)
                        # Daylight cast across the boards under the window.
                        light_pool = pygame.Surface((68, 63), pygame.SRCALPHA)
                        for u in (2, 14):
                            _poly(light_pool, '#ffe59934', (u,0),(u+9,0),(u+49,62),(u+38,62))
                        s.blit(light_pool, (px+4, 32))
                        for u in (1, 25):
                            _poly(s, textile, (px+u,3),(px+u+6,3),(px+u+3,17),(px+u+5,25),(px+u,25))
                            _rect(s, BRASS, px+u, 16, 5, 2)
                    elif x in (5, 7):
                        _rect(s, trim, px+8, py+8, 16, 12)
                        _emblem(s, theme, px+16, py+14)
                else:
                    _rect(s, INK, px, py, 32, 32)
                    if x in (0, m.w-1):
                        bx = px+20 if x == 0 else px
                        _rect(s, trim, bx, py, 12, 32)
                        _rect(s, light, bx+4, py, 2, 32)
                    if y == m.h-1:
                        _rect(s, trim, px, py, 32, 12)
                        _rect(s, light, px, py, 32, 2)
            elif ch == 'd' and theme == 'lodge':
                _rect(s, trim, px, py, 32, 32)
                _rect(s, INK, px+5, py+2, 22, 30)
                _rect(s, WOOD, px+7, py+4, 18, 28)
                _rect(s, BRASS, px+20, py+21, 3, 3)
            elif ch == 'e':
                _rect(s, INK, px, py+23, 32, 9)
                _rect(s, trim, px, py+21, 32, 4)
                _rect(s, textile, px+2, py+1, 28, 19)
                _poly(s, CREAM, (px+10,py+7), (px+22,py+7), (px+16,py+14))
            elif ch == 'r':
                left = 4 if m.char_at(x-1,y) != 'r' else 0
                top = 4 if m.char_at(x,y-1) != 'r' else 0
                right = 4 if m.char_at(x+1,y) != 'r' else 0
                bottom = 4 if m.char_at(x,y+1) != 'r' else 0
                _rect(s, trim, px+left, py+top, 32-left-right, 32-top-bottom)
                _rect(s, CREAM, px+left*2, py+top*2, 32-(left+right)*2, 32-(top+bottom)*2)
                _rect(s, textile, px+left*2+bool(left), py+top*2+bool(top),
                      32-(left+right)*2-bool(left)-bool(right), 32-(top+bottom)*2-bool(top)-bool(bottom))
                _diamond(s, trim, px+16, py+16, 8, 6)
                _diamond(s, CREAM, px+16, py+16, 3, 2)
                for u in (10,22):
                    for v in (10,22):
                        _diamond(s, BRASS, px+u, py+v, 1, 1)
            elif ch in 'hKbmtcp':
                _furniture(s, ch, px, py, theme, x+y*17)
    return s


def map_dressing(m):
    pieces = []
    for x, y, width, theme, door in m.buildings:
        image = facade(theme, width, door-x)
        pieces.append((image, image.get_rect(topleft=(x*TILE, y*TILE))))
    if m.theme in ROOMS:
        image = _room(m)
        pieces.append((image, image.get_rect()))
    return pieces


@lru_cache(maxsize=32)
def boardwalk(mask, seed):
    s = pygame.Surface((32, 32))
    s.fill('#517d85')
    for y in range(0, 32, 8):
        _rect(s, '#6b5351', 0, y, 32, 8)
        _rect(s, PALE_WOOD if (y//8+seed)%3 else '#b08058', 0, y, 32, 6)
        _rect(s, '#d8ad79', 0, y, 32, 1)
        _rect(s, WOOD, 3, y+3, 2, 1)
        _rect(s, WOOD, 27, y+3, 2, 1)
        _rect(s, '#9c7356', 10+y//2, y+4, 6, 1)
        _line(s, '#a56e4b', (6,y+2), (12+seed*3,y+2), (16+seed*3,y+3), (23,y+3))
        _rect(s, '#ffe0a6', 3, y+2, 1, 1)
    for i, (x, y, w, h) in enumerate(((0,0,32,4),(0,28,32,4),(0,0,4,32),(28,0,4,32))):
        if mask & (1 << i):
            _rect(s, WOOD, x, y, w, h)
            _rect(s, '#d4a476', x, y, w, 1 if i<2 else h)
            if i>=2:
                _rect(s, WOOD, x+1, y, w-1, h)
            else:
                for u in (5, 26):
                    _rect(s, INK, u-3, y-1, 6, 6)
                    _rect(s, PALE_WOOD, u-2, y, 4, 3)
                    _rect(s, CREAM, u-2, y, 3, 1)
    return s


@lru_cache(maxsize=12)
def vault_tile(kind, col, row):
    s = pygame.Surface((32, 32))
    s.fill('#353445')
    for y in (0, 16):
        offset = (y//16 + row) % 2 * 8
        for x in range(-offset, 32, 16):
            color = '#5e6372' if (x//16 + y//16 + col) % 2 else '#676d79'
            _rect(s, color, x+1, y+1, 15, 14)
            _line(s, '#8894a4', (x+2, y+1), (x+14, y+1))
            _line(s, '#424c64', (x+15, y+4), (x+15, y+14), (x+2,y+14))
            if (col + row + x//8 + y//16) % 5 == 0:
                _line(s, '#48626c', (x+4,y+1),(x+8,y+5),(x+6,y+9),(x+10,y+13))
                _rect(s, '#79a9ae', x+8,y+5,1,3)
    if kind == 'path' and col:
        _diamond(s, '#3a5d64', 16, 16, 8, 7)
        _diamond(s, '#789e9a', 16, 16, 3, 3)
    if kind == 'exit':
        for y in (8, 14, 20, 26):
            _rect(s, '#343449', 3, y, 26, 6)
            _rect(s, '#8a9397', 3, y, 26, 2)
    return s


@lru_cache(maxsize=4)
def _crystal_glow(frame):
    s = pygame.Surface((96, 96), pygame.SRCALPHA)
    for r in range(46, 5, -3):
        pygame.draw.circle(s, (53, 244, 211, (48-r)**2//22), (48, 48), r+(0,1,2,1)[frame])
    return s


def relay_inlay(s, cam_x, cam_y, lights, t):
    """Recessed brass rails with a moving pulse from each powered crystal."""
    y = 6*TILE + 22 - cam_y
    for i, lit in enumerate(lights):
        x = (4+i*4)*TILE + TILE//2 - cam_x
        if lit:
            s.blit(_crystal_glow(int(t*5)%4), (x-48, y-57))
        for direction in (-1, 1):
            if not 0 <= i + direction < len(lights):
                continue
            end = x + 2*TILE*direction
            start = min(x, end)
            _rect(s, INK, start, y-3, TILE*2, 7)
            _rect(s, '#bd905a', start, y-2, TILE*2, 5)
            _rect(s, '#287d88' if lit else '#433859', start, y-1, TILE*2, 3)
            if lit:
                _rect(s, '#77dfbe', start, y, TILE*2, 1)
                _diamond(s, '#e6ffe2', x+direction*int(t*48 % (2*TILE)), y, 4, 1)
            _diamond(s, INK, end, y, 6, 5)
            _diamond(s, BRASS, end, y, 4, 3)
            _diamond(s, '#fffbc9' if lit and lights[i+direction] else INK, end, y, 2, 2)


def stoneburst(s, x, y, t):
    """Scatter broken chips and a ring of sparks in native world pixels."""
    if t < .6:
        r = round(8 + 42*t)
        pygame.draw.ellipse(s, '#ffea9d', (x-r, y-r//2, 2*r, r), 1)
    for i, dx in enumerate((-29, -21, -15, -8, 3, 11, 19, 28)):
        u = x + round(dx*(.26+t))
        v = y + round(6 + 22*t*t - (24+i%3*12)*4*t*(1-t))
        r = round((2+i%3)*(1-t))
        if r:
            _diamond(s, INK, u, v, r+1, r+1)
            _diamond(s, '#b09a8b' if i%2 else '#ffe477', u, v-1, r, r)


@lru_cache(maxsize=4)
def trail_exit(direction):
    """A brass trail arrow between two lit wayposts, pointing out of the map."""
    s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    for x in (1, 25):
        _rect(s, INK, x, 7, 6, 20)
        _rect(s, WOOD, x+1, 8, 4, 17)
        _rect(s, PALE_WOOD, x+1, 11, 1, 13)
        _rect(s, INK, x-1, 5, 8, 9)
        _rect(s, BRASS, x, 6, 6, 6)
        _rect(s, '#fffac7', x+1, 6, 4, 4)
    for y in (12, 19):
        _line(s, INK, (9,y+5),(16,y),(23,y+5), width=5)
        _line(s, '#ffda74', (9,y+5),(16,y),(23,y+5), width=3)
        _line(s, '#fff9c9', (10,y+4),(16,y),(22,y+4))
    return pygame.transform.rotate(s, {'up': 0, 'left': 90, 'right': -90, 'down': 180}[direction])


@lru_cache(maxsize=3)
def _light_pool(radius):
    # Only lower the darkness alpha. Overlapping pools never darken each other.
    s = pygame.Surface((2*radius, 2*radius), pygame.SRCALPHA)
    s.fill((255, 255, 255, 255))
    for step in range(24, 0, -1):
        alpha = max(0, step-10) * 14
        pygame.draw.circle(s, (255, 255, 255, alpha), (radius, radius), radius*step//24)
    return s


def cave_light(world, shade, player, emberlight, lamps):
    shade.fill((10, 12, 41, 188))
    radius = 178 if emberlight else 78
    shade.blit(_light_pool(radius), (player[0]-radius, player[1]-radius), special_flags=pygame.BLEND_RGBA_MIN)
    for x, y in lamps:
        shade.blit(_light_pool(112), (x-112, y-112), special_flags=pygame.BLEND_RGBA_MIN)
    world.blit(shade, (0, 0))


def conduit(s, cam_x, cam_y, points, active):
    line = [(x*TILE+16-cam_x, y*TILE+16-cam_y) for x, y in points]
    for width, color in ((8, INK), (6, '#c47d4b'), (4, '#643b40'), (2, '#8affda' if active else '#ffd16e')):
        _line(s, color, *line, width=width)
    for x, y in line:
        _diamond(s, INK, x, y, 7, 6)
        _diamond(s, BRASS, x, y, 5, 4)
        _diamond(s, '#a4ffde' if active else INK, x, y, 3, 2)


def _bloom(s, x, y):
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 2)):
        _diamond(s, '#b75371', x+dx, y+dy, 3, 3)
        _diamond(s, '#ffb8c1', x+dx, y+dy-1, 2, 2)
    _diamond(s, '#fff0a3', x, y, 2, 2)


@lru_cache(maxsize=160)
def prop(kind, active=False, frame=0):
    s = pygame.Surface((32, 32), pygame.SRCALPHA)
    if kind in ('block','sign','tablet','seal','plate','well'):
        pygame.draw.ellipse(s, '#18224066', (2,22,29,8))
    if kind == 'block':
        _poly(s, INK, (3,12), (10,6), (24,6), (29,11), (29,24), (23,29), (5,28), (3,24))
        _poly(s, '#736e82', (5,13), (11,8), (24,8), (27,12), (22,17), (5,18))
        _poly(s, '#4e4e6d', (5,18), (22,17), (27,13), (27,23), (22,27), (5,26))
        _diamond(s, '#f4df9a' if active else '#a7b3bd', 16, 15, 5, 3)
    elif kind == 'plate':
        _diamond(s, INK, 16, 19, 14, 9)
        _diamond(s, '#79849e', 16, 18, 12, 7)
        _diamond(s, '#f3cd73' if active else '#56868c', 16, 17, 7, 4)
    elif kind == 'cache':
        _diamond(s, '#eff2d7', 17, 17, 2 + frame % 2, 4)
        _rect(s, '#a2c2bd', 10, 22, 14, 2)
    elif kind == 'fish':
        for i in range(2):
            rx = 3 + 2*frame + i*6
            pygame.draw.ellipse(s, '#a2dedb', (16-rx, 17-rx//2, rx*2, rx), 1)
        _rect(s, CREAM, 15, 16, 2, 2)
    elif kind == 'vane':
        pygame.draw.ellipse(s, '#18224066', (6,24,20,6))
        _rect(s, INK, 10, 23, 12, 5)
        _rect(s, BRASS, 11, 24, 10, 2)
        _rect(s, INK, 14, 7, 5, 17)
        _rect(s, CREAM, 15, 8, 2, 16)
        blade = '#79ffe3' if active else BRASS
        for x, y in ((10,0),(0,10),(-10,0),(0,-10)):
            if active and frame % 2:
                x, y = (x-y)*7//10, (y+x)*7//10
            _diamond(s, INK, 16+x, 12+y, 5, 4)
            _diamond(s, blade, 16+x, 12+y, 4, 3)
            _line(s, INK, (16,12), (16+x,12+y), width=2)
        _diamond(s, INK, 16, 12, 6, 6)
        _diamond(s, '#fff897' if active else '#d67d45', 16, 12, 4, 4)
        _rect(s, '#ffffff', 15, 10, 2, 2)
    elif kind == 'vines':
        pygame.draw.ellipse(s, '#13243895', (0,20,32,11))
        for points in (((3,27),(6,12),(12,5),(25,9),(30,26)), ((4,6),(24,23),(29,16)),
                       ((26,4),(6,22),(12,28),(28,24))):
            for width, color in ((7, '#193642'), (4, '#256350'), (2, '#85bf58')):
                _line(s, color, *points, width=width)
        for x, y in ((6,10),(22,6),(17,15),(26,20),(8,23),(19,26)):
            _diamond(s, '#236749', x, y, 6, 4)
            _diamond(s, '#8ddb63', x, y-1, 4, 2)
        for x, y in ((6,17), (17,6), (23,22)):
            _bloom(s, x, y+int(frame == 2))
    elif kind == 'lily':
        y = 17 + int(frame == 1)
        pygame.draw.ellipse(s, '#275174', (3,y-3,26,13))
        pygame.draw.ellipse(s, '#307a60', (4,y-5,24,12))
        pygame.draw.ellipse(s, '#8acc69', (5,y-5,22,9))
        _poly(s, '#307a60', (16,y),(26,y+3),(22,y+5))
        _bloom(s, 14, y-5)
    elif kind in ('torch', 'brazier', 'flame_shrine'):
        wide = kind != 'torch'
        w = 12 if wide else 7
        pygame.draw.ellipse(s, '#0d19369c', (4,23,25,8))
        _rect(s, INK, 11, 14, 10, 15)
        _rect(s, '#8d5846', 13, 15, 6, 12)
        _rect(s, BRASS, 13, 15, 2, 12)
        if wide:
            _rect(s, INK, 5, 22, 22, 7)
            _rect(s, '#687386', 7, 23, 18, 4)
            _rect(s, '#aec3b7', 7, 23, 18, 1)
        _poly(s, INK, (15-w,11),(17+w,11),(20,21),(12,21))
        _rect(s, '#b36342', 16-w, 12, 2*w, 4)
        _rect(s, '#ffcf75', 16-w, 12, 2*w, 1)
        _diamond(s, '#8cfbe2' if active else '#ff984c', 16, 17, 3, 2)
        if active or kind == 'flame_shrine':
            x = (16,14,17,18)[frame % 4]
            _poly(s, '#f05b37', (10,11),(11,5),(14,8),(x,0),(20,7),(22,5),(21,11))
            _poly(s, '#ffbf43', (12,11),(x,4),(20,11))
            _diamond(s, '#fffbd2', 16, 10, 2, 3)
            _diamond(s, '#ffcb7c', 8+frame, 7-frame, 1, 1)
        if kind == 'flame_shrine':
            _diamond(s, '#8cfff0', 16, 24, 5, 3)
            _diamond(s, INK, 16, 24, 2, 1)
    elif kind in ('coil', 'pump'):
        pygame.draw.ellipse(s, '#15233888', (1,21,30,10))
        _rect(s, INK, 2, 20, 28, 9)
        _rect(s, '#58717b', 4, 22, 24, 5)
        _rect(s, '#b1bcb5', 5, 22, 22, 1)
        for x in (5, 23):
            _rect(s, INK, x-2, 6, 8, 20)
            for y in range(7, 22, 4):
                _rect(s, '#ba6840', x-1, y, 6, 3)
                _rect(s, '#ffd57f', x, y, 4, 1)
        for r, color in ((11, INK), (9, BRASS), (8, '#396176'), (6, '#174558' if active else INK)):
            pygame.draw.circle(s, color, (16, 13), r)
        _poly(s, '#88fff0' if active else '#ffcf6d', (17,6),(11,14),(15,14),(14,20),(21,11),(17,11))
        for i in range(3):
            _rect(s, '#90ffe3' if active and i != frame else INK, 11+i*4, 25, 2, 2)
        if kind == 'pump':
            for x in (0, 27):
                _rect(s, '#975c49', x, 16, 5, 6)
                _rect(s, BRASS, x, 17, 5, 1)
                if active:
                    _line(s, '#91f6ff', (x+2,22),(x+2,25+frame),(x+1,27+frame))
    elif kind == 'reset':
        for r, color in ((13, INK), (11, BRASS), (9, '#385170')):
            pygame.draw.circle(s, color, (16, 16), r)
        _line(s, '#bcfff2', (10,16),(11,12),(15,10),(20,11),(22,16),(20,21),(14,22), width=2)
        _poly(s, '#bcfff2', (7,13),(10,19),(15,14))
    elif kind == 'practice':
        s.blit(prop('sign'), (0,0))
        _rect(s, INK, 6, 6, 20, 14)
        _rect(s, '#22616c', 7, 7, 18, 12)
        _rect(s, '#a0ffe0', 14, 8, 4, 10)
        _rect(s, '#a0ffe0', 11, 11, 10, 4)
    elif kind == 'lantern':
        pygame.draw.ellipse(s, '#352b4360', (5, 24, 24, 7))
        _rect(s, INK, 13, 15, 6, 13)
        _rect(s, PALE_WOOD, 14, 15, 2, 12)
        _rect(s, INK, 8, 6, 16, 13)
        _rect(s, '#e1a34b' if active else '#424558', 10, 8, 12, 9)
        _diamond(s, '#fff0b1' if active else '#58677a', 16, 12, 3, 4 if frame%2 else 3)
        _poly(s, INK, (7,7),(12,3),(20,3),(24,7))
        _rect(s, BRASS, 13, 4, 6, 1)
        if active:
            _rect(s, '#f4bc71', 6, 11, 1, 2)
            _rect(s, '#f4bc71', 24, 15, 1, 2)
    elif kind == 'seal':
        _rect(s, INK, 2, 10, 28, 17)
        _rect(s, '#71848d', 3, 11, 26, 15)
        _rect(s, '#293d52' if active else '#726076', 6, 14, 20, 9)
        _rect(s, '#a4aaa3', 2, 10, 28, 2)
        for x in (10, 16, 22):
            _diamond(s, '#ace0bd' if active else '#aa8674', x, 17, 2, 2)
        if active:
            _rect(s, '#bad4c0', 9, 22, 14, 1)
    elif kind == 'cracked':
        pygame.draw.ellipse(s, '#1d223f80', (0,20,32,11))
        _poly(s, INK, (0,17),(4,9),(11,3),(23,4),(30,13),(31,23),(24,29),(5,28),(1,24))
        _poly(s, '#595064', (2,17),(6,10),(22,6),(28,14),(29,22),(23,27),(6,26),(3,23))
        _poly(s, '#93787b', (3,16),(11,6),(21,6),(24,13),(18,18),(13,21),(4,20))
        _poly(s, '#c5a187', (4,15),(12,5),(21,6),(24,10),(14,9),(10,14))
        _line(s, '#796574', (20,24),(25,20),(27,15), width=2)
        fissure = ((18,5),(13,13),(19,13),(12,24))
        _line(s, '#723532', *fissure, width=4)
        _line(s, '#ffb544', *fissure, width=2)
        _line(s, '#fff8ba', *fissure)
        _line(s, '#ffdc7b', (17,17),(22,19),(25,18))
        _diamond(s, '#fffab9', 7, 8, 1+frame%2, 2+frame%2)
        _diamond(s, '#ffdf75', 25, 11, 2-frame%2, 3-frame%2)
    elif kind == 'arch':
        _poly(s, INK, (0,29),(0,10),(8,2),(24,2),(31,10),(31,29))
        _poly(s, '#536178', (2,27),(2,11),(9,4),(23,4),(29,11),(29,27))
        _poly(s, '#191b34', (6,27),(6,13),(12,8),(20,8),(25,13),(25,27))
        for x in (1, 25):
            for y in (12,19,26):
                _rect(s, INK, x, y, 6, 4)
                _rect(s, '#a8adad', x, y, 6, 1)
                _rect(s, '#818291', x, y+1, 5, 2)
        _line(s, '#b6bcc0', (2,10),(9,3),(23,3),(29,10))
        _diamond(s, INK, 16, 6, 6, 6)
        _diamond(s, '#71ffe1' if active else '#ec9266', 16, 6, 4, 4)
        _diamond(s, '#ffffcf', 16, 5, 1, 2)
        if active:
            for i in range(3):
                _rect(s, '#414766', 9-i, 19+i*4, 14+i*2, 4)
                _rect(s, '#78bfb6', 9-i, 19+i*4, 14+i*2, 1)
            _diamond(s, '#a3ffef', 13, 17-frame, 1, 2)
            _rect(s, '#85ccdc', 20, 13+frame, 1, 2)
        else:
            for x in (9,15,21):
                _rect(s, '#906666', x, 12, 2, 16)
            _rect(s, '#c28b70', 6, 19, 20, 2)
            _diamond(s, INK, 16, 20, 4, 5)
            _diamond(s, '#ffac65', 16, 20, 2, 3)
    elif kind == 'relay':
        pygame.draw.ellipse(s, '#1d223f88', (1,18,30,13))
        _diamond(s, INK, 16, 23, 14, 8)
        _diamond(s, '#657288', 16, 22, 12, 6)
        _diamond(s, '#243049', 16, 22, 9, 4)
        bright, mid, dark = ('#fffdd2','#6bf2cf','#1b939f') if active else ('#b5a7cd','#786e9b','#45436b')
        for x in (6, 24):
            _rect(s, BRASS, x, 20, 2, 5)
        _diamond(s, INK, 16, 12, 10, 13)
        _diamond(s, dark, 16, 12, 8, 11)
        _poly(s, mid, (9,12),(16,2),(15,12),(16,22))
        _poly(s, bright, (9,12),(16,2),(13,10))
        _line(s, mid, (16,2),(23,12),(16,21))
        _diamond(s, bright, 16, 12, 3 if active else 1, 5 if active else 2)
        if active:
            _diamond(s, bright, 5, 11-frame, 1, 2)
            _diamond(s, mid, 27, 5+frame, 1, 2)
            _line(s, mid, (9,24),(16,27),(23,24))
    elif kind == 'field_bridge':
        if active:
            _rect(s, INK, 4, 0, 24, 32)
            for y in range(0, 32, 5):
                _rect(s, '#956443', 5, y, 22, 4)
                _rect(s, '#d7a56a', 6, y, 20, 1)
            for x in (4, 25):
                _rect(s, '#e1c289', x, 0, 2, 32)
        else:
            _rect(s, '#2c6370', 0, 0, 32, 32)
            for x, y in ((8, 6), (17, 16), (6, 25)):
                _rect(s, '#589d9f', x, y, 10, 1)
    elif kind == 'mill_wheel':
        pygame.draw.circle(s, INK, (16, 15), 14, 4)
        pygame.draw.circle(s, PALE_WOOD, (16, 15), 12, 2)
        spokes = (((16, 4), (16, 26)), ((5, 15), (27, 15)))
        if active and frame % 2:
            spokes = (((8, 7), (24, 23)), ((8, 23), (24, 7)))
        for start, end in spokes:
            _line(s, WOOD, start, end, width=3)
        _diamond(s, BRASS, 16, 15, 4, 4)
        if active:
            _line(s, '#90eedb', (3, 26), (9, 28), (17, 28), (26, 30))
    elif kind == 'ring':
        pygame.draw.ellipse(s, '#1d223f88', (1, 20, 30, 10))
        _diamond(s, INK, 16, 19, 12, 7)
        _diamond(s, '#b88942', 16, 18, 10, 5)
        _diamond(s, '#f4d679' if active else '#5b6c65', 16, 17, 7, 3)
        _diamond(s, '#fff3a5' if active else '#718d78', 16, 16, 3, 2)
    elif kind == 'bell':
        pygame.draw.ellipse(s, '#1d223f88', (2, 21, 28, 9))
        _rect(s, INK, 8, 8, 16, 16)
        _rect(s, '#ae7447', 10, 9, 12, 13)
        _rect(s, '#e9c57b' if active else '#748b78', 9, 20, 14, 3)
        _rect(s, '#f7e29c' if active else '#6a7a72', 12, 4, 8, 5)
        _diamond(s, '#fff4b0' if active else '#88aa92', 16, 14, 3, 4)
        if active:
            _line(s, '#ffe49a', (5, 7), (8, 11), width=1)
            _line(s, '#ffe49a', (27, 7), (24, 11), width=1)
    elif kind == 'derby':
        _rect(s, INK, 12, 15, 8, 15)
        _rect(s, PALE_WOOD, 14, 19, 4, 10)
        _rect(s, INK, 2, 3, 28, 21)
        _rect(s, BRASS, 3, 4, 26, 18)
        _rect(s, '#235579', 5, 6, 22, 14)
        _poly(s, CREAM, (8,9),(13,12),(18,9),(22,10),(24,13),(20,16),(15,16),(13,14),(8,17))
        _rect(s, INK, 20, 11, 2, 2)
        _diamond(s, '#86f4e1', 25, 4 + frame%2, 2, 3)
    elif kind == 'sanctuary':
        _rect(s, INK, 4, 15, 24, 12)
        _rect(s, '#37637a', 6, 17, 20, 8)
        _rect(s, BRASS, 5, 23, 22, 2)
        _diamond(s, INK, 16, 11, 10, 11)
        _diamond(s, '#4df2cc', 16, 11, 8, 9)
        _diamond(s, '#187386', 16, 11, 5, 6)
        _diamond(s, CREAM, 16, 10, 2, 3 + frame % 2)
        for x in (5, 27):
            _diamond(s, BRASS, x, 9 + frame % 2, 1, 2)
    elif kind == 'tablet':
        _poly(s, INK, (6,26),(6,9),(10,5),(22,5),(26,9),(26,26))
        _rect(s, '#74808c', 8, 9, 16, 14)
        for y, width in ((12,10),(15,8),(18,11)):
            _rect(s, '#485568', 10, y, width, 1)
        _rect(s, '#a4aca9', 6, 23, 20, 2)
    elif kind == 'well':
        pygame.draw.ellipse(s, '#292e41', (1, 14, 30, 15))
        pygame.draw.ellipse(s, '#81928f', (3, 11, 26, 14))
        pygame.draw.ellipse(s, '#385e69', (6, 13, 20, 9))
        pygame.draw.ellipse(s, '#79b4af', (9-frame%2, 15, 14, 5), 1)
        _diamond(s, CREAM, 15, 16, 2, 2)
    elif kind in ('chest', 'open'):
        pygame.draw.ellipse(s, '#30283e6e', (3,22,26,8))
        _rect(s, INK, 4, 11, 24, 15)
        _rect(s, '#a3684d', 5, 15, 22, 9)
        _rect(s, PALE_WOOD, 5, 20, 22, 2)
        _poly(s, INK, (4,15),(6,8),(10,5),(23,5),(27,8),(28,15))
        _poly(s, '#bf8b60', (6,13),(8,8),(11,6),(22,6),(25,9),(26,13))
        _rect(s, '#e0ad71', 9, 8, 14, 2)
        if kind == 'open':
            _rect(s, '#432f39', 6, 12, 20, 7)
        for x in (7, 23):
            _rect(s, '#6b626c', x, 8, 2, 16)
            _rect(s, BRASS, x, 8, 1, 16)
        y = 16 if kind == 'chest' else 21
        _diamond(s, INK, 16, y, 5, 5)
        _diamond(s, BRASS, 16, y, 4, 4)
        _diamond(s, '#fff697', 16, y-1, 2, 2)
        _rect(s, WOOD, 16, y, 1, 3)
    elif kind == 'sign':
        _rect(s, INK, 13, 10, 6, 17)
        _rect(s, PALE_WOOD, 14, 10, 2, 16)
        _rect(s, INK, 4, 5, 24, 14)
        _rect(s, PALE_WOOD, 5, 6, 22, 10)
        _rect(s, CREAM, 6, 6, 20, 1)
        for x in (6, 24):
            _rect(s, WOOD, x, 7, 2, 9)
            _rect(s, BRASS, x, 8, 2, 2)
        for w, y in ((13,9), (10,12)):
            _rect(s, WOOD, 9, y, w, 1)
    return s
