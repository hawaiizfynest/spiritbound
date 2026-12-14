"""
Spiritbound - overworld.

The Zelda-style layer: walk a connected world a tile at a time (with smooth
tweening), bump into collisions, cross warps between maps, trigger wild
encounters in tall grass, and interact with NPCs / signs / chests by facing
them and pressing Confirm. Pushes the battle screen and the various menus.

Written by LJ "HawaiizFynest" Eblacas
"""

import pygame

from . import config as C
from .core import State, draw_text, draw_panel, text_width
from .ui import draw_player, draw_npc, draw_creature, NPC_PALETTES
from .maps import MAP_DEFS, get_map
from .entities import Aether, make_starter, MAX_LEVEL
from .data import ITEMS, MOVES
from .battle import BattleState
from .menus import (ChoiceState, DialogueState, StarterState, ShopState, CardUpgradeState,
                    GameOverState, PauseMenuState, EndingState)
from . import dex, quests, world_art, navigation, forecast, routines, echo, adventure, fieldwork, living
from .atlas import AtlasState, draw_report
from .activities import FishingState, SignalGame
from .companions import SanctuaryState, greeting
from .companion_art import draw_follower
from . import audio

_DIRV = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
_EXCLAIM_TIME = 0.55   # how long the "!" alert bubble holds before the trainer speaks (#8)


