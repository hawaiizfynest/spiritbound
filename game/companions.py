"""Sanctuary and companion screens. Written by LJ "HawaiizFynest" Eblacas"""
import pygame

from . import config as C
from .core import State, draw_panel, draw_text, draw_bar
from .data import ELEMENTS, ITEMS, MOVES, SPECIES
from .entities import MAX_LEVEL
from .ui import draw_creature, draw_type_badge, hp_color


class LetterState(State):
    """A shared on-screen keyboard; no controller-only or OS text events required."""
    keys = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'

    def __init__(self, app, title, initial, accept):
        super().__init__(app)
        self.title, self.value, self.accept = title, initial, accept
        self.index = 0

    def update(self, inp, dt):
        direction = inp.dir_repeat()
        row, col = divmod(self.index, 9)
        col += (direction == 'right') - (direction == 'left')
        row += (direction == 'down') - (direction == 'up')
        self.index = row % 4 * 9 + col % 9
        if inp.pressed('cancel'):
            self.app.pop()
        elif inp.pressed('start'):
            self.accept(self.value)
            self.app.pop()
        elif inp.pressed('run'):
            self.value = self.value[:-1]
        elif inp.pressed('menu'):
            self.value = ''
        elif inp.pressed('confirm') and len(self.value) < 10:
            key = self.keys[self.index]
            self.value += key.lower() if self.value else key

    def draw(self, s):
        s.fill(C.NEAR_BLACK)
        draw_panel(s, (92, 54, 616, 460))
        draw_text(s, self.title, 400, 97, 32, C.GOLD, center=True, bold=True)
        draw_text(s, self.value or '(empty)', 400, 146, 32, C.WHITE, center=True)
        for i, key in enumerate(self.keys):
            x, y = 168 + i % 9 * 58, 211 + i // 9 * 54
            chosen = self.index == i
            draw_panel(s, (x-24, y-21, 48, 42), C.PANEL_HI if chosen else C.DARK,
                       C.ACCENT if chosen else C.BORDER, width=1)
            draw_text(s, key, x, y, 24, C.ACCENT if chosen else C.WHITE, center=True)
        draw_text(s, 'Z / A  Letter     Shift / X  Erase     C / Y  Clear', 400, 433, 20, C.GREY, center=True)
        draw_text(s, 'P / Start  Apply       X / B  Cancel', 400, 473, 22, C.ACCENT, center=True)


REACTIONS = {
    'Brave': 'plants its feet and watches the path ahead.',
    'Timid': 'peeks around your shoulder, then edges closer.',
    'Curious': 'stops to study a silvery trail of footprints.',
    'Loyal': 'matches your stride, even when you stop.',
    'Playful': 'races ahead, circles back and waits for a rematch.',
    'Stubborn': 'sits down. A second later, it nudges you to keep going.',
    'Gentle': 'brushes a fallen leaf off your sleeve.',
}


def greeting(a, night):
    if a.hp * 4 <= a.max_hp:
        return f'{a.name} is limping. A Salve or a visit to Tender Iris would help.'
    if a.friendship >= 75:
        return f'{a.name} leans against you. It knows the sound of your footsteps by heart.'
    if night and a.friendship >= 15:
        return f'{a.name} follows a firefly with its eyes, then looks back to see if you noticed.'
    return f'{a.name} {REACTIONS[a.personality]}'


def _heart(s, x, y, color):
    pygame.draw.polygon(s, color, [(x-7,y-3),(x-4,y-6),(x,y-3),(x+4,y-6),
                                   (x+7,y-3),(x+7,y),(x,y+7),(x-7,y)])
    s.fill(C.WHITE, (x-4, y-3, 2, 2))


