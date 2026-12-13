"""Fishing and the harbor's signal game. Written by LJ "HawaiizFynest" Eblacas."""

import random

import pygame

from . import audio, config as C
from .core import State, draw_bar, draw_panel, draw_text


class FishingState(State):
    opaque = False
    WINDOW = 1.15

    def __init__(self, app, on_hook):
        super().__init__(app)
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
        live = self.result is None and self.bite <= self.elapsed
        draw_panel(screen, (x - 232, y - 22, 464, 128), fill=C.NEAR_BLACK,
                   border=C.GOLD if live else C.ACCENT)
        pygame.draw.line(screen, C.BLUE, (x - 55, y + 22), (x + 55, y + 22), 2)
        pygame.draw.circle(screen, C.GOLD if live else C.RED, (x, y + (26 if live else 16)), 10)
        line = self.result or ("Bite! Press A / Z to reel in." if live else "Watch the float.")
        draw_text(screen, line, x, y + 49, 24, C.GOLD if live else C.WHITE, center=True)
        draw_text(screen, "A / Z cast again    B / X leave" if self.result else "B / X reel in and leave",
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
                draw_text(screen, direction.title(), x + 50, 304, 21, C.WHITE, center=True)
            if self.phase == "copy":
                draw_bar(screen, 181, 359, 437, 7, 1 - self.elapsed / 14, C.GOLD)
