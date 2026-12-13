"""Fishing and the harbor's signal game. Written by LJ "HawaiizFynest" Eblacas."""

import random

import pygame

from . import audio, config as C
from .core import State, draw_bar, draw_panel, draw_text


class FishingState(State):
    opaque = False
    WINDOW = 1.15

    def __init__(self, app, on_hook, derby=False):
        super().__init__(app)
        self.derby = derby
        self.on_hook = on_hook
        self.cast()

    def cast(self):
        self.elapsed = 0.0
        self.bite = random.uniform(0.9, 2.4)
        self.result = None

    def update(self, inp, dt):
        self.elapsed += dt
        if inp.pressed("cancel"):
            self.app.pop()
        elif self.result:
            if inp.pressed("confirm"):
                self.cast()
        elif self.bite <= self.elapsed <= self.bite + self.WINDOW:
            if inp.pressed("confirm"):
                self.app.pop()
                self.on_hook()
        elif inp.pressed("confirm"):
            self.result = "Too early. Wait until the float dips."
        elif self.elapsed > self.bite + self.WINDOW:
            self.result = "It got away. Cast again when you're ready."

    def draw(self, screen):
        x, y = C.SCREEN_W // 2, C.SCREEN_H - 141
        if self.derby:
            from .forecast import DERBY_GOAL
            stamps = self.app.save.derby_count % DERBY_GOAL
            draw_panel(screen, (x-204, y-62, 408, 36), C.NEAR_BLACK, C.ACCENT, width=1)
            draw_text(screen, f'Rainbell Derby    {stamps}/{DERBY_GOAL}    Bond to earn a stamp',
                      x, y-44, 19, C.ACCENT, center=True)
        live = self.result is None and self.bite <= self.elapsed
        draw_panel(screen, (x - 232, y - 22, 464, 128), fill=C.NEAR_BLACK,
                   border=C.GOLD if live else C.ACCENT)
        fy = y + (26 if live else 14 + int(self.elapsed*6)%3)
        pygame.draw.lines(screen, C.GREY, False, [(x-52,y-10),(x-20,y-8),(x,fy)], 2)
        for i in range(3):
            r = 13 + (int(self.elapsed*28)+i*15)%45
            pygame.draw.ellipse(screen, C.ACCENT if live else C.ACCENT_DK, (x-r,y+24-r//6,2*r,r//3), 2)
        pygame.draw.circle(screen, C.GOLD if live else C.RED, (x,fy), 10)
        pygame.draw.circle(screen, C.WHITE, (x,fy), 10, draw_bottom_left=True, draw_bottom_right=True)
        screen.fill(C.DARK,(x-10,fy-1,20,3))
        screen.fill(C.WHITE,(x-5,fy-6,4,3))
        line = self.result or ("Bite! Press A / Z to reel in." if live else "Watch the float.")
        draw_text(screen, line, x, y + 49, 24, C.GOLD if live else C.WHITE, center=True)
        draw_text(screen, "A / Z cast again    B / X leave" if self.result else "B / X leave without a catch",
                  x, y + 84, 16, C.GREY, center=True)


class SignalGame(State):
    opaque = False
    PRICE = 60
    DIRECTIONS = ("up", "right", "down", "left")

    def __init__(self, app):
        super().__init__(app)
        self.phase = "ready"
        self.elapsed = 0.0
        self.sequence = []
        self.index = 0
        self.result = ""

    def update(self, inp, dt):
        if inp.pressed("cancel"):
            self.app.pop()
            return
        self.elapsed += dt
        if self.phase in ("ready", "done") and inp.pressed("confirm"):
            if self.app.save.money < self.PRICE:
                self.result = "You need 60 coin to enter."
                return
            self.app.save.money -= self.PRICE
            self.sequence = random.choices(self.DIRECTIONS, k=5)
            self.phase, self.elapsed, self.index = "watch", 0.0, 0
        elif self.phase == "watch" and self.elapsed >= len(self.sequence) * 0.72:
            self.phase, self.elapsed = "copy", 0.0
        elif self.phase == "copy":
            pressed = next((direction for direction in self.DIRECTIONS if inp.pressed(direction)), None)
            if pressed == self.sequence[self.index]:
                self.index += 1
                audio.sfx("select")
                if self.index == len(self.sequence):
                    self.app.save.inventory.add("prime_crystal")
                    self.phase, self.result = "done", "Clear signal! You won a Prime Card."
            elif pressed or self.elapsed > 14:
                self.phase, self.result = "done", "Signal lost. You can try another round."

    def draw(self, screen):
        draw_panel(screen, (147, 147, 506, 282), fill=C.NEAR_BLACK, border=C.GOLD)
        draw_text(screen, "Signal Corner", 400, 180, 34, C.GOLD, center=True, bold=True)
        if self.phase in ("ready", "done"):
            draw_text(screen, self.result or "Watch five signals, then repeat them.", 400, 235,
                      23, C.WHITE, center=True)
            draw_text(screen, f"A / Z play for {self.PRICE} coin   ·   B / X leave", 400, 343,
                      21, C.GREY, center=True)
        else:
            if self.phase == "watch":
                index = min(int(self.elapsed / .72), len(self.sequence) - 1)
                active = self.sequence[index] if self.elapsed % .72 < .53 else None
                text = "Watch the signals"
            else:
                active = None
                text = f"Repeat with arrows or D-pad    {self.index} / {len(self.sequence)}"
            draw_text(screen, text, 400, 235, 22, C.WHITE, center=True)
            for i, direction in enumerate(("left", "up", "down", "right")):
                x = 181 + i * 112
                draw_panel(screen, (x, 280, 101, 48), fill=C.PANEL_HI if active == direction else C.PANEL,
                           border=C.GOLD if active == direction else C.BORDER)
                dx,dy = {'left':(-1,0),'right':(1,0),'up':(0,-1),'down':(0,1)}[direction]
                arrow = [(x+50+dx*u-dy*v,304+dy*u+dx*v) for u,v in
                         ((15,0),(0,-14),(0,-6),(-14,-6),(-14,6),(0,6),(0,14))]
                pygame.draw.polygon(screen, C.GOLD if active == direction else C.GREY, arrow)
                pygame.draw.polygon(screen, C.BLACK, arrow, 2)
            if self.phase == "copy":
                draw_bar(screen, 181, 359, 437, 7, 1 - self.elapsed / 14, C.GOLD)