def draw_cards(s, party, cursor, held):
    s.fill(C.DARK)
    draw_text(s, 'TRAVEL PARTY', 22, 15, 27, C.GOLD, bold=True)
    draw_text(s, f'{len(party.members)}/6   |   Vale Clinic reserve: {len(party.reserve)}',
              775, 20, 19, C.ACCENT, right=True)
    for i in range(6):
        x, y = 16 + (i//3)*391, 54 + (i%3)*143
        if i >= len(party.members):
            draw_panel(s, (x,y,377,133), C.NEAR_BLACK, C.PANEL_HI, width=1)
            draw_text(s, f'{i+1:02}   /   Open slot', x+188, y+66, 20, C.BORDER, center=True)
            continue
        a = party.members[i]
        accent = C.ELEMENT_COLORS[a.type]
        edge = C.GOLD if i == held else C.ACCENT if i == cursor else C.BORDER
        draw_panel(s, (x,y,377,133), C.PANEL_HI if i == cursor else C.PANEL, edge,
                   width=3 if i == cursor or i == held else 1)
        pygame.draw.circle(s, C.NEAR_BLACK, (x+54,y+59), 40)
        pygame.draw.circle(s, accent, (x+54,y+59), 40, 1)
        draw_creature(s, a.species_id, x+54, y+55, 43)
        draw_type_badge(s, x+23, y+106, a.type, 15)
        draw_text(s, a.name, x+106, y+14, 22, C.GOLD if a.favorite else C.WHITE, bold=True)
        tag = 'FNT' if a.fainted else (a.status or ('Lead' if a is party.lead else ''))
        draw_text(s, f'{tag}   Lv {a.level}', x+361, y+17, 18, C.RED if a.fainted else C.WHITE, right=True)
        hp = a.hp/a.max_hp
        for j, (label, fraction, color, value) in enumerate((
                ('HP', hp, hp_color(hp), f'{a.hp}/{a.max_hp}'),
                ('MP', a.mp/a.max_mp, C.BLUE, f'{a.mp}/{a.max_mp}'),
                ('XP', a.xp_into_level(), C.XP_COLOR, f'{int(a.xp_into_level()*100)}%'))):
            yy = y+44+19*j
            if label == 'XP' and a.level == MAX_LEVEL:
                fraction, value = 1, 'MAX'
            draw_text(s, label, x+106, yy, 15, C.GREY)
            draw_bar(s, x+134, yy+2, 158, 9, fraction, color)
            draw_text(s, value, x+361, yy, 16, C.WHITE, right=True)
        _heart(s, x+114, y+111, '#fa847a')
        draw_text(s, str(a.friendship), x+128, y+105, 17, C.WHITE)
        draw_text(s, ITEMS[a.held_item]['name'] if a.held_item else a.personality,
                  x+360, y+105, 17, C.GOLD if a.held_item else C.GREY, right=True)
    if not party.members:
        hint = 'Find Mentor Wren in Vale Village for your first Aether.'
    elif held is not None:
        hint = f'Moving {party.members[held].name}    Z / A  Place here    X / B  Cancel'
    else:
        hint = 'Z / A  Swap     G / View  Profile     C / Y  Moves     P / Start  Charm'
    draw_text(s, hint, 400, 504, 20, C.WHITE, center=True)
    if held is None:
        draw_text(s, 'Shift / Xbox X  Release      X / B  Back', 400, 532, 18, C.GREY, center=True)


class ProfileState(State):
    def __init__(self, app, member):
        super().__init__(app)
        self.member = member
        self.message = ''

    def _rename(self, value):
        self.member.nickname = value or None

    def update(self, inp, dt):
        a = self.member
        if inp.pressed('cancel') or inp.pressed('map'):
            self.app.pop()
        elif inp.pressed('confirm'):
            self.app.push(LetterState(self.app, 'Nickname  /  Clear for species name', a.nickname or '', self._rename))
        elif inp.pressed('menu'):
            a.favorite = not a.favorite
            self.message = 'Protected from release.' if a.favorite else 'No longer a favorite.'
        elif inp.pressed('run'):
            if a.friendship == 100:
                self.message = 'Friendship is already at its maximum.'
            elif not self.app.save.inventory.has('trail_treat'):
                self.message = 'Tomas sells Trail Treats in Vale Village.'
            else:
                self.app.save.inventory.remove('trail_treat')
                a.befriend('treat')
                self.message = f'{a.name} nibbles the honey cake and asks for crumbs.'

    def draw(self, s):
        a = self.member
        s.fill(C.DARK)
        accent = C.ELEMENT_COLORS[a.type]
        draw_text(s, 'COMPANION', 23, 16, 27, C.GOLD, bold=True)
        draw_text(s, 'Favorite  /  Protected' if a.favorite else 'C / Y   Mark favorite', 774, 20, 20, C.GOLD, right=True)
        draw_panel(s, (18, 55, 324, 403), C.PANEL, accent)
        draw_text(s, a.name, 180, 90, 31, C.WHITE, center=True, bold=True)
        draw_text(s, f"{a.species['name']}   /   {a.type}   /   Lv {a.level}", 180, 119, 19, C.GREY, center=True)
        pygame.draw.circle(s, C.NEAR_BLACK, (180,218), 78)
        pygame.draw.circle(s, accent, (180,218), 78, 1)
        draw_creature(s, a.species_id, 180, 210, 106)
        draw_text(s, f'{a.personality}    /    {a.steps} steps together', 180, 321, 19, C.WHITE, center=True)
        _heart(s, 51, 356, '#fa847a')
        draw_text(s, f'Friendship   {a.friendship} / 100', 71, 349, 20, C.WHITE)
        draw_bar(s, 45, 378, 268, 11, a.friendship/100, '#fa847a')
        evo = a.species['evolve']
        evolution = f"Lv {evo[0]}   >   {SPECIES[evo[1]]['name']}" if evo else 'No further evolution'
        draw_text(s, evolution, 180, 424, 20, C.GOLD, center=True)
        draw_panel(s, (356, 55, 426, 403))
        draw_text(s, f'HP {a.hp}/{a.max_hp}      MP {a.mp}/{a.max_mp}', 377, 78, 22, C.ACCENT)
        draw_text(s, ITEMS[a.held_item]['name'] if a.held_item else 'No charm', 759, 80, 18, C.GOLD, right=True)
        for i, (key, label) in enumerate((('atk','Attack'),('def','Defense'),('spatk','Sp. Atk'),
                                          ('spdef','Sp. Def'),('spd','Speed'),('agi','Agility'))):
            x, y = 378+(i%2)*198, 119+(i//2)*34
            draw_text(s, label, x, y, 19, C.GREY)
            draw_text(s, str(a.raw_stat(key)), x+176, y, 20, C.WHITE, right=True)
        draw_text(s, 'MOVES', 378, 235, 20, C.ACCENT, bold=True)
        for i, mid in enumerate(a.moves):
            move, y = MOVES[mid], 266+42*i
            draw_panel(s, (374,y,389,36), C.DARK, C.PANEL_HI, width=1)
            draw_text(s, move['name'], 388, y+10, 19, C.WHITE)
            draw_text(s, move['type'] or 'Neutral', 566, y+10, 18, C.ELEMENT_COLORS.get(move['type'], C.GREY))
            draw_text(s, f"{move['mp']} MP", 747, y+10, 18, C.GREY, right=True)
        draw_text(s, self.message or greeting(a, self.app.save.night), 400, 486, 19, C.WHITE, center=True)
        count = self.app.save.inventory.count('trail_treat')
        draw_text(s, f'Z / A  Rename    C / Y  Favorite    Shift / X  Treat ({count})    X / B  Back',
                  400, 537, 19, C.ACCENT, center=True)


class SanctuaryState(State):
    """Six active slots and paged reserve boxes backed by the existing Party."""
    def __init__(self, app):
        super().__init__(app)
        self.party = app.save.party
        self.side = int(bool(self.party.reserve))
        self.index = [0, 0]
        self.pending = None
        self.query = ''
        self.element = self.level = 0
        self.favorites = False
        self.filter_row = None
        self.message = ''

    def results(self):
        return [a for a in self.party.reserve
                if (not self.element or a.type == ELEMENTS[self.element-1])
                and (not self.level or a.level == self.level)
                and (not self.favorites or a.favorite)
                and self.query.lower() in (a.name + ' ' + a.species['name']).lower()]

    def _search(self, value):
        self.query = value
        self.index[1] = 0

    def _filter(self, inp, direction):
        if inp.pressed('cancel') or inp.pressed('start'):
            self.filter_row = None
            return
        if direction in ('up', 'down'):
            self.filter_row = (self.filter_row + (1 if direction == 'down' else -1)) % 5
        if direction in ('left', 'right') or inp.pressed('confirm'):
            delta = -1 if direction == 'left' else 1
            if self.filter_row == 0 and inp.pressed('confirm'):
                self.app.push(LetterState(self.app, 'Name or species', self.query, self._search))
            elif self.filter_row == 1:
                self.element = (self.element + delta) % (len(ELEMENTS)+1)
            elif self.filter_row == 2:
                self.level = (self.level + delta) % (MAX_LEVEL+1)
            elif self.filter_row == 3:
                self.favorites = not self.favorites
            elif self.filter_row == 4 and inp.pressed('confirm'):
                self.element = self.level = 0
                self.favorites = False
                self.query = ''
            self.index[1] = 0

    def _move(self, member):
        if self.side and len(self.party.members) == self.party.MAX_ACTIVE:
            self.pending, self.side = member, 0
            return
        incoming = member if self.side else self.pending
        outgoing = None if self.side else member
        if not self.party.transfer(outgoing, incoming):
            self.message = 'Keep at least one healthy Aether in the party.'
            return
        if incoming and outgoing:
            self.message = f'{incoming.name} swapped places with {outgoing.name}.'
        else:
            self.message = f'{member.name} joined your party.' if incoming else f'{member.name} is in reserve.'
        self.pending = None
        self._clamp()

    def _clamp(self):
        for i, group in enumerate((self.party.members, self.results())):
            self.index[i] = min(self.index[i], max(0, len(group)-1))

    def update(self, inp, dt):
        direction = inp.dir_repeat()
        if self.filter_row is not None:
            self._filter(inp, direction)
            return
        self._clamp()
        if inp.pressed('cancel'):
            if self.pending:
                self.pending, self.side = None, 1
                self.message = ''
            else:
                self.app.pop()
            return
        if direction or inp.pressed('confirm'):
            self.message = ''
        if not self.pending:
            if direction in ('left', 'right'):
                self.side = 1 - self.side
            if inp.pressed('start'):
                self.filter_row, self.side = 0, 1
                self.message = ''
                return
        group = self.results() if self.side else self.party.members
        if not group:
            return
        if direction in ('up', 'down'):
            self.index[self.side] = (self.index[self.side] + (1 if direction == 'down' else -1)) % len(group)
        if self.side and inp.pressed('menu'):
            self.index[1] = ((self.index[1] // 6 + 1) % ((len(group)+5)//6)) * 6
        member = group[self.index[self.side]]
        if inp.pressed('map'):
            self.app.push(ProfileState(self.app, member))
        elif inp.pressed('confirm'):
            self._move(member)

    def draw(self, s):
        s.fill(C.DARK)
        self._clamp()
        results = self.results()
        draw_text(s, 'AETHER SANCTUARY', 22, 14, 27, C.GOLD, bold=True)
        draw_text(s, f'{len(results)} of {len(self.party.reserve)} in reserve', 776, 18, 21, C.ACCENT, right=True)
        for side, group in enumerate((self.party.members, results)):
            x = 16 + side*390
            start = self.index[side] // 6 * 6
            label = f'Box {start//6+1} / {max(1, (len(group)+5)//6)}' if side else f'Party   {len(group)} / 6'
            draw_panel(s, (x, 49, 378, 404), border=C.ACCENT if self.side == side else C.BORDER)
            draw_text(s, label, x+18, 64, 23, C.WHITE, bold=True)
            if not group:
                draw_text(s, 'No matches' if side and self.party.reserve else 'Empty', x+189, 238, 22, C.GREY, center=True)
            for i, a in enumerate(group[start:start+6]):
                y = 95 + i*58
                selected = self.side == side and self.index[side] == start + i
                edge = C.GOLD if a is self.pending else C.ACCENT if selected else C.PANEL_HI
                draw_panel(s, (x+11, y, 356, 52), C.PANEL_HI if selected else C.DARK, edge, width=1)
                draw_creature(s, a.species_id, x+44, y+24, 26)
                draw_text(s, ('* ' if a.favorite else '') + a.name, x+79, y+7, 20, C.GOLD if a.favorite else C.WHITE)
                draw_text(s, f'{a.type}   Lv {a.level}   /   {a.personality}', x+79, y+30, 16, C.GREY)
                draw_text(s, f'{a.hp}/{a.max_hp} HP', x+351, y+9, 16, C.RED if a.fainted else C.ACCENT, right=True)
                draw_text(s, f'Bond {a.friendship}', x+351, y+30, 16, C.GOLD, right=True)
        action = 'Exchange' if self.pending else 'Deposit' if not self.side else 'Withdraw / swap'
        tip = f'Choose who trades places with {self.pending.name}.' if self.pending else 'Left / Right   Party or reserve'
        draw_text(s, self.message or tip, 400, 475, 21, C.GOLD, center=True)
        draw_text(s, f'Z / A  {action}      G / View  Profile      X / B  Back', 400, 511, 20, C.WHITE, center=True)
        if not self.pending:
            draw_text(s, 'P / Start  Filters      C / Y  Next box      Pause > Save to keep changes', 400, 545, 18, C.GREY, center=True)
        if self.filter_row is not None:
            draw_panel(s, (144, 91, 512, 375), C.NEAR_BLACK, C.GOLD)
            draw_text(s, 'Reserve search', 172, 115, 26, C.GOLD, bold=True)
            draw_text(s, f'{len(results)} found', 628, 118, 20, C.ACCENT, right=True)
            rows = [('Name', self.query or 'Any'), ('Element', ELEMENTS[self.element-1] if self.element else 'Any'),
                    ('Level', str(self.level or 'Any')), ('Favorites only', 'Yes' if self.favorites else 'No'), ('Reset filters', '')]
            for i, (key, value) in enumerate(rows):
                y = 159+i*46
                if self.filter_row == i:
                    draw_panel(s, (166, y-9, 468, 38), C.PANEL_HI, C.ACCENT, width=1)
                draw_text(s, key, 180, y, 22, C.WHITE)
                draw_text(s, value, 616, y, 22, C.ACCENT, right=True)
            draw_text(s, 'Left / Right  Change     Z / A  Select     X / B  Results', 400, 423, 19, C.GREY, center=True)