class OverworldState(State):
    opaque = True
    music = "overworld"

    def __init__(self, app):
        super().__init__(app)
        self.save = app.save
        self.map = get_map(self.save.map_id)
        self.px = self.save.px
        self.py = self.save.py
        self.facing = self.save.facing
        self.anim_t = 0.0
        self.turn_cd = 0.0

        self.moving = False
        self._atlas_requested = False
        self.move_from = (self.px, self.py)
        self.move_to = (self.px, self.py)
        self.move_t = 0.0
        self.move_dur = C.WALK_FRAMES / C.FPS

        self.fade = 0.0          # 0..1 black overlay for warps
        self._fade_layer = None
        self._fade_warp = None   # pending (map,x,y,facing)
        self._hunters = {}       # id(npc) -> runtime roam/chase state
        self._build_hunters()
        self._entered_area()

    def _entered_area(self):
        self._shatter = None
        self.residents = routines.seed(self.map, self.save)
        self.companion_tile = None
        self._refresh_conditions()
        # A pre-expansion save can be standing on a new sign or unopened passage.
        pos = self.save.px, self.save.py
        fixture = self.map.fixtures.get(pos, {})
        if (fixture.get('field_tool') or fixture.get('practice') or fixture.get('vane')
                or self._block_tile() == pos) and self._blocked(*pos):
            for dx, dy in _DIRV.values():
                tile = pos[0]+dx, pos[1]+dy
                if tile not in self.map.warps and not self._blocked(*tile):
                    self.px, self.py = self.save.px, self.save.py = tile
                    break
        # Start behind the player when possible; never place a partner in a wall.
        dx, dy = _DIRV[self.save.facing]
        x, y = self.save.px, self.save.py
        candidates = ((x-dx,y-dy), (x-dy,y+dx), (x+dy,y-dx))
        self.companion_tile = next((p for p in candidates if not self._blocked(*p)
                                    and p not in self.map.warps and p not in self.map.fixtures), None)
        navigation.record_position(self.save)
        for npc in self.map.npcs:
            if npc.get('boss'):
                adventure.guardian_team(self.save, npc)

    def _refresh_conditions(self):
        self.sky = forecast.outlook(self.map.id, self.save.world_clock)[0]
        self.report_time = 4.5 if self.map.wild_table(self.save.night, self.sky, self.save.flags) else 0.0
        self._last_night = self.save.night
        routines.refresh_visitors(self)
        self._guide_key = None

    def live_positions(self):
        return self._hunters | self.residents

    def _town_at(self, x, y, include_target=False):
        for r in self.residents.values():
            if ((x,y) == (r['x'],r['y']) or (include_target and (x,y) == r['target'])) and self._npc_visible(r['npc']):
                return r['npc']
        n = self.map.npc_at(x, y)
        return n if n and id(n) not in self.residents and id(n) not in self._hunters and self._npc_visible(n) else None

    def _tracked_route(self):
        save = self.save
        qid = save.tracked_quest
        if not qid or qid not in quests.QUESTS or quests.is_done(save, qid):
            return None, [], ''
        # Recompute on movement or a change in the objective/obstacles, not
        # at the display refresh rate. The hiker may move while we stand still.
        key = (self.px, self.py, qid, quests.status(save, qid), quests.step_index(save, qid),
               save.night, self._block_tile(), frozenset(save.flags), frozenset(save.dex_bonded),
               save.inventory.has('starwell_key'), save.inventory.has('spring_key'),
               'tavi_shoalfin' in save.quests, adventure.anchor_position(save, self.map.id),
               tuple(a.species_id for a in save.party.members),
               forecast.outlook('saltwind', save.world_clock)[0], save.derby_count,
               tuple((h['x'], h['y'], h.get('target')) for h in self.live_positions().values()))
        if self._guide_key != key:
            pin = navigation.objective(save, qid, self.live_positions())
            self._guide = navigation.guidance(self, pin)
            self._guide_key = key
        return self._guide

    def _build_hunters(self):
        """Seed runtime state for active-hunting trainers on the current map.
        A hunting NPC carries a `hunt` dict; until beaten it roams its home tile
        and chases the player on sight. Kept off the shared map dicts so reloads
        stay clean."""
        from . import ai  # local import keeps ai.py pure / overworld import light
        self._ai = ai
        self._hunters = {}
        for n in self.map.npcs:
            if not n.get("hunt") or not n.get("battle"):
                continue
            if self.save.has_flag(n.get("defeat_flag", "")):
                continue
            self._hunters[id(n)] = {
                "npc": n, "x": n["x"], "y": n["y"],
                "home": (n["x"], n["y"]), "facing": n.get("face", "down"),
                "chasing": False, "cd": 0.0, "exclaim": 0.0,
            }

    def _hunter_at(self, x, y):
        """The hunting NPC occupying (x, y) at its runtime position, or None."""
        for h in self._hunters.values():
            if h["x"] == x and h["y"] == y:
                return h
        return None

    def enter(self):
        # re-sync from save in case a sub-state changed position/map
        if self.map.id != self.save.map_id:
            self.map = get_map(self.save.map_id)
            self._entered_area()
        self.px, self.py = self.save.px, self.save.py
        self.facing = self.save.facing
        self._build_hunters()
        audio.apply_settings(self.save.audio_muted, self.save.audio_volume)

    # =====================================================================
    # Helpers
    # =====================================================================
    def _sync_save(self):
        self.save.map_id = self.map.id
        self.save.px = self.px
        self.save.py = self.py
        self.save.facing = self.facing

    def _front_tile(self):
        dx, dy = _DIRV[self.facing]
        return self.px + dx, self.py + dy

    def _blocked(self, x, y):
        tile_walkable = self.map.tile_walkable(x, y)
        if not tile_walkable:
            # Tidewalk is deliberately limited to authored water in designated
            # adventure maps; it never turns every coastline into a shortcut.
            if not (self.map.tidewalk and self.map.char_at(x, y) in ('~', 'Z')
                    and self.save.has_flag(adventure.TIDEWALK)):
                return True
        puzzle = self.map.block_puzzle
        if puzzle and ((x, y) == self._block_tile()
                       or ((x, y) == puzzle["gate"] and not self.save.has_flag(puzzle["flag"]))):
            return True
        fixture = self.map.fixtures.get((x, y), {})
        bridge = self.map.bridges.get((x, y))
        if (bridge and not self.save.has_flag(bridge)) or adventure.sealed(self.save, fixture):
            return True
        if fixture.get("block") and not (
                (fixture.get("unlock") and self.save.has_flag(fixture["flag"]))
                or 'barrier' in fixture):
            return True
        # NPCs and signs block; opened chests do not, closed chests do.
        # A hunting NPC is excluded here (its live tile is handled by
        # _hunter_at) so its vacated home tile doesn't stay phantom-blocked.
        n = self._town_at(x, y, include_target=True)
        if n is not None:
            return True
        if self._hunter_at(x, y) is not None:   # a roaming hunter blocks too
            return True
        ch = self._visible_chest(x, y)
        return bool(ch and not self.save.has_flag(ch['flag']))

    def _visible_chest(self, x, y):
        chest = self.map.chest_at(x, y)
        if chest and (not chest.get('hidden_until') or self.save.has_flag(chest['hidden_until'])):
            return chest
        return None

    def _block_tile(self):
        puzzle = self.map.block_puzzle
        return fieldwork.stone_position(self.save, self.map) if puzzle else None

    def _puzzle_result(self, flag, lines, speaker=None):
        """Award EXP on the solved transition only. Resolve full movesets before resuming play."""
        lead = self.save.party.lead
        amount = fieldwork.PUZZLE_XP.get(flag)
        pending = []
        if amount and lead:
            if lead.level < MAX_LEVEL:
                lines.append(f'Puzzle solved! {lead.name} gained {amount} EXP.')
            for event in lead.gain_xp(amount, self.save.flags):
                if event[0] == 'level':
                    lines.append(f'{lead.name} grew to Lv {event[1]}!')
                    audio.sfx('levelup')
                elif event[0] == 'move':
                    lines.append(f'{lead.name} learned {event[1]}!')
                elif event[0] == 'evolve':
                    self.save.dex_bond(lead.species_id)
                    lines.append(f'{event[1]} evolved into {event[2]}!')
                elif event[0] == 'learn' and event[1] not in pending:
                    pending.append(event[1])

        def offer_next():
            if not pending:
                return
            mid = pending.pop(0)
            move = MOVES[mid]
            def replace(slot):
                lead.learn_or_replace(mid, slot)
                self.app.push(DialogueState(self.app, [f"{lead.name} learned {move['name']}!"], on_done=offer_next))
            choices = [(f"Replace {MOVES[old]['name']}", lambda i=i: replace(i))
                       for i, old in enumerate(lead.moves)]
            choices.insert(0, ('Keep current moves', offer_next))
            title = f"{lead.name}: learn {move['name']}?   {move['type']} / {move['mp']} MP"
            self.app.push(ChoiceState(self.app, title, choices, on_cancel=offer_next))

        self.app.push(DialogueState(self.app, lines, speaker=speaker, on_done=offer_next if pending else None))

    def _push_block(self):
        puzzle = self.map.block_puzzle
        if self.save.has_flag(puzzle["flag"]):
            return True
        x, y = self._block_tile()
        dx, dy = _DIRV[self.facing]
        dest = x + dx, y + dy
        if (not fieldwork.within_track(puzzle, dest) or self._blocked(*dest)
                or self.map.warp_at(*dest) or dest in self.map.fixtures):
            self.app.push(DialogueState(self.app, ['The stone stops here. Try another side or use the reset switch.']))
            return True
        self.save.blocks[self.map.id] = dest
        audio.sfx('hit')
        if dest == puzzle["plate"]:
            self.save.set_flag(puzzle["flag"])
            self._puzzle_result(puzzle['flag'], ['The stone settles onto the plate. A passage opens to the north.',
                                                *quests.notify(self.save, 'flag', flag=puzzle['flag'])])
        return True

    def _begin_move(self, nx, ny, running):
        self.moving = True
        self.move_from = (self.px, self.py)
        self.move_to = (nx, ny)
        self.move_t = 0.0
        self.move_dur = (C.RUN_FRAMES if running else C.WALK_FRAMES) / C.FPS

    def _on_arrive(self, inp):
        self.companion_tile = self.move_from
        lead = self.save.party.lead
        if lead:
            lead.walk_step()
            calm = living.calm_steps(self.save)
            if calm:
                self.save.adventure['play_wait'] = calm - 1
        self.px, self.py = self.move_to
        self._sync_save()
        navigation.record_position(self.save)
        # warp?
        w = self.map.warp_at(self.px, self.py)
        if w is not None:
            self._use_warp(w)
            return
        # wild encounter?
        if self.map.is_tall(self.px, self.py):
            if self.save.party.first_healthy_index() is not None:
                import random
                if random.random() < C.ENCOUNTER_CHANCE:
                    self._start_encounter()
                    return

    def _use_warp(self, warp):
        if not navigation.unlocked(self.save, warp):
            self.app.push(DialogueState(self.app, [warp.get("locked", "It's sealed.")]))
            return
        self._start_warp(warp["to"], warp["tx"], warp["ty"], warp.get("face", self.facing))

    def _start_warp(self, map_id, tx, ty, facing):
        self._fade_warp = (map_id, tx, ty, facing)
        self.fade = 0.001  # begin fade-out

    def _do_warp(self):
        map_id, tx, ty, facing = self._fade_warp
        if map_id != self.map.id:
            self.save.adventure.pop('thread_anchor', None)
        self.map = get_map(map_id)
        self.px, self.py = tx, ty
        self.facing = facing
        self.moving = False
        self._sync_save()
        self._fade_warp = None
        self._build_hunters()
        self._entered_area()
        self._quest_event("reach", map=map_id)

    def _start_encounter(self, table=None, intro=None, derby=False, on_win=None):
        import random
        normal_walk = table is None
        if normal_walk:
            table = self.map.wild_table(self.save.night, self.sky, self.save.flags)
        roll = self.map.roll_encounter(table)
        if roll is None:
            return
        sid, lvl = roll
        foes = [Aether(sid, lvl)]
        # some areas spring "pack" encounters: a second wild foe joins the field
        dbl = getattr(self.map, "double_chance", 0.0)
        if normal_walk and dbl and len(self.save.party.members) >= 2 and random.random() < dbl:
            roll2 = self.map.roll_encounter(table)
            if roll2:
                sid2, lvl2 = roll2
                foes.append(Aether(sid2, max(1, lvl2 - 1)))
        self.app.push(BattleState(self.app, foes, kind="wild",
                                  weather=self.map.weather or self.sky, biome=self.map.biome,
                                  active_on_field=len(foes), player_on_field=min(2, len(foes)),
                                  intro_lines=intro,
                                  on_win=(on_win or self._derby_finish) if derby else on_win,
                                  on_lose=self._blackout))

    def _first_prize(self, flag, item, count, title):
        if self.save.has_flag(flag):
            return
        self.save.set_flag(flag)
        self.save.inventory.add(item, count)
        lines = [f"{title}! Received {ITEMS[item]['name']} x{count}."]
        lines += quests.notify(self.save, 'collect', item=item)
        self.app.push(DialogueState(self.app, lines))

    def _derby_finish(self, outcome):
        lines = forecast.derby_result(self.save, outcome)
        if lines and self.save.has_flag('rainbell_won') and quests.is_active(self.save, 'rainbell'):
            lines += quests.notify(self.save, 'flag', flag='rainbell_won')
        if lines:
            self.app.push(DialogueState(self.app, lines, speaker='Rainbell Derby'))

    def _quest_event(self, event, **params):
        """Fire a quest objective check and, if anything advanced, queue the
        resulting lines as a dialogue. Returns the list of messages."""
        msgs = quests.notify(self.save, event, **params)
        if msgs:
            self.app.push(DialogueState(self.app, msgs, speaker="Quest"))
        return msgs

    def _show_ending(self):
        """Roll the chosen ending after the final boss falls."""
        self.app.push(EndingState(self.app))

    def _blackout(self):
        def revive_home():
            self.save.party.heal_all()
            self.map = get_map("vale")
            self.px, self.py = 8, 8
            self.facing = "down"
            self.moving = False
            self._sync_save()
            self._build_hunters()
            self._entered_area()
        self.app.push(GameOverState(self.app, on_close=revive_home))

    # =====================================================================
    # Interaction
    # =====================================================================
    def _npc_visible(self, npc):
        if npc.get('boss') and not npc.get('stays') and self.save.has_flag(npc.get('defeat_flag', '')):
            return False
        return (not self.residents.get(id(npc), {}).get('hidden')
                and living.available(self.save, npc, self.sky))

    def _exit_label(self, warp):
        prefix = 'To ' if navigation.unlocked(self.save, warp) else 'Locked: '
        return prefix + MAP_DEFS[warp['to']]['name']

    def _nearby_exit(self):
        # Show a destination before the player has to step on the transition.
        closest = 5
        label = None
        for (x, y), warp in self.map.warps.items():
            distance = abs(x-self.px) + abs(y-self.py)
            if distance >= closest:
                continue
            fixture = self.map.fixtures.get((x, y), {})
            if (fixture.get('stonebreak') or fixture.get('secret')) and adventure.sealed(self.save, fixture):
                continue
            closest = distance
            label = self._exit_label(warp)
        return label

    def _front_interaction(self):
        x, y = self._front_tile()
        if (x, y) == self._block_tile():
            if self.save.has_flag(self.map.block_puzzle['flag']):
                return None
            return "block", None, "Push stone"
        chest = self._visible_chest(x, y)
        if chest and not self.save.has_flag(chest["flag"]):
            return "chest", chest, "Open chest"
        hunter = self._hunter_at(x, y)
        npc = hunter['npc'] if hunter else self._town_at(x, y, include_target=True)
        if npc:
            label = npc['name']
            if npc.get('name') in living.REMATCHES and self.save.has_flag(npc['defeat_flag']):
                label += '   /   Rematch'
            if npc.get('wild'):
                low, high = npc['levels']
                label += f'   Lv {low}-{high}' + ('   Rare' if npc.get('rare') else '')
            return 'npc', npc, label
        fixture = self.map.fixtures.get((x, y))
        if fixture and fixture.get('encounters') and not living.available(self.save, fixture, self.sky):
            fixture = None
        warp = self.map.warp_at(x, y)
        if warp and (not fixture or navigation.unlocked(self.save, warp)):
            return 'door', warp, self._exit_label(warp)
        if fixture and 'barrier' in fixture and not adventure.sealed(self.save, fixture):
            return None
        if fixture:
            label = fixture['name']
            if fixture.get('stonebreak') and self.save.has_flag(echo.STONEBREAK):
                label = 'Use Stonebreak'
            elif fixture.get('field_tool') and not self.save.has_flag(fixture['flag']):
                tool = fixture['field_tool']
                if self.save.has_flag(tool):
                    label = 'Use ' + fieldwork.ABILITIES[tool][0]
            elif fixture.get('learn') and not self.save.has_flag(fixture['learn']):
                label = 'Learn ' + fixture['learn_name']
            elif fixture.get('thread_anchor'):
                label = 'Anchor Bond Thread'
            elif fixture.get('thread_target'):
                label = 'Ring ' + fixture['name']
            elif 'crystal' in fixture and not self.save.has_flag(echo.LINK):
                label = 'Strike ' + label
            return 'fixture', fixture, label
        lead = self.save.party.lead
        if (self.save.show_follower and lead and self.companion_tile == (x, y)
                and not adventure.anchored(self.save, self.map.id)):
            return 'companion', lead, f'Check on {lead.name}'
        return None

    def _interact(self):
        target = self._front_interaction()
        if target is None:
            return False
        kind, obj, label = target
        if kind == 'companion':
            self._companion(obj)
            return True
        if kind == "chest":
            chest = obj
            self.save.inventory.add(chest["item"], chest["qty"])
            self.save.set_flag(chest["flag"])
            name = ITEMS[chest["item"]]["name"]
            qty = chest["qty"]
            extra = f" x{qty}" if qty > 1 else ""
            item_id = chest["item"]
            lines = [f"You found {name}{extra}!"]
            if item_id == "sigil_shard":
                lines.append(ITEMS[item_id]["desc"])
            self.app.push(DialogueState(
                self.app, lines, on_done=lambda iid=item_id: self._quest_event("collect", item=iid)))
            return True

        if kind == "npc":
            if obj.get("sign"):
                self.app.push(DialogueState(self.app, obj["lines"], speaker=label))
                return True
            return self._talk(obj)
        if kind == "door":
            self._use_warp(obj)
            return True
        if kind == "block":
            return self._push_block()
        return self._use_fixture(obj)

    def _companion(self, lead):
        def speak(lines):
            self.app.push(DialogueState(self.app, lines, speaker=lead.name))

        def scout():
            lines = []
            for r in self.residents.values():
                npc = r['npc']
                if npc.get('wild') and self._npc_visible(npc):
                    direction = self._ai.facing_toward(self.px, self.py, r['x'], r['y'])
                    where = {'up': 'north', 'down': 'south', 'right': 'east', 'left': 'west'}[direction]
                    hint = 'Walk slowly.' if npc.get('behavior') == 'shy' else 'Try standing nearby.'
                    lines.append(f"{lead.name} hears {npc['name']} to the {where}. {hint}")
            speak(lines or [f'{lead.name} hears no roaming Aethers here right now. Try a different sky or time of day.'])

        def greet():
            speak([greeting(lead, self.save.night),
                   f'{lead.personality}   /   Friendship {lead.friendship} of 100   /   {lead.steps} steps together'])

        calm = living.calm_steps(self.save)
        play = f'Calm trail   /   {calm} steps left' if calm else 'Play together   /   Calm shy Aethers'
        self.app.push(ChoiceState(self.app, lead.name + '   /   Trail partner', [
            ('Check in', greet), ('Scout for roaming Aethers', scout),
            (play, lambda: speak(living.play(self.save))), ('Leave', lambda: None)]))

    def _vane(self, fixture):
        def listen():
            known = self.save.has_flag(fixture['flag'])
            lines = living.listen(self.save, fixture, self.sky, forecast.name(fixture['vane']))
            if not known and self.save.has_flag(fixture['flag']):
                audio.sfx({'rain': 'echo_west', 'sun': 'echo_heart', 'storm': 'echo_east'}[fixture['vane']])
            self.app.push(DialogueState(self.app, lines, speaker=fixture['name']))

        def wait(clock):
            self.save.world_clock = clock
            self._refresh_conditions()

        choices = [('Listen with your partner', listen)]
        skies = dict.fromkeys(sky for _, sky in forecast.SKIES[self.map.id] if sky)
        for sky in skies:
            tick = forecast.next_phase(self.map.id, self.save.world_clock, sky)
            choices.append(('Wait for ' + forecast.name(sky), lambda t=tick: wait(t)))
        choices += [('Wait for nightfall', lambda: wait(140)), ('Wait for dawn', lambda: wait(0)),
                    ('Leave', lambda: None)]
        title = f"{fixture['name']}  /  {forecast.name(self.sky)} now  /  Needs {forecast.name(fixture['vane'])}"
        self.app.push(ChoiceState(self.app, title, choices))

    def _practice(self, fixture):
        def rest():
            self.save.party.heal_all()
            self.app.push(DialogueState(self.app, ['Your team is rested and ready.']))

        def spar(team):
            if self.save.party.first_healthy_index() is None:
                rest()
                return
            self.app.push(BattleState(
                self.app, [Aether(sid, lv) for sid, lv in team], kind='trainer',
                opponent_name=fixture.get('region', 'Rootsong') + ' practice', biome=self.map.biome,
                active_on_field=2, player_on_field=2, on_lose=rest,
                intro_lines=['A pair of echoes answers the sign. Practice together for EXP!']))

        choices = [(f'Lv {team[0][1]}   {label}', lambda t=team: spar(t))
                   for label, team in fixture['practice']]
        def tips():
            self.app.push(DialogueState(self.app, fixture['tips'], speaker='Practice tips'))

        choices.extend([('Rest your team', rest), ('Who earns EXP? / Training tips', tips),
                        ('Leave', lambda: None)])
        self.app.push(ChoiceState(self.app, 'Practice doubles  /  EXP only, no bonding', choices))

    def _use_fixture(self, fixture):
        if fixture.get('vane'):
            self._vane(fixture)
            return True
        if fixture.get('practice'):
            self._practice(fixture)
            return True
        if fixture.get('field_tool'):
            changed, lines = fieldwork.activate(self.save, fixture)
            if changed:
                audio.sfx('echo_heart')
            self._puzzle_result(changed, lines, fixture['name'])
            return True
        if fixture.get('relay_hint'):
            def read(lines):
                self.app.push(DialogueState(self.app, lines, speaker=fixture['name']))
            if self.save.has_flag(echo.LINK):
                read([echo.hint(self.save)])
            else:
                self.app.push(ChoiceState(self.app, fixture['name'], [
                    ('Read the inscription', lambda: read(fixture['lines'])),
                    ('Ask for one hint', lambda: read([echo.hint(self.save)])),
                    ('Leave', lambda: None)]))
            return True
        if fixture.get('stonebreak'):
            lines = (adventure.breakrock(self.save, fixture)
                     if fixture.get('ability') == 'stonebreak'
                     else echo.stonebreak(self.save, fixture))
            if lines and self.save.has_flag(fixture['flag']):
                audio.sfx('hit')
                self._shatter = (fixture['x'], fixture['y'], pygame.time.get_ticks())
            if lines:
                self.app.push(DialogueState(self.app, lines, speaker='Stonebreak'))
            return True
        if fixture.get('learn'):
            if fixture.get('need_flag') and not self.save.has_flag(fixture['need_flag']):
                self.app.push(DialogueState(self.app, fixture.get('lines', []), speaker=fixture['name']))
                return True
            lines = adventure.learn_tool(self.save, fixture['learn'], fixture['learn_name'])
            lines.extend(fixture.get('after', ()))
            self.app.push(DialogueState(self.app, lines, speaker=fixture['name']))
            return True
        if fixture.get('thread_anchor'):
            if not self.save.has_flag(adventure.BOND_THREAD):
                self.app.push(DialogueState(self.app, ['The ring is cold. Learn Bond Thread in the mill first.'], speaker=fixture['name']))
            elif fixture.get('need_flag') and not self.save.has_flag(fixture['need_flag']):
                self.app.push(DialogueState(self.app, ['Raise the first bridge to wake this ring.'], speaker=fixture['name']))
            elif not self.save.party.lead:
                self.app.push(DialogueState(self.app, ['Bring a rested companion to hold the ring.'], speaker=fixture['name']))
            else:
                lines = adventure.toggle_thread(self.save, self.map.id, (fixture['x'], fixture['y']))
                self.app.push(DialogueState(self.app, lines, speaker=fixture['name']))
            return True
        if fixture.get('thread_target'):
            flag = fixture['flag']
            solved = self.save.has_flag(flag)
            lines = adventure.use_target(self.save, self.map.id, (self.px, self.py), fixture)
            self._puzzle_result(flag if not solved and self.save.has_flag(flag) else None, lines, fixture['name'])
            return True
        if 'crystal' in fixture:
            solved = self.save.has_flag(echo.LINK)
            lines = echo.strike(self.save, fixture['crystal'])
            if lines and not solved:
                for note in echo.LIGHTS:
                    audio.sfx(note)
            else:
                audio.sfx(fixture['lit_flag'])
            if lines:
                self._puzzle_result(None if solved else echo.LINK, lines, 'Echo Cut')
            return True
        if fixture.get('derby'):
            self.app.push(forecast.PierBoard(self.app, self._refresh_conditions))
            return True
        if fixture.get('sanctuary'):
            self.app.push(SanctuaryState(self.app))
            return True
        if "talk_to" in fixture:
            npc = next(n for n in self.map.npcs if n["name"] == fixture["talk_to"])
            return self._talk(npc)
        flag = fixture.get("flag")
        lit = fixture.get("lit_flag") or flag
        need_flag = fixture.get("need_flag")
        need_quest = fixture.get("need_quest")
        lines = fixture.get("lines", [])
        if lit and self.save.has_flag(lit):
            lines = fixture.get("after", [f"The {fixture['name']} is already lit."])
        elif ((need_flag and not self.save.has_flag(need_flag))
              or (need_quest and quests.status(self.save, need_quest) == quests.NOT_STARTED)):
            self.app.push(DialogueState(self.app, lines, speaker=fixture["name"]))
            return True
        elif fixture.get('companion'):
            lead = self.save.party.lead
            needed = fixture.get('friendship', 0)
            if not lead:
                lines = ['Bring a healthy companion.']
            elif lead.friendship < needed:
                lines = [f'Your lead needs {needed} friendship. Walk together or share a Trail Treat in its profile.']
            else:
                before = lead.friendship
                lead.befriend('quest')
                self.save.set_flag(flag)
                lines = [fixture['success'].format(name=lead.name),
                         f'{lead.name} gained {lead.friendship-before} friendship.' if before < 100 else 'Your bond is unbreakable.',
                         *quests.notify(self.save, 'flag', flag=flag)]
        elif fixture.get("encounters"):
            if self.save.party.first_healthy_index() is None:
                lines = ["Bring a rested Aether before you cast a line."]
            else:
                table = self.map.fishing_table(fixture, self.sky)
                derby = self.map.id == 'saltwind' and self.sky == 'rain'
                def landed(outcome):
                    if outcome == 'caught':
                        self._first_prize(*fixture['catch_prize'], 'First bond at ' + fixture['name'])
                prize = landed if fixture.get('catch_prize') else None
                self.app.push(FishingState(self.app, lambda: self._start_encounter(
                    table, ["The line pulls taut. A wild Aether bites!"], derby, prize), derby))
                return True
        elif fixture.get("signal_game"):
            self.app.push(SignalGame(self.app))
            return True
        elif fixture.get("reset_block"):
            if self.save.has_flag(self.map.block_puzzle['flag']):
                lines = ['The stone is locked in place. The passage will stay open.']
            elif (self.px, self.py) == self.map.block_puzzle['start']:
                lines = ['Step off the starting tile before resetting the stone.']
            else:
                self.save.blocks.pop(self.map.id, None)
        elif fixture.get("find"):
            if self.save.luck < fixture.get("min_luck", 0):
                lines = ["Something glints beneath the surface. Look again with higher Luck."]
            else:
                self.save.inventory.add(fixture["find"])
                self.save.set_flag(flag)
                lines = [fixture["success"], *quests.notify(self.save, "collect", item=fixture["find"]),
                         *quests.notify(self.save, "flag", flag=flag)]
        elif flag:
            key = fixture.get("unlock")
            if not key or self.save.inventory.has(key):
                if key:
                    self.save.inventory.remove(key)
                self.save.set_flag(flag)
                lines = [fixture["success"], *quests.notify(self.save, "flag", flag=flag)]
                if flag in fieldwork.PUZZLE_XP:
                    self._puzzle_result(flag, lines, fixture['name'])
                    return True
        elif fixture.get("heal"):
            self.save.party.heal_all()
            if fixture.get("rest_at"):
                self.save.world_clock = 145.0 if fixture["rest_at"] == "night" else 0.0
                self._refresh_conditions()
        self.app.push(DialogueState(self.app, lines, speaker=fixture["name"]))
        return True

    def _react_lines(self, npc):
        """If the NPC has stat-gated reactions and the player meets one, return its
        lines (granting any one-time gift). Otherwise return None."""
        save = self.save
        for r in npc.get("reactions", []):
            stat = r.get("stat")
            if stat and getattr(save, stat, 0) < r.get("min", 0):
                continue
            once = r.get("once")
            if once and save.has_flag(once):
                continue
            lines = list(r.get("lines", []))
            gave = []
            if r.get("give"):
                it, qty = r["give"]
                save.inventory.add(it, qty)
                gave.append(ITEMS[it]["name"] + (f" x{qty}" if qty > 1 else ""))
            if r.get("coin"):
                save.money += r["coin"]
                gave.append(f"{r['coin']} coin")
            if once and gave:
                save.set_flag(once)
            if gave:
                lines.append("(Received " + ", ".join(gave) + "!)")
            return lines
        return None

    def _offer_quests(self, npc):
        """Start any quests this NPC offers; returns queued quest-start lines."""
        msgs = []
        for qid in npc.get("offers", []):
            if not quests.can_offer(self.save, qid):
                continue
            started = quests.start(self.save, qid)
            if started:
                msgs += started
                if qid == 'root_song':
                    self.save.set_flag('root_song_started')
                    self.save.set_flag(adventure.VERDANT_ENTRY)
                    msgs += quests.notify(self.save, 'flag', flag=adventure.VERDANT_ENTRY)
        return msgs

    def _rematch(self, npc):
        name = npc['name']

        def recover():
            self.save.party.heal_all()
            self.app.push(DialogueState(self.app, ['Good effort. Your team is rested. Try again anytime!'], speaker=name))

        def fight(bout):
            if not self.save.party.lead:
                recover()
                return
            label, level, slots, species, prize = bout
            def won(outcome):
                if outcome == 'win':
                    self._first_prize(living.clear_key(label), prize, 1, 'First win: ' + label)
            self.app.push(BattleState(
                self.app, [Aether(sid, level) for sid in species], kind='trainer', opponent_name=name,
                trainer=npc['pal'], biome=self.map.biome, weather=self.map.weather or self.sky,
                active_on_field=slots, player_on_field=slots, on_win=won, on_lose=recover))

        choices = []
        for bout in living.REMATCHES[name]:
            label, level, slots, _, prize = bout
            note = 'EXP' if self.save.has_flag(living.clear_key(label)) else ITEMS[prize]['name']
            mode = 'Doubles' if slots == 2 else 'Singles'
            choices.append((f'Lv {level}  {label} / {mode} / {note}', lambda b=bout: fight(b)))
        choices.append(('Leave', lambda: None))
        self.app.push(ChoiceState(self.app, name + '   /   Rematch  -  first win earns an item', choices))

    def _talk(self, npc):
        save = self.save
        name = npc.get("name", "")

        if npc.get('wild'):
            if not self._npc_visible(npc):
                return False
            if save.party.first_healthy_index() is None:
                self.app.push(DialogueState(self.app, ['Your partner needs to be rested before you approach.'], speaker=name))
                return True
            self._start_encounter(
                [(npc['creature'], 1, *npc['levels'])], npc['lines'],
                on_win=lambda outcome: self.save.set_flag(adventure.visible_key(npc))
                if outcome == 'caught' else None,
            )
            return True

        # trainer / boss battle not yet won
        if npc.get("battle") and not save.has_flag(npc.get("defeat_flag", "")):
            lineup = adventure.guardian_team(save, npc) if npc.get('boss') else npc['battle']

            def start_battle():
                if save.party.first_healthy_index() is None:
                    self.app.push(DialogueState(self.app, ["Bring a rested Aether before you accept a challenge."], speaker=name))
                    return
                team = [Aether(sid, lv) for sid, lv in lineup]
                # The guardian forms normally learn their first moves above Lv 30.
                if npc.get('guardian_moves'):
                    for foe in team:
                        foe.moves = list(npc['guardian_moves'])
                kind = "boss" if npc.get("boss") else "trainer"
                robber_id = npc.get("robber")   # set => this trainer robs on a win

                def on_win(outcome):
                    save.set_flag(npc["defeat_flag"])
                    lines = list(npc.get("win_lines", []))
                    # a robber returns everything it stole when finally beaten
                    if robber_id and save.has_stash(robber_id):
                        save.recover_stash(robber_id)
                        lines += list(npc.get("recover_lines",
                                              ["Your stolen items and Aethers are returned!"]))
                    # progress existing quests first, then surface any new offers
                    lines += quests.notify(save, "defeat", flag=npc["defeat_flag"])
                    lines += quests.notify(save, "talk", who=name)
                    lines += self._offer_quests(npc)
                    after = self._show_ending if npc.get("credits") else None
                    if lines:
                        self.app.push(DialogueState(self.app, lines, speaker=name,
                                                    on_done=after))
                    elif after:
                        after()

                def on_lose():
                    if robber_id:
                        save.rob(robber_id)
                    self._blackout()

                self.app.push(BattleState(
                    self.app, team, kind=kind, opponent_name=name,
                    reward=npc.get("reward", 0), trainer=npc.get("pal"),
                    weather=self.map.weather or self.sky, biome=self.map.biome,
                    active_on_field=npc.get("active", 1),
                    player_on_field=npc.get("player_active", min(2, npc.get("active", 1))),
                    on_win=on_win, on_lose=on_lose))
            pre = self._react_lines(npc) or npc["lines"]
            def after_challenge():
                if npc.get('boss'):
                    levels = ' / '.join(f'Lv {level}' for _, level in lineup)
                    self.app.push(ChoiceState(self.app, f'{name}   {levels}', [
                        ('Accept challenge', start_battle), ('Come back later', lambda: None)]))
                    return
                parley = npc.get("parley")
                if parley and save.charisma >= parley["min"] and not save.has_stash(npc.get("robber")):
                    def settle():
                        save.set_flag(npc["defeat_flag"])
                        save.set_flag("bandit_spared")
                        save.kindness += 2
                        self.app.push(DialogueState(self.app, parley["lines"], speaker=name))
                    self.app.push(ChoiceState(self.app, "How will you answer?", [
                        ("Ask the bandit to stand down", settle), ("Accept the challenge", start_battle)]))
                else:
                    start_battle()
            if npc.get('training_hint'):
                pre = [*pre, npc['training_hint']]
            self.app.push(DialogueState(self.app, pre, speaker=name, on_done=after_challenge))
            return True

        # mentor: hand out a starter the first time
        if npc.get("script") == "starter" and not save.started:
            def after_intro():
                self.app.push(StarterState(self.app, on_choose=self._grant_starter(npc)))
            self.app.push(DialogueState(self.app, npc["lines"], speaker=name, on_done=after_intro))
            return True

        # shopkeeper
        if npc.get("shop"):
            def open_shop():
                stock = npc["shop"]
                self.app.push(ShopState(self.app, title=name if npc.get('trail') else self.map.name,
                                        stock=None if stock is True else stock))
            greet = self._react_lines(npc) or npc["lines"]
            self.app.push(DialogueState(self.app, greet, speaker=name, on_done=open_shop))
            return True

        # plain talk (mentor after starter heals; trainers show their win lines)
        lines = list(npc.get("lines", []))
        if npc.get("defeat_flag") and save.has_flag(npc["defeat_flag"]) and npc.get("win_lines"):
            lines = list(npc["win_lines"])
        if npc.get("script") == "starter" and save.started:
            save.party.heal_all()
            lines = list(npc.get("win_lines", npc["lines"]))
        elif npc.get("heal"):
            save.party.heal_all()
        # stat-driven reactions (townsfolk only; defeated trainers keep their win lines)
        if not npc.get("battle"):
            reacted = self._react_lines(npc)
            if reacted is not None:
                lines = reacted
        story = npc.get("story")
        if story and save.has_flag(story["need_flag"]):
            qid = story["offer"]
            if quests.is_done(save, qid):
                lines = story["done"]
            else:
                obj = quests.current_objective(save, qid)
                if obj and obj.get("who") == name:
                    lines = list(story["report"])
                elif obj and obj.get("kind") == "defeat":
                    lines = ["All three lanterns are lit. The Tidevault entrance is at the north end of the landing."]
                else:
                    lines = list(story["active"])
                lines += quests.start(save, qid) or []
        if npc.get('bridge_lines') and save.has_flag(adventure.MILL_BRIDGE):
            lines = list(npc['bridge_lines']) + lines
        if name == "Scholar Aldo" and dex.is_complete(save):
            save.set_flag("catalog_complete")
            lines += quests.notify(save, "flag", flag="catalog_complete")
        if npc.get("heal") and save.started and not save.has_flag("first_clinic_visit"):
            save.set_flag("first_clinic_visit")
            save.kindness += 1
        if npc.get("parley") and save.has_flag("bandit_spared"):
            lines = ["I’m keeping to my side of our bargain. The route stays open."]
        if npc.get('report'):
            qid = npc['offers'][0]
            objective = quests.current_objective(save, qid) or {}
            if quests.is_done(save, qid) or objective.get('who') == name:
                lines = list(npc['report'])
            elif npc.get('teaches'):
                ability = npc['teaches']
                if quests.can_offer(save, qid) and not save.has_flag(ability):
                    lines = list(npc['lesson']) + adventure.learn_tool(save, ability, fieldwork.ABILITIES[ability][0])
                elif objective:
                    lines = [objective['text']]
                elif save.has_flag(adventure.ROOT_GUARDIAN):
                    lines = ['Bring a rested partner to learn Vinecall.']
            elif qid == 'root_song' and not quests.can_offer(save, qid):
                lines = ['Ask Miller Toma at Hushwater Mill about the trail here, then report back to me.']
            elif not quests.can_offer(save, qid):
                lines = ['Do you have a partner yet? Ask Mentor Wren in Vale.' if not save.party.lead
                         else 'I heard a Pebblit crying at the clinic. Is it all right?']
        if name == 'Tavi' and quests.is_done(save, 'tavi_shoalfin'):
            if save.has_flag('rainbell_won'):
                lines = ['That blue looks like the sea just after the rain! Your Rainbell coat is in the Wardrobe.',
                         'Come back for more prizes. Every pair of rainy pier bonds counts.']
            else:
                lines = ['I stitched a coat the color of the sea. Two rainy pier bonds and it is yours!',
                         'The blue fish board west of the pier lets you wait for rain. A gale is too rough for stamps.']
        elif name == 'Fisher Pell' and self.sky == 'rain':
            lines.insert(0, 'Listen to those raindrops! In Saltwind, Finnow rise to meet them right beside the pier.')
        elif name == 'Kid' and save.night:
            lines = ['If I catch a Voltkit, I can read under the covers without lighting a lamp!']
        elif name == 'Villager' and self.sky == 'sun':
            lines = ['Tomas keeps his shop cool in the midday sun. That is why I take the long way past it.']
        story_lines = living.local_story(save, name)
        if story_lines:
            lines = story_lines + lines if name in ('Fisher Pell', 'Miller Apprentice') else story_lines
        # quest givers + talk objectives
        lines += self._offer_quests(npc)
        lines += quests.notify(save, "talk", who=name)
        if name == 'Tavi' and 'tavi_shoalfin' in save.quests:
            lines.append('Try the rings north of the long Breakwater boardwalk, or the lily pool in Verdant Hollow after the pump runs.')
            if quests.is_done(save, 'tavi_shoalfin') and 'rainbell' not in save.quests:
                lines.append('Come talk to me again if you want to enter the Rainbell Derby!')
        after = None
        if npc.get('card_upgrade'):
            def after():
                self.app.push(CardUpgradeState(self.app))
        elif name in living.REMATCHES and save.has_flag(npc['defeat_flag']):
            def after():
                self._rematch(npc)
        self.app.push(DialogueState(self.app, lines, speaker=name, on_done=after))
        return True

    def _grant_starter(self, npc):
        def cb(species_id):
            from .data import SPECIES
            self.save.party.add(make_starter(species_id))
            self.save.started = True
            self.save.dex_bond(species_id)
            for it, n in npc.get("gives", []):
                self.save.inventory.add(it, n)
            if npc.get("gives_flag"):
                self.save.set_flag(npc["gives_flag"])
            sp = SPECIES[species_id]["name"]
            lines = [
                f"A fine choice - {sp} already trusts you.",
                "Take these Bond Cards. You can throw one at any HP, but a weakened Aether bonds more easily.",
                "If you find a Sigil Shard, bring it and a Bond Card back to me. I'll refine it into a Prime Card.",
                "Leave Vale to the east, then head north from Whisper Route. Open your atlas with G or View to follow the trail.",
                "Turn toward your partner and press Z or A to scout for roaming Aethers. Walk slowly near shy ones.",
            ]
            # begin the main quest (its first objective, got-starter, is already
            # satisfied, so start() also advances past it). Surface its lines.
            started = quests.start(self.save, quests.MAIN_QUEST_ID)
            if started:
                lines += started
            self.app.push(DialogueState(self.app, lines, speaker=npc.get("name", "Mentor")))
        return cb

    # =====================================================================
    # Update
    # =====================================================================
    def _held_dir(self, inp):
        for d in ("up", "down", "left", "right"):
            if inp.down(d):
                return d
        return None

    # ----- active-hunting trainers (#8) -----
    def _hunter_move_blocked(self, h, x, y):
        """Collision for a hunter stepping to (x, y): walls, other NPCs, other
        hunters, closed chests, and the player's own tile all block."""
        if not self.map.tile_walkable(x, y):
            return True
        if (self.map.warp_at(x, y) or self._town_at(x, y, include_target=True) is not None
                or self.map.fixtures.get((x, y), {}).get("block")):
            return True
        ch = self.map.chest_at(x, y)
        if ch is not None and not self.save.has_flag(ch["flag"]):
            return True
        other = self._hunter_at(x, y)
        if other is not None and other is not h:
            return True
        return False

    def _update_hunters(self, dt):
        """Advance roaming/chasing trainers. On sight a trainer turns to face the
        player and raises a "!" alert; after a short beat it speaks, then closes
        in for the battle on contact. Returns True while a trainer is mid-beat so
        the caller can keep the player frozen until the alert fires (#8)."""
        if not self._hunters or self.moving or self._fade_warp is not None:
            return False
        for h in list(self._hunters.values()):
            npc = h["npc"]
            if self.save.has_flag(npc.get("defeat_flag", "")):
                continue
            # mid "!" beat: hold still, then fire the alert dialogue when it ends
            if h["exclaim"] > 0:
                h["exclaim"] = max(0.0, h["exclaim"] - dt)
                if h["exclaim"] <= 0:
                    self.app.push(DialogueState(
                        self.app, [npc["hunt"].get("alert", "Hey! You there - hold it!")],
                        speaker=npc.get("name", "")))
                return True
            sight = npc["hunt"].get("sight", 4)
            # spot the player? turn to face them and raise the alert
            if not h["chasing"] and self._ai.in_sight_cone(
                    h["x"], h["y"], h["facing"], self.px, self.py, sight):
                h["chasing"] = True
                h["facing"] = self._ai.facing_toward(h["x"], h["y"], self.px, self.py)
                h["exclaim"] = _EXCLAIM_TIME
                return True
            if not h["chasing"]:
                continue
            # contact: adjacent to the player -> battle
            if abs(h["x"] - self.px) + abs(h["y"] - self.py) <= 1:
                h["facing"] = self._ai.facing_toward(h["x"], h["y"], self.px, self.py)
                self._start_hunter_battle(npc)
                return True
            # otherwise step toward the player on a movement cooldown
            h["cd"] = max(0.0, h["cd"] - dt)
            if h["cd"] > 0:
                continue
            dx, dy = self._ai.step_toward(h["x"], h["y"], self.px, self.py)
            h["facing"] = self._ai.facing_toward(h["x"], h["y"], self.px, self.py)
            nx, ny = h["x"] + dx, h["y"] + dy
            if not self._hunter_move_blocked(h, nx, ny):
                h["x"], h["y"] = nx, ny
            h["cd"] = npc["hunt"].get("speed", 0.18)
        return False

    def _start_hunter_battle(self, npc):
        # face the player and route through the normal trainer-battle flow
        self.facing = self._ai.facing_toward(self.px, self.py, npc["x"], npc["y"])
        self._talk(npc)

    def update(self, inp, dt):
        self.anim_t += dt
        self.save.world_clock = (self.save.world_clock + dt) % 240
        self.report_time = max(0, self.report_time - dt)
        if (self._last_night != self.save.night or
                self.sky != forecast.outlook(self.map.id, self.save.world_clock)[0]):
            self._refresh_conditions()
        if self.turn_cd > 0:
            self.turn_cd = max(0.0, self.turn_cd - dt)

        # warp fade handling
        if self._fade_warp is not None:
            self.fade = min(1.0, self.fade + dt * 6.0)
            if self.fade >= 1.0:
                self._do_warp()
            return
        if self.fade > 0:
            self.fade = max(0.0, self.fade - dt * 6.0)

        routines.advance(self, dt, self.moving and self.move_dur == C.RUN_FRAMES / C.FPS)

        # roaming/hunting trainers advance whether or not the player is moving;
        # skip while moving so a battle never triggers mid-tween
        if not self.moving:
            if self._update_hunters(dt):
                return   # a trainer is mid "!" beat — hold the player still

        if self.moving:
            self._atlas_requested |= inp.pressed('map')
            self.move_t += dt
            if self.move_t >= self.move_dur:
                self.moving = False
                self._on_arrive(inp)
                if self._atlas_requested:
                    self._atlas_requested = False
                    if self._fade_warp is None and self.app.stack[-1] is self:
                        self.app.push(AtlasState(self.app))
                    return
                # chain into next step if still holding a direction
                if not self.moving and self._fade_warp is None and self.app.stack[-1] is self:
                    d = self._held_dir(inp)
                    if d and self.facing == d:
                        nx, ny = self.px + _DIRV[d][0], self.py + _DIRV[d][1]
                        if not self._blocked(nx, ny):
                            self._begin_move(nx, ny, inp.down("run"))
            return

        # idle: menu / interact / start moving
        if inp.pressed('map'):
            self._sync_save()
            self.app.push(AtlasState(self.app))
            return
        if inp.pressed("start") or inp.pressed("menu"):
            self._sync_save()
            self.app.push(PauseMenuState(self.app))
            return
        if inp.pressed("confirm"):
            if self._interact():
                return

        d = self._held_dir(inp)
        if d:
            if self.facing != d:
                self.facing = d
                self.turn_cd = 0.09
            elif self.turn_cd <= 0:
                nx, ny = self.px + _DIRV[d][0], self.py + _DIRV[d][1]
                if not self._blocked(nx, ny):
                    self._begin_move(nx, ny, inp.down("run"))

    # =====================================================================
    # Draw
    # =====================================================================
    def _player_pixel(self):
        if self.moving:
            t = min(1.0, self.move_t / self.move_dur)
            fx, fy = self.move_from
            tx, ty = self.move_to
            x = (fx + (tx - fx) * t) * C.TILE
            y = (fy + (ty - fy) * t) * C.TILE
        else:
            x = self.px * C.TILE
            y = self.py * C.TILE
        return x, y

    def _follower(self):
        lead = self.save.party.lead
        if not (lead and self.save.show_follower):
            return None
        anchor = adventure.anchor_position(self.save, self.map.id)
        if anchor:
            x, y = anchor
            if (x, y) != (self.px, self.py):
                direction = self._ai.facing_toward(x, y, self.px, self.py)
                return y*C.TILE, x*C.TILE, 'partner', lead, (direction, 0)
        if not self.companion_tile:
            return None
        x, y = self.companion_tile
        if self._blocked(x, y) or abs(self.px-x)+abs(self.py-y) != 1:
            return None
        direction = self._ai.facing_toward(x, y, self.px, self.py)
        t = min(1.0, self.move_t/self.move_dur) if self.moving else 0
        pose = 1+lead.steps%2 if 0.1 < t < 0.92 else 0
        return ((y+(self.py-y)*t)*C.TILE, (x+(self.px-x)*t)*C.TILE,
                'partner', lead, (direction, pose))

    def _camera(self, ppx, ppy):
        cam_x = int(ppx + C.TILE / 2 - C.VIEW_W_PX / 2)
        cam_y = int(ppy + C.TILE / 2 - C.VIEW_H_PX / 2)
        cam_x = max(0, min(cam_x, max(0, self.map.w * C.TILE - C.VIEW_W_PX)))
        cam_y = max(0, min(cam_y, max(0, self.map.h * C.TILE - C.VIEW_H_PX)))
        return cam_x, cam_y

    def _draw_exclaim(self, surf, cx, head_y):
        """A '!' alert bubble above a trainer that just spotted the player (#8).
        Drawn on the world surface so it scales with the chunky map pixels."""
        w, hh = 12, 14
        x, y = cx - w // 2, head_y - hh
        pygame.draw.rect(surf, C.NEAR_BLACK, (x - 1, y - 1, w + 2, hh + 2), border_radius=4)
        pygame.draw.rect(surf, C.WHITE, (x, y, w, hh), border_radius=3)
        pygame.draw.polygon(surf, C.NEAR_BLACK,
                            [(cx - 3, y + hh - 1), (cx + 3, y + hh - 1), (cx, y + hh + 4)])
        pygame.draw.polygon(surf, C.WHITE,
                            [(cx - 2, y + hh - 1), (cx + 2, y + hh - 1), (cx, y + hh + 2)])
        pygame.draw.rect(surf, C.RED, (cx - 1, y + 3, 2, 6))     # the stroke
        pygame.draw.rect(surf, C.RED, (cx - 1, y + 10, 2, 2))    # the dot

    def _draw_exits(self, world, cam_x, cam_y):
        for (x, y), warp in self.map.warps.items():
            # Authored arches and rubble already have their own state-dependent art.
            if (x, y) in self.map.fixtures:
                continue
            sx, sy = x*C.TILE - cam_x, y*C.TILE - cam_y
            if not (-C.TILE < sx < world.get_width() and -C.TILE < sy < world.get_height()):
                continue
            tile = self.map.char_at(x, y)
            if tile == 'd' and self.map.buildings:
                continue  # keep the painted storefront and doorstep
            if tile == 'e':
                art = world_art.trail_exit('down')
            elif tile == 'd' or (0 < x < self.map.w - 1 and 0 < y < self.map.h - 1):
                art = world_art.prop('arch', navigation.unlocked(self.save, warp))
            else:
                direction = ('left' if x == 0 else 'right' if x == self.map.w-1 else
                             'up' if y == 0 else 'down')
                art = world_art.trail_exit(direction)
            world.blit(art, (sx, sy))

    def draw(self, screen):
        if getattr(self, "_world", None) is None:
            self._world = pygame.Surface((C.VIEW_W_PX, C.VIEW_H_PX))
        world = self._world
        ppx, ppy = self._player_pixel()
        cam_x, cam_y = self._camera(ppx, ppy)
        self.map.draw(world, cam_x, cam_y)
        self._draw_exits(world, cam_x, cam_y)
        if self.map.id == 'echo_cut':
            world_art.relay_inlay(world, cam_x, cam_y, echo.lights(self.save), self.anim_t)
        tile = C.TILE
        frame = (pygame.time.get_ticks() // 180) % 4
        if self.map.id == 'verdant_village' and self.save.has_flag(fieldwork.PUMP):
            for x, y in ((18,5), (21,5), (22,6), (19,7), (21,7)):
                world.blit(world_art.prop('lily', True, (frame+x)%4), (x*tile-cam_x, y*tile-cam_y))
        if self.map.id == 'wickroot':
            world_art.conduit(world, cam_x, cam_y, [(3,8), (8,8), (13,8)], self.save.has_flag(fieldwork.WEST))
            world_art.conduit(world, cam_x, cam_y, [(8,8), (8,3)], self.save.has_flag(fieldwork.EAST))
        elif self.map.id == 'coilworks':
            puzzle = self.map.block_puzzle
            world_art.conduit(world, cam_x, cam_y, [puzzle['start'], (11,10), puzzle['plate']],
                               self.save.has_flag(puzzle['flag']))
        for (x, y), flag in self.map.bridges.items():
            world.blit(world_art.prop('field_bridge', self.save.has_flag(flag)),
                       (x*tile-cam_x, y*tile-cam_y))
        anchor = adventure.anchor_position(self.save, self.map.id)
        if anchor:
            ax, ay = anchor
            start = ax*tile+tile//2-cam_x, ay*tile+tile//2-cam_y
            end = ppx+tile//2-cam_x, ppy+tile//2-cam_y
            aligned = any(f.get('thread_target') and not self.save.has_flag(f['flag'])
                          and adventure.thread_passes(anchor, (self.px, self.py), pos)
                          for pos, f in self.map.fixtures.items())
            pygame.draw.line(world, '#29434f', start, end, 3)
            pygame.draw.line(world, '#ffe189' if aligned else '#a1ffdf', start, end)

        dest, trail, _ = self._tracked_route()
        for tx, ty in trail[1:]:
            cx = tx*C.TILE + C.TILE//2 - cam_x
            cy = ty*C.TILE + C.TILE//2 - cam_y
            world_art._diamond(world, C.NEAR_BLACK, cx, cy, 3, 3)
            world_art._diamond(world, C.GOLD, cx, cy, 2, 2)

        # Allow a sprite or alert to extend past its tile before culling it.
        margin = 2 * tile
        visible = pygame.Rect(cam_x - margin, cam_y - margin,
                              world.get_width() + 2*margin, world.get_height() + 2*margin)
        drawables = [(ppy, ppx, "player", None, None)]
        follower = self._follower()
        if follower:
            drawables.append(follower)
        puzzle = self.map.block_puzzle
        if puzzle:
            bx, by = self._block_tile()
            drawables.append((by * tile, bx * tile, "puzzle", "block", None))
            gx, gy = puzzle["gate"]
            if not self.save.has_flag(puzzle['flag']):
                drawables.append((gy * tile, gx * tile, "puzzle", "seal", None))
            sx, sy = puzzle["plate"]
            world.blit(world_art.prop("plate", self.save.has_flag(puzzle["flag"])),
                       (sx * tile - cam_x, sy * tile - cam_y))
        for ch in self.map.chests:
            if ch.get('hidden_until') and not self.save.has_flag(ch['hidden_until']):
                continue
            x, y = ch["x"] * tile, ch["y"] * tile
            if visible.collidepoint(x, y):
                drawables.append((y, x, "chest", ch, None))
        for (tx, ty), fixture in self.map.fixtures.items():
            if fixture.get('encounters') and not living.available(self.save, fixture, self.sky):
                continue
            x, y = tx * tile, ty * tile
            if fixture.get("art") and visible.collidepoint(x, y):
                if ('barrier' in fixture and not (echo.sealed(self.save, fixture)
                                                   or adventure.sealed(self.save, fixture))
                        and (tx, ty) not in self.map.warps):
                    continue
                drawables.append((y, x, "fixture", fixture, None))
        for n in self.map.npcs:
            if not self._npc_visible(n):
                continue
            hunter = self._hunters.get(id(n))
            resident = self.residents.get(id(n))
            if resident:
                rx, ry = routines.position(resident)
                x, y = rx * tile, ry * tile
            else:
                pos = hunter if hunter is not None else n
                x, y = pos['x'] * tile, pos['y'] * tile
            if visible.collidepoint(x, y):
                drawables.append((y, x, "obj", n, hunter))
        drawables.sort(key=lambda d: (d[0], d[2] == "player"))

        bob = int((pygame.time.get_ticks() // 240) % 2)  # subtle 1px npc bob
        for y, x, kind, obj, hunter in drawables:
            sx = int(x - cam_x + tile // 2)
            sy = int(y - cam_y + tile // 2)
            if kind == "player":
                stride = self.move_t / self.move_dur if self.moving else 0.0
                pose = 1 + (sum(self.move_from) % 2) if 0.12 <= stride < 0.88 else 0
                draw_player(world, sx, sy, self.facing, pose, self.save.outfit)
            elif kind == 'partner':
                direction, pose = hunter
                draw_follower(world, obj.species_id, direction, pose, sx, sy, self.anim_t, obj.friendship)
            elif kind == "chest":
                art = "open" if self.save.has_flag(obj["flag"]) else "chest"
                world.blit(world_art.prop(art), (sx - tile // 2, sy - tile // 2))
            elif kind == "puzzle":
                active = self.save.has_flag(puzzle["flag"])
                world.blit(world_art.prop(obj, active), (sx - tile // 2, sy - tile // 2))
            elif kind == "fixture":
                lit = self.save.has_flag(obj.get("lit_flag", obj.get("flag", "")))
                if obj.get('thread_anchor') and obj.get('need_flag'):
                    lit = self.save.has_flag(obj['need_flag'])
                if obj.get('vane'):
                    if lit:
                        world_art._diamond(world, C.GOLD, sx, sy-18-bob, 3, 4)
                    lit = self.sky == obj['vane']
                art = 'practice' if obj.get('practice') else obj['art']
                if lit and (obj.get('stonebreak') or obj.get('secret')):
                    art = 'arch'
                world.blit(world_art.prop(art, lit, frame), (sx - tile // 2, sy - tile // 2))
            else:  # npc / sign / creature
                n = obj
                resident = self.residents.get(id(n))
                face = (hunter or resident or {}).get('facing', n.get('face', 'down'))
                stride = 0
                if resident and resident['target'] and .1 < resident['elapsed']/routines.STEP < .9:
                    stride = 1 + (resident['x'] + resident['y']) % 2
                if n.get("sign"):
                    world.blit(world_art.prop("sign"), (sx - tile // 2, sy - tile // 2))
                elif n.get("creature"):
                    if n.get('wild'):
                        draw_follower(world, n['creature'], face, stride, sx, sy, self.anim_t, 0)
                        if n.get('rare'):
                            for dx, dy in ((-11, -12), (10, -16)):
                                world_art._diamond(world, C.GOLD, sx+dx, sy+dy-bob, 2, 3)
                                world.fill(C.WHITE, (sx+dx, sy+dy-bob, 1, 1))
                    else:
                        draw_creature(world, n['creature'], sx, sy - 2, 30, face=-1, bob=bob)
                else:
                    pal_name = n.get("pal", "villager")
                    pal = NPC_PALETTES.get(pal_name, NPC_PALETTES["villager"])
                    draw_npc(world, sx, sy, face, pal, step=bob * 6,
                             key=n.get("name"), role=pal_name, pose=stride)
                    if n.get('shop') and n.get('trail'):
                        coin = sx+13, sy-20-bob
                        pygame.draw.circle(world, C.NEAR_BLACK, coin, 6)
                        pygame.draw.circle(world, C.GOLD, coin, 4)
                        world.fill(C.WHITE, (coin[0]-1, coin[1]-3, 2, 4))
                # "!" alert bubble while this hunter is mid spotted-beat (#8)
                if hunter and hunter["exclaim"] > 0:
                    self._draw_exclaim(world, sx, sy - 14)

        if self.map.dark_until and not self.save.has_flag(self.map.dark_until):
            if not hasattr(self, '_cave_shade'):
                self._cave_shade = pygame.Surface(world.get_size(), pygame.SRCALPHA)
            lamps = [(x*tile+16-cam_x, y*tile+16-cam_y) for (x,y), f in self.map.fixtures.items()
                     if f.get('art') == 'torch' and self.save.has_flag(f['flag'])]
            world_art.cave_light(world, self._cave_shade, (int(ppx)+16-cam_x, int(ppy)+16-cam_y),
                                 self.save.has_flag(fieldwork.EMBERLIGHT), lamps)
        if self.map.theme not in world_art.ROOMS and self.map.theme not in ("lodge", "vault"):
            clock = self.save.world_clock
            shade = min(1.0, max(0.0, min((clock - 123) / 22, (240 - clock) / 18)))
            if shade:
                if not hasattr(self, "_night_layer"):
                    self._night_layer = pygame.Surface(world.get_size())
                    self._night_layer.fill((25, 36, 82))
                self._night_layer.set_alpha(round(97 * shade))
                world.blit(self._night_layer, (0, 0))

        if self._shatter:
            tx, ty, start = self._shatter
            elapsed = (pygame.time.get_ticks() - start) / 520
            if elapsed < 1:
                world_art.stoneburst(world, tx*tile + tile//2 - cam_x, ty*tile + tile//2 - cam_y, elapsed)
            else:
                self._shatter = None
        forecast.draw_sky(world, self.sky, self.anim_t, cam_x, cam_y)
        # Camera-anchored flurries and drifting night motes, above the dusk tint.
        if self.map.theme not in world_art.ROOMS:
            snow = self.map.biome == 'snow'
            sparks = self.map.biome in ('spring', 'vault', 'echo') or self.save.night
            if snow or sparks:
                for i in range(36 if snow else 16):
                    x = (73*i + int(self.anim_t*(5+i%7)) - cam_x) % C.VIEW_W_PX
                    fall = 22+i%19 if snow else -6-i%6
                    y = (i*i*11 + int(self.anim_t*fall) - cam_y) % C.VIEW_H_PX
                    phase = (i + int(self.anim_t*3)) % 9
                    if phase < 6:
                        col = '#f1fdff' if snow else '#ffe689' if self.save.night else '#99ffe2'
                        world.fill(col, (x,y,1+int(phase == 3),1+int(phase == 3)))
        if dest and dest[1]*tile-cam_y >= 0:
            cx = dest[0]*tile + tile//2 - cam_x
            cy = max(7, dest[1]*tile - cam_y - 13 + bob)
            if dest == (self.px, self.py + 1):
                # Don't draw the marker over the trainer when facing south.
                cx += tile//2 + 2
                cy += tile//2 + 6
            world_art._diamond(world, C.NEAR_BLACK, cx, cy, 6, 7)
            world_art._diamond(world, C.GOLD, cx, cy, 4, 5)
            world_art._diamond(world, C.WHITE, cx, cy, 2, 2)

        # upscale the world (chunky GBA pixels), then draw UI crisp on top
        pygame.transform.scale(world, (C.SCREEN_W, C.SCREEN_H), screen)
        if not any(isinstance(state, (ShopState, forecast.PierBoard, FishingState, ChoiceState))
                   for state in getattr(self.app, 'stack', ())):
            self._draw_hud(screen)

        if self.fade > 0:
            if self._fade_layer is None:
                self._fade_layer = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
                self._fade_layer.fill(C.BLACK)
            self._fade_layer.set_alpha(int(255 * self.fade))
            screen.blit(self._fade_layer, (0, 0))

    def _draw_hud(self, screen):
        # location banner (top-left)
        label = self.map.name
        if self.map.id in forecast.SKIES:
            label += ' · ' + forecast.name(self.sky)
            if self.map.id == 'saltwind' and self.sky == 'rain':
                label += f' · Derby {self.save.derby_count % forecast.DERBY_GOAL}/{forecast.DERBY_GOAL}'
        if self.map.night_encounters:
            label += " · Night" if self.save.night else " · Day"
        if self.map.id == 'echo_cut':
            label += ' · Passage open' if self.save.has_flag(echo.LINK) else f' · Crystals {sum(echo.lights(self.save))}/3'
        if self.map.dark_until:
            if self.save.has_flag(self.map.dark_until):
                label += ' · Restored'
            elif self.map.id == 'wickroot':
                label += f' · Torches {sum(self.save.has_flag(k) for k in (fieldwork.WEST, fieldwork.EAST))}/2'
            else:
                label += ' · Pump hall open' if self.save.has_flag(fieldwork.PLATE) else ' · Plate idle'
        w = text_width(label, 22) + 30
        draw_panel(screen, pygame.Rect(12, 12, w, 34),
                   fill=C.NEAR_BLACK, border=C.ACCENT, width=2, radius=8)
        draw_text(screen, label, 26, 21, 22, C.ACCENT)
        target = self._front_interaction() if not self.moving and not self.fade else None
        nearby = self._nearby_exit()
        if nearby and not self.fade and not (target and target[0] == 'door'):
            width = text_width(nearby, 19) + 22
            draw_panel(screen, (12, 51, width, 28), fill=C.NEAR_BLACK, border=C.GOLD, width=1)
            draw_text(screen, nearby, 23, 58, 19, C.GOLD)
        if target:
            label = target[2]
            width = text_width(label, 19) + 86
            draw_panel(screen, pygame.Rect(12, C.SCREEN_H - 66, width, 34),
                       fill=C.NEAR_BLACK, border=C.GOLD, width=1, radius=6)
            draw_text(screen, "A / Z", 23, C.SCREEN_H - 57, 19, C.GOLD, bold=True)
            draw_text(screen, label, 77, C.SCREEN_H - 57, 19, C.WHITE)
        if self.report_time > 0:
            ppx, ppy = self._player_pixel()
            cam_x, cam_y = self._camera(ppx, ppy)
            if (ppx - cam_x)*C.ZOOM < 420 or (ppy - cam_y)*C.ZOOM > 140:
                draw_report(screen, self.map, self.save.night, self.sky, self.save.flags)
        _, _, guide = self._tracked_route()
        hint = (guide + '     G / View: Atlas' if guide else
                'Z / A  Interact      C / Y  Menu      G / View  Atlas      Shift / X  Run')
        w = text_width(hint, 18) + 28
        draw_panel(screen, ((C.SCREEN_W-w)//2, C.SCREEN_H-31, w, 27),
                   fill=C.NEAR_BLACK, border=C.GOLD if guide else C.BORDER, width=1)
        draw_text(screen, hint, C.SCREEN_W//2, C.SCREEN_H-17, 18,
                  C.GOLD if guide else C.WHITE, center=True)
