"""Player wardrobe, pixel accessories and reversible live preview.

Written by LJ "HawaiizFynest" Eblacas
"""
from functools import lru_cache

import pygame

from . import config as C
from . import style
from .core import State, draw_panel, draw_text
from .ui import _char_png_for, _fit_png_char


def _accessory(s, look, facing, pose):
    coat, scarf, _, _, hat = look
    if hat == 'None':
        return
    light, fabric, shade, *_ = ['#'+x for x in style.PALETTES['Coat'][coat].split()]
    band, fold, _, gold = ['#'+x for x in style.PALETTES['Scarf'][scarf].split()]
    ink = '#262133'
    y = 4 + int(bool(pose))
    if hat == 'Bandana':
        pygame.draw.polygon(s, ink, [(9,y+4),(3,y+5),(6,y+7),(3,y+11),(10,y+8)])
        s.fill(band,(5,y+6,4,2))
        s.fill(ink,(7,y+3,17,4))
        s.fill(fold,(8,y+4,15,2))
        s.fill(band,(11,y+4,11,1))
        s.fill(gold,(18,y+4,2,2))
        return
    # Cover the spiky silhouette without touching the eyes. Left uses a flipped right frame.
    s.fill((0,0,0,0),(4,0,24,y+4))
    pygame.draw.polygon(s, fabric, [(7,y+6),(8,y+1),(12,y-3),(19,y-3),(23,y),(24,y+6)])
    pygame.draw.lines(s,ink,True,[(7,y+6),(8,y+1),(12,y-3),(19,y-3),(23,y),(24,y+6)])
    s.fill(light,(12,y-2,6,1))
    s.fill(shade,(9,y+3,14,2))
    if hat == 'Lodge knit':
        pygame.draw.circle(s, ink,(16,y-2),2)
        pygame.draw.circle(s, gold,(16,y-2),1)
        s.fill(ink,(6,y+3,20,4))
        s.fill(band,(7,y+4,18,2))
        for x in range(8,25,3):
            s.fill(fold,(x,y+4,1,2))
    else:
        s.fill(band,(9,y+3,14,1))
        if facing != 'up':
            left, w = (13,16) if facing == 'right' else (6,20)
            s.fill(ink,(left,y+4,w,3))
            s.fill(light,(left+1,y+5,w-2,1))
            s.fill(gold,(19 if facing=='right' else 15,y+1,3,3))


@lru_cache(maxsize=144)
def player_frame(look, facing, pose):
    if facing == 'left':
        return pygame.transform.flip(player_frame(look,'right',pose),True,False)
    frame = _char_png_for('player', facing, pose).copy()
    colors = {}
    for category, key, original in zip(style.PALETTES, look, style.DEFAULT):
        if category == 'Headwear' or key == original:
            continue
        ramps = style.PALETTES[category]
        for src, dest in zip(ramps[original].split(), ramps[key].split()):
            colors[tuple(bytes.fromhex(src))] = '#'+dest
    if colors:
        for y in range(frame.get_height()):
            for x in range(frame.get_width()):
                color = colors.get(frame.get_at((x,y))[:3])
                if color:
                    frame.set_at((x,y),color)
    _accessory(frame, look, facing, pose)
    return frame


@lru_cache(maxsize=48)
def fitted(look, facing, pose):
    return _fit_png_char(player_frame(look, facing, pose))


class WardrobeState(State):
    def __init__(self, app):
        super().__init__(app)
        self.look = list(app.save.outfit)
        self.row = self.angle = 0
        self.elapsed = 0

    def locked(self):
        return self.look[0] == 'Rainbell' and not self.app.save.has_flag('rainbell_won')

    def update(self, inp, dt):
        self.elapsed += dt
        d = inp.dir_repeat()
        if inp.pressed('cancel'):
            self.app.pop()
        elif inp.pressed('confirm'):
            if not self.locked():
                self.app.save.outfit = tuple(self.look)
                self.app.pop()
        elif inp.pressed('menu'):
            self.angle = (self.angle+1)%4
        elif inp.pressed('run'):
            self.look = list(style.DEFAULT)
        elif d in ('up','down'):
            self.row = (self.row + (1 if d == 'down' else -1)) % len(self.look)
        elif d in ('left','right'):
            key = tuple(style.PALETTES)[self.row]
            options = tuple(style.PALETTES[key])
            idx = options.index(self.look[self.row])
            self.look[self.row] = options[(idx + (1 if d == 'right' else -1)) % len(options)]

    def draw(self, s):
        s.fill(C.DARK)
        draw_text(s, 'TRAVEL WARDROBE', 24, 20, 28, C.GOLD, bold=True)
        draw_text(s, 'Pause > Save to keep your outfit', 775, 24, 19, C.GREY, right=True)
        draw_panel(s,(19,65,312,388), C.PANEL, C.ACCENT)
        draw_panel(s,(345,65,435,388), C.PANEL, C.BORDER)
        pygame.draw.circle(s,C.NEAR_BLACK,(175,237),124)
        pygame.draw.circle(s,C.PANEL_HI,(175,237),122,2)
        pygame.draw.ellipse(s,C.BLACK,(111,326,128,20))
        facing = ('down','right','up','left')[self.angle]
        pose = (0,1,0,2)[int(self.elapsed*5)%4]
        frame = player_frame(tuple(self.look),facing,pose)
        s.blit(pygame.transform.scale_by(frame,5),(95,140))
        draw_text(s,'C / Y   Turn around',175,409,20,C.ACCENT,center=True)
        for i, (key, options) in enumerate(style.PALETTES.items()):
            y = 86+i*72
            selected = i == self.row
            draw_panel(s,(362,y,401,62),C.PANEL_HI if selected else C.DARK,
                       C.ACCENT if selected else C.BORDER,width=1)
            draw_text(s,key,379,y+11,20,C.GREY)
            draw_text(s,'<  '+self.look[i]+'  >',746,y+10,21,C.GOLD if selected else C.WHITE,right=True,bold=True)
            for j, (name, ramp) in enumerate(options.items()):
                x = 380+j*36
                if name == self.look[i]:
                    pygame.draw.rect(s,C.WHITE,(x-3,y+33,30,20),2,border_radius=4)
                if key == 'Headwear':
                    head = player_frame((*self.look[:-1],name),'down',0)
                    s.blit(head,(x+1,y+35),(5,0,22,16))
                else:
                    colors = ramp.split()
                    s.fill('#'+colors[1 if key=='Coat' else 0],(x,y+36,24,14))
                    if name == 'Rainbell' and not self.app.save.has_flag('rainbell_won'):
                        pygame.draw.rect(s,C.DARK,(x+9,y+37,7,8),2,border_radius=3)
                        s.fill(C.DARK,(x+7,y+41,11,7))
                        s.fill(C.GOLD,(x+11,y+43,3,3))
        hint = 'Win one Rainbell Derby round at Saltwind pier to wear this coat.' if self.locked() else 'Up / Down   Choose item        Left / Right   Change style'
        draw_text(s,hint,400,485,21,C.GOLD if self.locked() else C.WHITE,center=True)
        draw_text(s,'Z / A  Apply     Shift / Xbox X  Reset preview     X / B  Cancel',400,535,20,C.ACCENT,center=True)
