"""Pixel effects for battle narration. Combat and catch rolls live in battle.py.

Written by LJ "HawaiizFynest" Eblacas
"""
from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin, tau

import pygame

from .config import ELEMENT_COLORS


@dataclass
class MoveAnimation:
    start: tuple
    target: tuple
    element: str | None
    style: str
    hit: bool
    elapsed: float = 0.0

    @property
    def impact(self):
        return 0.16 if self.style == "phys" else 0.23

    @property
    def duration(self):
        return self.impact + 0.25

    def draw(self, surf):
        color = ELEMENT_COLORS.get(self.element, (248, 211, 155))
        x, y = self.target
        if self.elapsed < self.impact:
            progress = self.elapsed / self.impact
            sx, sy = self.start
            if self.style != "phys" and self.start != self.target:
                for i in range(4, -1, -1):
                    p = max(0.0, progress - i * 0.10)
                    px = sx + (x - sx) * p
                    py = sy + (y - sy) * p - sin(pi * p) * 16
                    _particle(surf, px, py, max(2, 6 - i), color, self.element, i)
            elif self.style == "status":
                pygame.draw.ellipse(surf, color, (int(x-16-progress*8), int(y+8),
                                                   int(32+progress*16), 11), 1)
            return
        p = min(1.0, (self.elapsed - self.impact) / 0.25)
        if not self.hit:
            for i in range(3):
                px, py = x + 10 + i * 8 + 10 * p, y - 10 - i * 5 - 12 * p
                pygame.draw.line(surf, (205, 220, 225), (px-6, py+3), (px, py), 2)
            return
        if self.style == "phys" and p < 0.65:
            side = 1 if self.start[0] < x else -1
            dy = p * 12
            pygame.draw.polygon(surf, color, ((x-19*side, y+11-dy), (x+20*side, y-19-dy),
                                               (x+10*side, y-2-dy), (x-12*side, y+12-dy)))
            pygame.draw.line(surf, (255, 247, 219), (x-15*side, y+9-dy), (x+14*side, y-12-dy), 2)
        if self.style == "status" or self.element in ("Tide", "Gale"):
            width = int(14 + p * 46)
            pygame.draw.ellipse(surf, color, (int(x-width/2), int(y+8-p*14), width, width//3), 1)
        for i in range(8):
            angle = i * tau / 8 + 0.23
            distance = 8 + p * (25 + i % 3 * 6)
            px = x + cos(angle) * distance
            py = y + sin(angle) * distance * 0.8
            if self.style == "status":
                py -= 11 * p
            _particle(surf, px, py, max(1, int((1 - p) * (4 + i % 3))), color, self.element, i)


def _particle(surf, x, y, r, color, element, phase):
    x, y = int(x), int(y)
    draw = pygame.draw
    if element == 'Ember':
        draw.polygon(surf, color, [(x-r,y),(x-r//2,y-r),(x,y-2*r),(x+r,y),(x,y+r)])
        draw.circle(surf, '#ffe88b', (x,y), max(1,r//2))
    elif element == 'Verdant':
        d = 1 if phase%2 else -1
        draw.polygon(surf, color, [(x-r,y+r*d),(x-r,y-d),(x+r,y-r*d),(x+r,y+d)])
        draw.line(surf, '#daff99', (x-r,y+r*d),(x+r,y-r*d))
    elif element == "Bolt":
        draw.lines(surf, color, False, ((x-r, y+r), (x+1, y), (x-2, y-1), (x+r, y-r)), 3)
        draw.line(surf, '#fff8dd', (x,y),(x+r,y-r))
    elif element == "Tide":
        draw.circle(surf, color, (x, y), r, min(2, r))
        if r > 2:
            surf.set_at((x-1, y-1), (211, 248, 255))
    elif element == "Terra":
        draw.rect(surf, color, (x-r//2, y-r//2, r+1, r+1))
        draw.line(surf, (239, 203, 158), (x-r//2, y-r//2), (x+r//2, y-r//2))
    elif element == "Gale":
        draw.lines(surf, color, False, [(x-r,y+1),(x,y-2),(x+r,y-1),(x+r+2,y+2)], 2)
        draw.line(surf, '#f3ffed', (x,y),(x+r,y-1))
    else:
        lean = -1 if phase % 2 else 1
        draw.polygon(surf, color, ((x-r, y+1), (x+r*lean, y-r), (x+r, y), (x, y+r)))
        if r >= 3:
            surf.set_at((x, y), (255, 245, 196))


_CARD_COLORS = {"bond_crystal": (106, 231, 220), "prime_crystal": (250, 200, 104),
                "aether_crystal": (222, 156, 250)}


@lru_cache(maxsize=48)
def _card_frame(item_id, width, face):
    color = _CARD_COLORS[item_id]
    surf = pygame.Surface((width, 26), pygame.SRCALPHA)
    box = surf.get_rect()
    pygame.draw.rect(surf, (30, 24, 49), box, border_radius=3)
    if width > 3:
        pygame.draw.rect(surf, color, box.inflate(-2, -2), border_radius=2)
    if width > 7:
        pygame.draw.rect(surf, (52, 65, 99), box.inflate(-6, -6), border_radius=2)
        if width >= 12:
            for u in (3,width-5):
                for v in (3,21):
                    surf.fill('#fff9c8', (u,v,2,2))
            pygame.draw.ellipse(surf, color, (3,5,width-6,15), 1)
        if face:
            x = width // 2
            pygame.draw.polygon(surf, color, ((x, 6), (x+3, 12), (x, 18), (x-3, 12)))
            surf.set_at((x, 11), (255, 250, 211))
        else:
            pygame.draw.line(surf, color, (4, 6), (width-5, 19), 2)
            pygame.draw.line(surf, color, (width-5, 6), (4, 19), 2)
    return surf


@dataclass
class BondAnimation:
    item_id: str
    foe: object
    slot: int
    start: tuple
    target: tuple
    success: bool
    shakes: int
    elapsed: float = 0.0

    THROW = 0.34
    SEAL = 0.58
    BEAT = 0.20
    FINISH = 0.40

    @property
    def result_time(self):
        return self.SEAL + self.shakes * self.BEAT

    @property
    def duration(self):
        return self.result_time + self.FINISH

    def pose(self):
        """Scale and vertical offset for the targeted Aether."""
        t = self.elapsed
        if t < self.THROW:
            return 1.0, 0
        if t < self.SEAL:
            p = (t - self.THROW) / (self.SEAL - self.THROW)
            return (1 - p) ** 1.6, 17 * p
        if t < self.result_time or self.success:
            return 0.0, 0
        p = min(1.0, (t - self.result_time) / 0.24)
        return p, 17 * (1 - p)

    def draw(self, surf):
        x, y = self.target
        t = self.elapsed
        color = _CARD_COLORS[self.item_id]
        face = True
        width = 18
        if t < self.THROW:
            p = t / self.THROW
            sx, sy = self.start
            for i in range(4, 0, -1):
                a = max(0.0, p - i / 16)
                _particle(surf, sx+(x-sx)*a, sy+(y-sy)*a-sin(pi*a)*49,
                          5-i, color, None, i)
            x = sx + (x-sx)*p
            y = sy + (y-sy)*p - sin(pi*p)*49
            flip = cos(tau * p * 1.5)
            width = max(2, int(abs(flip) * 9) * 2)
            face = flip > 0
        elif t < self.SEAL:
            p = (t - self.THROW) / (self.SEAL - self.THROW)
            radius = 6 + 30 * (1 - p)
            for i in range(8):
                angle = i * tau / 8 + p * 3
                _particle(surf, x + cos(angle) * radius, y + sin(angle) * radius + p*17,
                          3, color, None, i)
            y += 17 * p
        elif t < self.result_time:
            beat = (t - self.SEAL) / self.BEAT
            x += sin(tau * beat) * 4
            y += 17 - abs(sin(pi * beat)) * 4
            width = 18 - int(abs(sin(tau * beat)) * 3) * 2
        else:
            p = min(1.0, (t - self.result_time) / self.FINISH)
            y += 17 if self.success else 17 * (1 - p)
            radius = int(8 + p * 38)
            pygame.draw.circle(surf, color, (int(x), int(y)), radius, 1)
            for i in range(8):
                a = i * tau / 8 + 0.25
                _particle(surf, x + cos(a)*radius, y + sin(a)*radius, max(1, int(5*(1-p))),
                          color, "Bolt" if self.success else None, i)
            if not self.success or p > 0.82:
                return
        card = _card_frame(self.item_id, width, face)
        surf.blit(card, (int(x-width/2), int(y-13)))
