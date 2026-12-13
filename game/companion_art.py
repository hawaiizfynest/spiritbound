"""Native pixel poses shared by the game and sheet exporter.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache

import pygame

from .data import SPECIES
from .ui import _load_creature_png

INK = '#182039'
LIGHT = '#fff6ce'
FLOATING = {'bird', 'wisp', 'fish', 'serpent', 'hollow'}


def _facing(sid, back, stride):
    """Draw front and rear silhouettes at field resolution, with paired markings."""
    sp = SPECIES[sid]
    shape = sp['shape']
    body, bright, shade = sp['pal']
    s = pygame.Surface((32,32), pygame.SRCALPHA)
    lift = abs(stride) + (2 if shape in FLOATING else 0)
    x, y = 16+stride, 18-lift

    def oval(cx, cy, rx, ry, color):
        pygame.draw.ellipse(s, INK, (cx-rx, cy-ry, rx*2+1, ry*2+1))
        pygame.draw.ellipse(s, color, (cx-rx+1, cy-ry+1, rx*2-1, ry*2-1))

    def point(cx, cy, tipx, tipy, w, color):
        pts = [(cx-w,cy), (tipx,tipy), (cx+w,cy), (cx,cy+2)]
        pygame.draw.polygon(s, color, pts)
        pygame.draw.lines(s, INK, True, pts)

    for d in (-1,1):
        if shape not in FLOATING:
            oval(x+4*d, y+8-d*stride, 3, 2, shade)
        if shape in ('bird', 'fish') or sid == 'breezel':
            tip = y - (5 if shape == 'bird' else 0) - d*stride*3
            pygame.draw.polygon(s, INK, [(x+d*4,y+6),(x+d*12,y+1),(x+d*13,tip-3), (x+d*5,y-2)])
            pygame.draw.polygon(s, bright, [(x+d*5,y+4),(x+d*11,y),(x+d*12,tip-1),(x+d*5,y-1)])
            pygame.draw.line(s, body, (x+d*7,y+1), (x+d*11,tip+1))
        elif shape == 'bug':
            for dy in (-1,3,6):
                pygame.draw.line(s, INK, (x+5*d,y+dy), (x+10*d,y+dy+d*stride), 2)
            oval(x+9*d, y-1+d*stride, 3, 4, bright if sid == 'mantiscar' else body)
        elif shape == 'rock':
            oval(x+8*d,y+4+d*stride,4,4,shade)
        elif shape == 'wisp':
            point(x+d*10,y+3,x+d*12,y-3+d*stride,2,bright)
        if sid in ('cindle','pyrachs','voltkit','voltagon','kelpup','craghorn','noctisk','cinderbat'):
            point(x+5*d,y-5,x+9*d,max(1,y-14+d*stride),4,shade)
            pygame.draw.line(s, bright, (x+5*d,y-6), (x+8*d,y-11))
        if sid == 'rimehare':
            oval(x+5*d, y-9, 3, 7, bright)
            pygame.draw.line(s, shade, (x+5*d,y-13), (x+5*d,y-6))
        if sid in ('thornkin','floravine','tidewyrm','coralisk','coilume','nullith','brineback'):
            point(x+5*d,y-5,x+10*d,y-12,3,bright)
        if sid in ('plumage','galecrest','palewing','zephlit','marlance','puffcap'):
            point(x+4*d,y-3,x+d*10,y-8,4,bright)
    width = 9 if shape in ('rock','blob') else 7
    oval(x,y+3,width,7,shade)
    oval(x,y-1,width,8,body)
    # Rounded cheek highlights and species markings survive the 2x field zoom.
    pygame.draw.line(s, bright, (x-4,y-7), (x,y-7))
    pygame.draw.line(s, bright, (x-6,y-5), (x-5,y-6))
    s.fill(LIGHT, (x-3,y-7,2,1))
    for d in (-1,1):
        pygame.draw.line(s, shade, (x+d*(width-2),y-3), (x+d*(width-2),y+2))
        if sid in ('cindle', 'pyrachs', 'voltkit', 'voltagon'):
            point(x+5*d,y+6,x+10*d,y+1,2,bright)
        if sid in ('driblet', 'finnow', 'shoalfin', 'palewing'):
            s.fill(LIGHT,(x+d*(width-3),y+3,2,1))
        if sid in ('craghorn', 'tidewyrm', 'coralisk'):
            point(x+5*d,y-5,x+6*d,y-13,2,LIGHT if sid == 'craghorn' else bright)
    if sid in ('cindle','pyrachs','voltagon','tidewyrm','breezel','sprigit','voltkit','galecrest'):
        pygame.draw.polygon(s, bright, [(x-3,y-6),(x,y-4),(x+3,y-6),(x,y-2)])
    if sid in ('boulderon','pebblit','magmaw'):
        pygame.draw.lines(s,shade,False,[(x-5,y-4),(x-2,y-5),(x+2,y-4),(x+4,y-5)])
    if sid == 'coralisk':
        for d in (-1,1):
            pygame.draw.line(s, '#ff8698', (x+d*7,y-6),(x+d*10,y-10),3)
            pygame.draw.line(s, '#ffd5aa', (x+d*9,y-8),(x+d*12,y-8),2)
    if shape == 'serpent':
        oval(x+stride*2, y+8, 9, 3, body)
        pygame.draw.line(s, bright, (x-4,y+7), (x+3,y+7))
    if sid in ('sprigit','mawbug','kelpup','thornkin'):
        pygame.draw.line(s, INK,(x,y-8),(x+1,y-12),2)
        oval(x-3,y-12,4,2,bright)
        oval(x+4,y-13,4,2,body)
        s.fill('#ff8294',(x,y-12,2,2))
    elif sid == 'puffcap':
        oval(x,y-8,12,6,body)
        for dx in (-6,0,6):
            pygame.draw.circle(s, bright, (x+dx,y-8-(dx == 0)*2), 2)
    elif sid in ('driblet','finnow','marlance','shoalfin','sparrk','glimmer','magmaw','bellreign','boulderon','pebblit'):
        point(x,y-6,x+2+stride,y-13,4,bright)
    if back:
        for n in (0,3):
            pygame.draw.lines(s, shade, False, [(x-5,y-3+n),(x,y+n),(x+5,y-3+n)], 2)
        if shape == 'quad' or sid in ('cindle','voltkit','tunneler'):
            if sid in ('cindle','pyrachs'):
                tx = x+4+stride*2
                oval(tx, y+5, 4, 4, '#ef6643')
                point(tx, y+4, tx+3, y-3, 4, '#ff904a')
                s.fill('#ffdd76', (tx-1, y+4, 3, 3))
            else:
                oval(x+stride*3,y+7,4,3,bright)
        elif shape in ('bird','fish','wisp'):
            point(x,y+6,x+stride*3,y+12,4,bright)
    else:
        for d in (-1,1):
            ex = x + d*4
            s.fill(INK, (ex-1,y-2,3,4))
            s.fill(LIGHT, (ex-1,y-2,2,1))
            s.fill(bright, (ex-1,y+2,3,1))
        if shape == 'bird':
            point(x,y+1,x,y+5,2,'#ffd161')
        else:
            pygame.draw.lines(s, INK, False, [(x-1,y+2),(x,y+3),(x+1,y+2)])
        if sid in ('saltoad','tunneler','cindle','pyrachs','rimehare','voltkit'):
            s.fill(bright,(x-3,y+5,7,2))
    return s


@lru_cache(maxsize=160)
def battle_pose(sid, pose):
    """Breathe on the idle beat. Sweep wings, tails or paws on the attack beat."""
    base = _load_creature_png(sid)
    if base is None or not pose:
        return base
    w,h = base.get_size()
    out = pygame.Surface((w,h), pygame.SRCALPHA)
    shape = SPECIES[sid]['shape']
    if shape in FLOATING or sid == 'breezel':
        for x in range(w):
            distance = abs(x-w//2) if shape == 'bird' else max(0,w//2-x)
            offset = round(distance * (0.14 if pose == 1 else -0.18))
            out.blit(base,(x,offset),(x,0,1,h))
    else:
        for y in range(h):
            dx = round(max(0,h*0.65-y) * (0.04 if pose == 1 else 0.13))
            out.blit(base,(dx,y),(0,y,w,1))
        if pose == 1:
            small = pygame.transform.scale(out, (w,h-2))
            out.fill((0,0,0,0))
            out.blit(small,(0,2))
    return out


@lru_cache(maxsize=512)
def field_pose(sid, direction, pose):
    stride = (0,1,-1)[pose]
    if direction in ('up','down'):
        return _facing(sid, direction == 'up', stride)
    source = battle_pose(sid, pose)
    if source is None:
        return _facing(sid, False, stride)
    box = source.get_bounding_rect()
    scale = min(28/max(1,box.w), 25/max(1,box.h))
    image = pygame.transform.scale(source.subsurface(box), (max(1,round(box.w*scale)), max(1,round(box.h*scale))))
    floating = SPECIES[sid]['shape'] in FLOATING
    frame = pygame.Surface((32,32), pygame.SRCALPHA)
    r = image.get_rect(midbottom=(16, 29 - int(floating)*2 - abs(stride)))
    for y in range(r.h):
        dx = stride if not floating and y >= r.h*0.78 else 0
        frame.blit(image,(r.x+dx,r.y+y),(0,y,r.w,1))
    return pygame.transform.flip(frame, True, False) if direction == 'left' else frame


def draw_follower(s, sid, direction, pose, x, y, elapsed, friendship):
    pygame.draw.ellipse(s, '#354854', (x-10, y+8, 21, 6))
    floating = SPECIES[sid]['shape'] in FLOATING
    bob = (1 if int(elapsed*(4 if floating else 2)) % 2 else 0) * (2 if floating else 1)
    s.blit(field_pose(sid, direction, pose), (x-16, y-16-bob))
    if friendship >= 75:
        dx = -11 if int(elapsed*2)%2 else 11
        s.fill('#ffdc73',(x+dx-2,y-13,5,1))
        s.fill(LIGHT,(x+dx,y-15,1,5))
