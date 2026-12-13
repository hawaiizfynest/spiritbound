"""Original 32 px overworld tiles, canopy sprites and shoreline animation.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache
from random import Random

import pygame

from .world_art import _rect, _poly, _line, _diamond, boardwalk, vault_tile

# Ground, fleck, blade shade, blade, blade tip, canopy outline and trunk shade.
GREENS = {
    'vale': ('#658550','#708e54','#4e744a','#729c59','#91b464','#293f35','#415333'),
    'route': ('#527c54','#5c8756','#40694d','#648f54','#87ab62','#233e36','#365442'),
    'grove': ('#475e4e','#516b52','#354c43','#5a7c56','#77935d','#263438','#33443d'),
    'spring': ('#454756','#535364','#383a4c','#626776','#86818b','#2c2e41','#3d3e51'),
    'coast': ('#697f55','#748858','#536d4e','#849856','#a3aa67','#344c3e','#455844'),
    'vault': ('#474654','#515160','#3b3b4b','#617575','#86a29a','#252838','#383b50'),
    'snow': ('#c4d9dc','#deebea','#7fa1ac','#8db2b9','#eef4e8','#384f64','#90adb8'),
}

EDGES = ((0,-1), (0,1), (-1,0), (1,0))


def _canvas(color):
    s = pygame.Surface((32,32))
    s.fill(color)
    return s


def _blade(s, x, y, height, lean, shade, leaf, tip):
    _poly(s, shade, (x-2,y), (x-3,y-height//2), (x+lean,y-height),
          (x+lean+2,y-height+3), (x+3,y-1))
    _line(s, leaf, (x+lean,y-height+1), (x,y-2))
    if height > 7:
        _line(s, tip, (x+lean,y-height+1), (x+lean,y-height+3))


def _stone(s, x, y, width, height, colors):
    ink, side, face, light = colors
    _poly(s, ink, (x,y+height//2),(x+width//5,y+1),(x+width*2//3,y),
          (x+width-3,y+height//4),(x+width,y+height-3),(x+width*3//4,y+height),
          (x+width//5,y+height),(x,y+height-3))
    _poly(s, side, (x+1,y+height//2),(x+width//5,y+2),(x+width*2//3,y+1),
          (x+width-4,y+height//4+1),(x+width-1,y+height-4),(x+width*3//4,y+height-1),
          (x+width//4,y+height-1),(x+1,y+height-4))
    _poly(s, face, (x+2,y+height//2),(x+width//5+1,y+2),(x+width*2//3,y+1),
          (x+width-5,y+height//4+1),(x+width*2//3,y+height*2//3),(x+width//4,y+height*3//4))
    _line(s, light, (x+width//5+1,y+4),(x+width//3,y+2),(x+width//2,y+2))


@lru_cache(maxsize=48)
def canopy(biome, seed):
    """Tall tree art. Its trunk stays in the tile, while its crown overlaps the row behind it."""
    s = pygame.Surface((38,45), pygame.SRCALPHA)
    outline = GREENS[biome][5]
    rng = Random(f'{biome}:tree:{seed}')
    x = 18 + seed % 3 - 1
    _poly(s, outline, (x-8,42),(x-4,36),(x-3,18),(x+5,18),(x+6,36),(x+10,41),(x+4,43),(x,41),(x-5,44))
    _poly(s, '#90674c', (x-4,40),(x-2,31),(x-1,19),(x+4,20),(x+4,36),(x+7,40),(x+2,39),(x-1,42))
    _line(s, '#c39468', (x-1,39),(x+1,35),(x+1,26))
    if biome in ('route', 'grove', 'snow'):
        low, mid, high = {'route': ('#2e5a49','#41795b','#68a16e'),
                          'grove': ('#303f40','#3b5d51','#5e7e63'),
                          'snow': ('#3a636e','#81a9af','#e3efea')}[biome]
        shape = ((x,0),(x+6,10),(x+11,13),(x+8,15),(x+14,22),(x+12,24),
                 (x+18,31),(x+13,35),(x+6,34),(x+2,38),(x-6,36),(x-11,37),
                 (x-17,33),(x-12,25),(x-15,24),(x-9,16),(x-11,14),(x-6,10))
        _poly(s, outline, *shape)
        _poly(s, low, *((x+(px-x)*0.91, 2+py*0.91) for px,py in shape))
        for y, w in ((30,14),(22,11),(14,8),(7,4)):
            _poly(s, mid, (x-w,y),(x-4,y-6),(x-1,y-9),(x+w-1,y-1),(x+2,y+1),(x-4,y+5))
            _line(s, high, (x-w+2,y),(x-5,y-3),(x-2,y-6),(x+1,y-4))
            _line(s, low, (x-w+4,y+2),(x-6,y+2),(x-1,y))
    else:
        low, mid, high = ('#3e6843','#609453','#8db75f') if biome == 'vale' else ('#3a654b','#5c8b54','#8eab65')
        shape = ((x-15,30),(x-18,23),(x-15,15),(x-12,14),(x-12,9),(x-7,4),
                 (x-2,5),(x+1,1+seed%3),(x+8,4),(x+11,9),(x+16,13),(x+18,20),
                 (x+17,27),(x+12,33),(x+5,36),(x-1,34),(x-7,37),(x-13,35))
        _poly(s, outline, *shape)
        _poly(s, low, *((x+(px-x)*0.91, 2+py*0.89) for px,py in shape))
        for px,py,w,h in ((x-13,14,17,17),(x-7,7,22,18),(x-4,18,21,13),(x-7,7,13,14)):
            _poly(s, mid, (px,py+h//2),(px+3,py+2),(px+w//2,py),(px+w-4,py+2),
                  (px+w,py+h//2),(px+w-4,py+h-4),(px+w//2,py+h),(px+3,py+h-2))
            _line(s, high, (px+2,py+h//2),(px+5,py+3),(px+w//2,py+2),(px+w//2+3,py+3),width=2)
        for _ in range(7):
            px, py = rng.randrange(x-10,x+12), rng.randrange(10,29)
            if s.get_at((px,py)) == pygame.Color(mid):
                _rect(s, high, px,py, rng.choice((2,3)),1)
        if seed % 7 == 1 and biome == 'vale':
            for px,py in ((x-8,24),(x+2,29),(x+9,19)):
                _rect(s,'#b56c50',px,py,2,2)
    return s


@lru_cache(maxsize=160)
def ground(kind, biome, seed):
    fresh, fleck, shade, leaf, tip, _, tree_shade = GREENS[biome]
    rng = Random(f'{biome}:{kind}:{seed}')
    s = _canvas(fresh)
    for _ in range(8):
        x,y = rng.randrange(1,29),rng.randrange(1,30)
        _rect(s, fleck if rng.randrange(3) else shade, x,y, rng.choice((1,2,3)),1)
    if kind == 'tree':
        _poly(s, tree_shade, (0,19),(9,15),(26,15),(31,18),(31,27),(22,31),(5,31),(0,27))
        _line(s, shade, (2,29),(9,30),(14,28))
    elif kind in ('grass','grass2') and (kind == 'grass2' or seed % 4 != 0):
        x,y = rng.randrange(6,25),rng.randrange(11,26)
        _blade(s,x,y,4,-3,shade,leaf,tip)
        _blade(s,x+2,y,5,2,shade,leaf,tip)
        if kind == 'grass2':
            for dx,dy in ((-4,5),(7,-6)):
                _blade(s,x+dx,y+dy,4,2,shade,leaf,tip)
    elif kind == 'flower':
        petal, bright = (('#d6988e','#ffccae'),('#d5b36e','#ffdd94'),('#bc98be','#e9c1e4'))[seed%3]
        for x,y in ((9,20),(16,12),(24,19)):
            x += rng.randrange(-2,3)
            _line(s,shade,(x,y+6),(x,y),width=2)
            _poly(s,leaf,(x,y+6),(x-5,y+3),(x-2,y+3),(x,y+5),(x+3,y+2),(x+4,y+4))
            _diamond(s,petal,x,y,4,4)
            _diamond(s,bright,x-1,y-1,2,2)
            _rect(s,'#e5ae69',x,y,2,2)
    elif kind == 'tall':
        for x,y in ((6,15),(15,12),(24,15),(10,27),(22,28)):
            x += rng.randrange(-2,3)
            for dx,lean in ((-3,-3),(0,1),(3,3)):
                _blade(s,x+dx,y,rng.randrange(7,15),lean,shade,leaf,tip)
            _line(s,tree_shade,(x-3,y+1),(x+3,y+1))
    elif kind == 'rock':
        colors = ('#343c42','#66646b','#8a8980','#aeb39a') if biome != 'spring' else ('#302e45','#5a566b','#77778e','#a2a4b9')
        x, y, width, height = ((3,9,25,20), (4,4,24,24), (2,12,26,17), (5,7,22,23))[seed % 4]
        _stone(s, x, y, width, height, colors)
        if seed % 3:
            _line(s, colors[0], (x+14,y+8),(x+11,y+12),(x+15,y+15),(x+14,y+height-3))
        _line(s, leaf if biome != 'spring' else '#66617b', (x+3,y+height-5),(x+7,y+height-3),(x+12,y+height-4))
    return s


def _edge(s, image, i):
    width = image.get_height()
    s.blit(pygame.transform.rotate(image, (0,180,90,-90)[i]),
           ((0,0),(0,32-width),(0,0),(32-width,0))[i])


@lru_cache(maxsize=192)
def path(biome, seed, edge_mask):
    colors = {'vale': ('#bfa271','#a88a62','#d0b887','#c8a875'),
              'route': ('#b49b71','#947955','#c8b487','#bc9f73'),
              'grove': ('#877d68','#686555','#a59879','#90886f'),
              'spring': ('#818397','#64657d','#a8a4b2','#8d8c9f'),
              'coast': ('#c3a875','#a78d67','#ddc294','#cfb286'),
              'snow': ('#aabfc4','#92a8af','#e3edf0','#b6cdd0')}
    base, shade, light, mid = colors[biome]
    s = _canvas(base)
    rng = Random(f'{biome}:path:{seed}')
    for _ in range(19):
        x,y = rng.randrange(31),rng.randrange(31)
        _rect(s,rng.choice((shade,mid,light)),x,y,rng.choice((1,1,2)),1)
    if biome in ('vale','spring'):
        for x,y in ((5,8),(18,19),(9,26)):
            if rng.randrange(4):
                x += rng.randrange(-3,4)
                _poly(s,shade,(x,y),(x+8,y-1),(x+10,y+3),(x+7,y+6),(x+1,y+5))
                _poly(s,mid,(x+1,y),(x+7,y-1),(x+9,y+2),(x+7,y+4),(x+1,y+4))
                _line(s,light,(x+2,y),(x+7,y-1))
    for i in range(4):
        if edge_mask & (1 << i):
            rim = pygame.Surface((32,6), pygame.SRCALPHA)
            rim.fill(GREENS[biome][0],(0,0,32,1))
            for x in range(0,32,2):
                n = (x//2+seed*3) % 8
                if n in (1,2,3,6):
                    _rect(rim, GREENS[biome][0], x,1,2,1+(n==2))
                _rect(rim,shade,x,2+int(n in (1,2,3,6))+int(n==2),2,1)
                if n in (1,4,7):
                    _rect(rim,light,x,5,2,1)
            _edge(s,rim,i)
    return s


@lru_cache(maxsize=80)
def beach(kind, seed):
    wet = kind == 'wetsand'
    base, shade, hi = ('#b59b75','#ab9070','#c2a983') if wet else ('#d5bc87','#bf9f73','#e6d098')
    s = _canvas(base)
    rng = Random(f'beach:{seed}')
    for i in range(14):
        x,y = rng.randrange(1,29),rng.randrange(1,31)
        _rect(s, hi if i%2 else shade, x,y, 1+int(i%4 == 0),1)
    for _ in range(3 if wet else 2):
        x,y = rng.randrange(1,20),rng.randrange(2,27)
        _line(s, shade, (x,y+2),(x+4,y+1),(x+9,y+1),(x+11,y+2))
        _line(s, hi, (x+1,y+3),(x+6,y+2),(x+9,y+2))
    if kind == 'palm':
        _poly(s,'#b49a73',(2,28),(7,24),(24,23),(30,27),(26,31),(9,31))
        _poly(s,'#674f4b',(11,29),(12,23),(15,16),(18,9),(22,10),(18,18),(17,26),(18,30))
        _line(s,'#d49c63',(14,28),(15,21),(19,12),width=2)
        for dx,dy in ((4,8),(9,2),(20,1),(29,7),(29,16),(19,19),(7,16)):
            _poly(s,'#375747',(18,7),(dx+int(dx<15)*5,dy-3),(dx,dy),(dx+int(dx<15)*3,dy+2),(19,13))
            _line(s,'#87a55f',(18,9),(dx,dy))
        _rect(s,'#a57554',17,10,3,3)
    elif kind == 'beachrock':
        _stone(s,3,9,26,18,('#60535a','#928078','#b3a08c','#dbb79d'))
        _line(s,'#72656a',(15,16),(12,20),(13,25))
        _rect(s,'#ead4ab',23,24,3,1)
    elif kind == 'shell':
        _poly(s,'#a97c6c',(8,22),(11,17),(16,15),(21,18),(22,22),(16,24))
        _poly(s,'#e7baba',(9,21),(12,17),(16,16),(20,18),(21,21),(16,23))
        for x,y in ((12,18),(16,17),(19,19)):
            _line(s,'#f4d7b8',(x,y),(16,22))
    elif kind == 'tall':  # tracks rather than tall grass on coastal maps
        for x,y in ((6,10),(22,13),(13,24),(26,27)):
            _line(s,'#9f8064',(x-3,y-2),(x,y),(x+3,y-2))
            _rect(s,'#9f8064',x,y,2,2)
            _line(s,hi,(x-2,y+1),(x+1,y+3),(x+4,y+1))
    return s


@lru_cache(maxsize=120)
def ruins(kind, biome, seed, border=0):
    s = _canvas('#4b4d5e' if biome == 'spring' else '#4a4857')
    rng = Random(f'{biome}:{kind}:{seed}')
    if kind in ('void','cfloor','cwall','stalag','crystal','lava'):
        for _ in range(10 if kind == 'void' else 20):
            x,y = rng.randrange(1,30), rng.randrange(1,31)
            _rect(s, rng.choice(('#414253','#525463','#5a5968')), x,y, rng.randrange(1,3),1)
    if kind == 'void':
        return s
    if kind == 'floor':
        mortar, faces, highlight = (('#676978', ('#838493','#7c7e8e','#85858f'), '#9696a3')
                                     if biome == 'spring' else
                                     ('#585b58', ('#74766a','#6c7066','#79796e'), '#86877a'))
        s.fill(mortar)
        for y in (0, 16):
            offset = rng.choice((0, 0, 7, 10))
            for x in range(-offset, 32, 16):
                color = rng.choice(faces)
                _poly(s,color,(x,y+3),(x+3,y+1),(x+13,y+1),(x+15,y+4),
                      (x+14,y+13),(x+11,y+15),(x+2,y+14),(x,y+12))
                _line(s,highlight,(x+3,y+2),(x+10,y+2))
                if rng.randrange(4) == 0:
                    _line(s,mortar,(x+6,y+7),(x+8,y+9),(x+7,y+12))
                if biome == 'grove' and rng.randrange(4) == 0:
                    _line(s,'#75805e',(x+2,y+14),(x+6,y+13),(x+9,y+13))
        if biome == 'spring' and (seed in (2, 7) or border):
            _diamond(s,'#666d81',16,16,7,6)
            _diamond(s,'#9cacae',16,16,3,3)
    elif kind in ('wall','door','gate','cwall'):
        s.fill('#363647')
        for y in (0,9,18):
            for x in range(-7 if y==9 else 0,32,12):
                _poly(s,'#5d5c6d',(x+1,y+3),(x+3,y),(x+10,y),(x+12,y+7),(x+1,y+8))
                _line(s,'#777b89',(x+3,y+1),(x+9,y+1))
        if border & 2:
            _rect(s,'#2c3542',0,26,32,6)
            _rect(s,'#52566a',0,26,32,2)
        if kind == 'gate':
            _rect(s,'#2c3346',0,7,32,24)
            for x in (2,10,18,26):
                _rect(s,'#6c777a',x,8,3,23)
                _rect(s,'#969890',x,8,1,20)
            _rect(s,'#7a7267',0,15,32,3)
            _diamond(s,'#a3cab4',16,19,4,5)
    elif kind in ('stalag','crystal','tall'):
        points = ((8,24,10),(16,26,22),(23,28,14)) if kind!='tall' else ((8,20,5),(16,27,7),(24,12,5))
        side, face, glow = ('#3e777c','#72b8ac','#bcf1cf') if kind != 'stalag' else ('#55536c','#7d7e90','#a1a2b0')
        for x,y,h in points:
            _poly(s,'#2d3444',(x-5,y),(x-4,y-h//2),(x,y-h),(x+4,y-h//2),(x+4,y))
            _poly(s,side,(x-4,y-1),(x-3,y-h//2),(x,y-h+1),(x+3,y-h//2),(x+3,y-1))
            _poly(s,face,(x-3,y-1),(x-2,y-h//2),(x,y-h+1),(x+1,y-1))
            _rect(s,glow,x,y-h+2,1,max(1,h//3))
    elif kind == 'lava':
        s.fill('#8e483c')
        for x,y in ((2,4),(15,15),(5,24)):
            _line(s,'#e58b53',(x,y),(x+5,y+2),(x+10,y-1),width=2)
            _line(s,'#ffc07a',(x+2,y),(x+5,y+1),(x+7,y))
    return s


@lru_cache(maxsize=192)
def water(kind, mask, variant):
    palettes = {'water': ('#386d80','#488e92','#74a9a3','#a2c6b3','#7d9783'),
                'sea': ('#366e87','#4d97a2','#7bb6bd','#b3d5c4','#a98e70'),
                'spring': ('#345c73','#487a90','#729daf','#c1e4db','#828494')}
    base, mid, foam, light, bank = palettes[kind]
    frames = []
    for frame in range(4):
        s = _canvas(base)
        for i, (x,y,w) in enumerate(((2,8,12),(18,5,8),(12,20,13),(1,28,8))):
            if (i+variant)%4 == 3:
                continue
            dx = (frame+variant+i)%4
            dy = (variant*3 + 2*i)%7-2
            _line(s,mid,(x+dx,y+dy),(min(31,x+dx+w),y+dy))
            _line(s,mid,(x+dx+1,y+dy+1),(min(31,x+dx+w-3),y+dy+1))
            if (frame+i+variant)%4 == 0:
                _rect(s,foam,x+dx+2,y+dy,4,1)
        for i in range(4):
            if not mask & (1 << i):
                continue
            edge = pygame.Surface((32,8),pygame.SRCALPHA)
            _rect(edge,bank,0,0,32,2)
            _rect(edge,mid,0,2,32,3)
            for x in range(0,32,4):
                n = (x//4 + frame//2 + i) % 4
                _rect(edge,foam,x,3+n//2,4,1)
                if n in (0,1):
                    _rect(edge,light,x+1,3+n//2,2,1)
                if kind=='spring' and x%12==0:
                    _rect(edge,light,x,0,6,1)
            _edge(s,edge,i)
        if kind == 'spring' and not mask and variant == 1:
            for i in range(2):
                r = (frame*2 + i*6)%12 + 3
                pygame.draw.ellipse(s,foam if i else mid,(16-r,17-r//2,2*r,r),1)
            _diamond(s,light,16,17,2,2)
        frames.append(s)
    return tuple(frames)


# Coordinate-based variants prevent repeating diagonal rows and are stable across runs.
def variant_at(x, y):
    key = (x * 0x9E3779B1 + y * 0x85EBCA77) & 0xFFFFFFFF
    key = ((key ^ (key >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
    return (key ^ (key >> 16)) % 12


def static_tile(kind, biome, seed, edge_mask=0):
    if biome == 'snow' and kind == 'water':
        s = _canvas('#82b4c6')
        for dy in (6, 15, 24):
            x = (dy + seed * 5) % 17
            _line(s, '#afd1dc', (x, dy + 3), (x + 8, dy), (x + 15, dy + 1))
        return s
    if kind in ('ifloor', 'exit') and biome == 'snow':
        return boardwalk(0, seed % 2)
    if biome == 'snow' and kind in ('counter', 'shelf'):
        s = boardwalk(0, seed % 2).copy()
        _rect(s, '#49323f', 1, 5, 30, 25)
        _rect(s, '#976b58', 3, 5, 26, 12)
        _rect(s, '#d4ad82', 4, 6, 24, 2)
        return s
    if kind in ('sand','wetsand','shell','palm','beachrock') or (kind == 'tall' and biome == 'coast'):
        return beach(kind,seed)
    if kind == 'dock':
        return boardwalk(edge_mask,seed%2)
    if biome == 'vault' and kind in ('floor','path','exit','cfloor'):
        return vault_tile(kind, seed%2, seed//2%2)
    if kind == 'path':
        if biome == 'spring':
            return ruins('floor',biome,seed,border=1)
        return path(biome,seed,edge_mask)
    if kind in ('floor','wall','door','gate','void','cfloor','cwall','crystal','stalag','lava') or (kind == 'tall' and biome == 'vault'):
        return ruins(kind,biome,seed,edge_mask)
    return ground(kind,biome,seed)
