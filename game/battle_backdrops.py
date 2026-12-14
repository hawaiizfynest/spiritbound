"""Pixel-art arena backdrops for the overworld biomes.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache
from random import Random

import pygame

from .config import VIEW_W_PX, VIEW_H_PX

# Sky, haze, near ridge, field, ground details, platform edge, top, highlight.
_PALETTES = {
    "vale": ("#435b73", "#b4b29a", "#596e61", "#455d52", "#607464", "#263f36", "#526d4e", "#7d9463"),
    "route": ("#374e66", "#92a9a0", "#4b6763", "#3d5950", "#53746b", "#233d37", "#4e6952", "#78956a"),
    "grove": ("#464657", "#9c9392", "#5f6862", "#414e4f", "#596562", "#293b3e", "#626b5e", "#828b70"),
    "spring": ("#3a425d", "#919baa", "#535e76", "#444e65", "#626d80", "#2c354b", "#666e86", "#a4abac"),
    "coast": ("#425e76", "#bcbaa3", "#5b8c91", "#b19675", "#d0b58b", "#584f4b", "#a78c6b", "#cfb48c"),
    "snow": ("#60758c", "#e2edf0", "#829ca7", "#b3c9ce", "#d6e5e3", "#526e7f", "#a4c0c6", "#eef5ed"),
    "vault": ("#202637", "#414a60", "#414053", "#3b3d51", "#5a5b6c", "#262b3d", "#5f697b", "#899ba1"),
    "sanctuary": ("#203b42", "#658d82", "#396357", "#31554c", "#5d8874", "#203b38", "#4d765e", "#91c18a"),
}


def _ridge(surface, color, chain):
    pygame.draw.polygon(surface, color, [(0, 185), *chain, (VIEW_W_PX, 185)])


def _trees(surface, rng, x0, x1, color, baseline, pine):
    for x in range(x0, x1, 13):
        y = baseline + rng.randrange(-5, 6)
        h = rng.randrange(15, 27)
        if pine:
            pygame.draw.polygon(surface, color, [(x-8, y), (x-5, y-8), (x-7, y-8),
                                                 (x, y-h), (x+7, y-8), (x+5, y-8), (x+9, y)])
        else:
            pygame.draw.rect(surface, color, (x-2, y-h//2, 5, h//2))
            pygame.draw.polygon(surface, color, [(x-10, y-6), (x-10, y-h+6), (x-6, y-h+2),
                                                 (x+3, y-h), (x+8, y-h+5), (x+10, y-9), (x+5, y-6)])


@lru_cache(maxsize=len(_PALETTES))
def backdrop(biome):
    sky, haze, ridge, field, textures, _, _, _ = _PALETTES[biome]
    width, height = VIEW_W_PX, VIEW_H_PX
    image = pygame.Surface((width, height))
    rng = Random(biome)
    top, bottom = pygame.Color(sky), pygame.Color(haze)
    for y in range(163):
        color = top.lerp(bottom, (y // 8 * 8) / 162)
        image.fill(color, (0, y, width, 1))
    # Stars and mineral dust at night, stepped banks of clouds by day.
    if biome in ('spring', 'vault', 'grove'):
        for i in range(80):
            x, y = rng.randrange(width), rng.randrange(104)
            image.fill('#99c6d1', (x,y,1,1))
            if i % 11 == 1:
                image.fill('#d6fbed', (x-1,y,3,1))
                image.fill('#d6fbed', (x,y-1,1,3))
        if biome == 'spring':
            for r, color in ((34,'#7387ac'),(26,'#88aacc'),(21,'#dfefdc')):
                pygame.draw.circle(image, color, (308,48), r)
            pygame.draw.circle(image, '#88aacc', (315,42), 18)
    else:
        for x, y in ((-10,51),(54,23),(141,62),(230,32),(305,69),(352,16)):
            for i in range(4):
                h = rng.randrange(4,14)
                u = x+i*14
                pygame.draw.polygon(image, bottom, [(u-5,y),(u+3,y-h),(u+13,y-h),
                                    (u+25,y),(u+4,y)])
                image.fill(bottom, (u-10,y+3,24,1))
    if biome == "vault":
        pygame.draw.polygon(image, "#303648", [(0,65),(31,73),(64,48),(86,62),(110,49),(139,65),
                                                (181,46),(225,65),(273,56),(318,69),(353,45),(400,65),
                                                (400,160),(0,160)])
        for x, y, h in ((12,138,31),(44,124,19),(108,127,14),(249,120,22),(376,128,34)):
            pygame.draw.polygon(image, "#4b777d", ((x-7,y),(x-6,y-h//2),(x,y-h),(x+7,y-h//2),(x+8,y)))
            pygame.draw.polygon(image, "#77a9a3", ((x-4,y),(x,y-h+1),(x+2,y)))
    elif biome == "coast":
        image.fill(ridge, (0, 92, width, 81))
        _ridge(image, "#789187", [(0,102),(28,91),(55,94),(80,89),(111,104),(148,108),(237,108),
                                    (281,100),(310,95),(340,101),(400,97)])
        for i in range(24):
            x, y = rng.randrange(width), rng.randrange(108, 155)
            pygame.draw.line(image, "#9bb1a5", (x,y), (x+rng.randrange(5,22),y))
    else:
        _ridge(image, pygame.Color(haze).lerp(pygame.Color(ridge), 0.55),
               [(0,104),(27,98),(45,98),(77,82),(117,81),(159,103),(200,96),(229,80),
                (257,83),(288,95),(320,87),(362,96),(400,81)])
        _ridge(image, ridge, [(0,108),(25,102),(43,109),(86,120),(130,117),(163,108),
                              (190,113),(244,101),(287,109),(326,115),(363,100),(400,104)])
        if biome == "snow":
            for x, y, w, h in ((10, 104, 173, 64), (134, 101, 178, 78), (276, 106, 156, 58)):
                peak = x + w // 2
                pygame.draw.polygon(image, "#8cabb7", [(x,y),(peak,y-h),(x+w,y)])
                pygame.draw.polygon(image, '#6584a1', [(peak,y-h),(peak+6,y-h//2),
                                    (peak-4,y-h//2+5),(peak+9,y-12),(peak+4,y),(x+w,y)])
                pygame.draw.polygon(image, "#dbe9e9", [(peak,y-h),(peak-w//5,y-h//2),(peak,y-h//2-6),(peak+w//6,y-h//2)])
            _trees(image, rng, 0, 170, "#66848d", 130, True)
            _trees(image, rng, 327, 420, "#66848d", 124, True)
        elif biome == "spring":
            for x, y, w, h in ((22,127,21,48),(50,134,14,30),(349,129,12,34),(378,129,17,55)):
                image.fill("#525a71", (x, y-h, w, h))
                image.fill("#8992a0", (x, y-h, w, 3))
                image.fill("#666e83", (x+2, y-h+4, 3, h-4))
                image.fill("#4a536d", (x-2, y-4, w+4, 4))
        else:
            _trees(image, rng, 0, 104, ridge, 119, biome != "vale")
            _trees(image, rng, 300, 420, ridge, 120, biome != "vale")
    if biome in ('vale','grove','route','snow'):
        for x in range(-10, 420, 18):
            y = rng.randrange(119,139)
            for j in range(3):
                u = x+6*j
                h = rng.randrange(5,18)
                pygame.draw.polygon(image, field, [(u-10,137),(u-9,y),(u,y-h),
                                    (u+7,y),(u+12,137)])
                pygame.draw.lines(image, textures, False, [(u-6,y),(u,y-h),(u+4,y-h+4)])
    pygame.draw.polygon(image, field, [(0,137),(31,131),(61,136),(103,131),(175,136),(219,129),
                                       (250,132),(288,126),(321,131),(365,128),(400,135),(400,height),(0,height)])
    for y in range(143, height, 12):
        for _ in range(6):
            x = rng.randrange(width)
            length = rng.randrange(3, 14)
            pygame.draw.line(image, textures, (x,y), (x+length,y))
            if biome not in ("coast", "spring", "vault") and length < 7:
                pygame.draw.line(image, textures, (x+2,y), (x+1,y-3))
    for _ in range(90):
        x, y = rng.randrange(400), rng.randrange(139,215)
        if biome in ('route','grove','vale'):
            pygame.draw.lines(image, ridge, False, [(x-4,y-3),(x,y),(x+2,y-5)])
            image.fill('#e1c47e' if biome != 'grove' else '#88efda', (x+2,y-5,2,2))
        else:
            image.fill(textures, (x,y,rng.randrange(1,6),1))
    return image


@lru_cache(maxsize=18)
def platform(biome, width, height):
    _, _, _, _, _, edge, grass, light = _PALETTES[biome]
    s = pygame.Surface((width, height), pygame.SRCALPHA)
    mid = height // 2
    pygame.draw.ellipse(s, (22,27,34,100), (3,mid-2,width-6,mid+2))
    pygame.draw.polygon(s, edge, [(0, mid-1),(10,4),(width//4,1),(width*3//4,1),
                                  (width-9,4),(width-1,mid-1),(width-13,height-3),(12,height-3)])
    pygame.draw.polygon(s, grass, [(2,mid-2),(11,5),(width//3,2),(width*3//4,2),
                                  (width-11,5),(width-3,mid-2),(width-14,height-7),(13,height-7)])
    for x, y, length in ((14,7,14),(width-31,8,14),(width//2-7,height-8,12),(8,mid,7)):
        pygame.draw.line(s, light, (x, y), (x+length, y))
    # A broken ring of inlaid stones around each battler's footing.
    pygame.draw.ellipse(s, edge, (width//5,3,3*width//5,height-9), 1)
    pygame.draw.ellipse(s, light, (width//5,2,3*width//5,height-9), 1)
    for x in range(15,width-12,9):
        s.fill(light, (x,height-6,4,1))
        s.fill(edge, (x+4,height-5,1,2))
    return s
