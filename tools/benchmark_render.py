"""Measure scene drawing with SDL's dummy driver. Written by LJ "HawaiizFynest" Eblacas."""
import argparse
import os
from pathlib import Path
import statistics
from tempfile import TemporaryDirectory
import sys
from time import perf_counter_ns
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame
from game import config as C
from game.atlas import AtlasState
from game.forecast import PierBoard
from game.wardrobe import WardrobeState
from game.activities import FishingState
from game.battle import BattleState
from game.companions import SanctuaryState, ProfileState
from game.data import MOVES
from game.entities import Aether, GameData
from game.menus import DungeonMapState, IntroState, PauseMenuState, SaveSlotState, ShopState, TitleState
from game.overworld import OverworldState


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=360)
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    pygame.init()
    screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H))
    save = GameData()
    for sid in ("cindle", "sprigit", "driblet", "zephlit", "pebblit", "breezel"):
        save.party.add(Aether(sid, 8))
    app = SimpleNamespace(save=save, stack=[])
    def scene(map_id, x, y, face="up"):
        save.map_id, save.px, save.py, save.facing = map_id, x, y, face
        return OverworldState(app)

    world = scene("vale", 4, 5)
    vale_shop = scene("vale", 22, 14)
    home = scene("house_in", 5, 4)
    clinic = scene("clinic_in", 4, 4)
    shop = scene("shop_in", 4, 4)
    storefront = scene("chandlery_in", 4, 4)
    harbor_shop = scene("saltwind", 5, 5)
    harbor = scene("saltwind", 30, 8, "right")
    trail = scene("breakwater", 7, 12)
    lamps = scene("breakwater", 28, 10, "right")
    vault = scene("tidevault", 11, 6)
    spring = scene("spring", 10, 8)
    whisper = scene("whisper", 12, 6)
    grove = scene("grove", 19, 10)
    vale_lane = scene("vale", 14, 6)
    frostmere = scene("frostmere", 12, 5)
    lodge = scene("frost_lodge", 9, 5)
    starwell = scene("starwell", 10, 13)
    frostmere_night = scene("frostmere", 17, 11, "right")

    def draw_frostmere_night(screen):
        save.world_clock = 165
        frostmere_night.draw(screen)
        save.world_clock = 0

    for flag in ("coast_lantern_dune", "coast_lantern_walk", "coast_lantern_sea"):
        save.set_flag(flag)
    shop_menu = ShopState(app)

    def draw_shop(screen):
        app.stack[:] = [shop, shop_menu]
        shop.draw(screen)
        shop_menu.draw(screen)
        app.stack.clear()

    battle = BattleState(app, [Aether(sid, 8) for sid in ("pyrachs", "saltoad", "glimmer")],
                         weather="sun", active_on_field=3)
    battle.active.status = "burn"
    for foe, status in zip(battle.enemies, ("sleep", "poison", "paralysis")):
        foe.status = status
    battle.flash = 0
    battle._open_action_menu()
    pause = PauseMenuState(app)
    pause._build_party()
    settings = PauseMenuState(app)
    settings._build_settings()
    save.inventory.add("moss_charm", 1)
    save.inventory.add("keen_charm", 1)
    save.inventory.add("bond_charm", 1)
    save.equip(save.party.members[0], "bond_charm")
    gear = PauseMenuState(app)
    gear._gear_member = 0
    gear._build_gear()
    save.dex_bond("shoalfin")
    save.dex_see("bellreign")
    catalog = PauseMenuState(app)
    catalog._dex_filter = "seen"
    catalog._build_dex(keep="shoalfin")
    unknown = PauseMenuState(app)
    unknown._build_dex(keep="palewing")
    spread_save = GameData()
    spread_save.party.add(Aether("palewing", 22))
    spread = BattleState(SimpleNamespace(save=spread_save), [Aether(sid, 8) for sid in ("pyrachs", "saltoad", "glimmer")],
                         active_on_field=3, biome="coast", intro_lines=["Palewing used Breakers!"])
    spread.flash = 0
    spread.msgbox.confirm()
    spread._play_spread(spread.active, MOVES["breakers"], "player",
                        [(foe, foe.hp - 7) for foe in spread.enemies])
    spread._animate(0.27)
    spread._animate(0.05)
    victory = BattleState(app, [Aether("finnow", 8)], biome="vault", intro_lines=["Victory!"])
    victory._remove_foe(victory.enemies[0])
    victory.flash = 0
    victory.msgbox.confirm()
    victory._show_victory()
    victory._animate(0.3)
    trainer = BattleState(app, [Aether("sparrk", 8)], kind="trainer", trainer="rival",
                          opponent_name="Rival Kade")
    trainer.flash = 0
    guardian = BattleState(app, [Aether("nullith", 25)], kind="boss", biome="spring")
    guardian.flash = 0
    guardian.msgbox.confirm()
    double = BattleState(app, [Aether("rimehare", 21), Aether("noctisk", 21)],
                         active_on_field=2, player_on_field=2, biome="snow")
    double.flash = 0
    double._open_action_menu()
    swap = BattleState(app, [Aether("rimehare", 21), Aether("noctisk", 21)],
                       active_on_field=2, player_on_field=2, biome="snow")
    swap.flash = 0
    swap._open_swap_slot()
    intro = IntroState(app)
    intro.t = 3.5
    with TemporaryDirectory() as directory:
        first_path = Path(directory) / "spiritbound_save.json"
        slot_save = GameData()
        slot_save.map_id, slot_save.px, slot_save.py = "frostmere", 12, 5
        slot_save.char_level, slot_save.playtime = 22, 7832
        slot_save.save_to_file(first_path)
        title_app = SimpleNamespace(first_save_path=first_path, save_path=first_path)
        title = TitleState(title_app)
        slots = SaveSlotState(title_app, title, new=False)

    def draw_starwell_map(screen):
        save.map_id, save.px, save.py = "starwell", starwell.px, starwell.py
        starwell.draw(screen)
        DungeonMapState(app).draw(screen)

    def atlas_scene(mid, x, y, qid, step, local=False):
        data = GameData()
        data.map_id, data.px, data.py = mid, x, y
        if qid:
            data.started = True
            data.quests[qid], data.quest_step[qid] = 'active', step
            data.tracked_quest = qid
        view = SimpleNamespace(save=data, stack=[])
        view.stack.append(OverworldState(view))
        atlas = AtlasState(view)
        atlas.local = local
        return atlas, view.stack[0]

    first, _ = atlas_scene('vale', 8, 8, None, 0)
    travel, _ = atlas_scene('grove', 14, 22, 'bem_patrol', 1)
    village, guided = atlas_scene('vale', 8, 8, 'main', 1, True)
    local, field = atlas_scene('whisper', 2, 9, 'main', 2, True)
    local.save.explored['whisper'].update((x, 9) for x in range(1, 19))
    for sid in ('rimehare', 'noctisk', 'pebblit', 'thornkin', 'coilume', 'palewing', 'kelpup'):
        save.party.add(Aether(sid, 17))
    save.party.lead.favorite = True
    save.party.lead.friendship = 52
    save.party.lead.steps = 1024
    profile = ProfileState(app, save.party.lead)
    sanctuary = SanctuaryState(app)
    guided.save.party.add(Aether('cindle', 5))
    guided.companion_tile = (7, 8)
    def derby_view(clock, x, y, facing):
        data = GameData()
        data.map_id, data.px, data.py, data.facing = 'saltwind', x, y, facing
        data.started, data.world_clock, data.derby_count = True, clock, 1
        data.quests.update(tavi_shoalfin='done', rainbell='active')
        data.tracked_quest = 'rainbell'
        data.party.add(Aether('sprigit',12))
        data.outfit = ('Berry','Mint','Chestnut','Bronze','Trail cap')
        data.explored['saltwind'] = {(i,8) for i in range(1,31)}
        view = SimpleNamespace(save=data,stack=[])
        coast = OverworldState(view)
        view.stack.append(coast)
        coast.anim_t = 1.3
        return coast

    sunny = derby_view(58,24,8,'up')
    wet = derby_view(90,27,8,'right')
    gale = derby_view(148,26,8,'down')
    board = PierBoard(sunny.app, sunny._refresh_conditions)
    rain_atlas = AtlasState(wet.app, 'rainbell')
    rain_atlas.page = 2
    wardrobe = WardrobeState(wet.app)
    wardrobe.row = 4
    wardrobe.elapsed = .24
    pier_view = derby_view(90,30,8,'right')
    fishing = FishingState(pier_view.app, lambda: None, derby=True)
    fishing.elapsed = fishing.bite + .2
    pier_view.app.stack.append(fishing)

    def draw_board(screen):
        sunny.app.stack.append(board)
        sunny.draw(screen)
        board.draw(screen)
        sunny.app.stack.pop()

    def echo_scene(mid, x, y, face, step):
        data = GameData()
        data.map_id, data.px, data.py, data.facing = mid, x, y, face
        data.started = True
        data.party.add(Aether('cindle', 15))
        data.outfit = ('Lagoon', 'Ivory', 'Chestnut', 'Bronze', 'Trail cap')
        data.flags.update(('ranger1_beaten', 'hiker1_beaten'))
        data.quests['echo_trail'], data.quest_step['echo_trail'] = 'active', step
        data.tracked_quest = 'echo_trail'
        if step:
            data.flags.update(('echo_entry', 'echo_heart'))
            data.explored['whisper'] = {(18, 17)}
            data.explored['grove'] = {(23, 10)}
            data.explored['echo_cut'] = {(8, j) for j in range(7, 12)} | {(i, 7) for i in range(4, 13)}
        if step == 2:
            data.flags.update(('echo_link', 'echo_east', 'echo_west'))
        view = SimpleNamespace(save=data, stack=[])
        view.push = view.stack.append
        cut = OverworldState(view)
        view.stack.append(cut)
        cut.anim_t, cut.report_time = 1.6, 0
        return cut

    rock = echo_scene('whisper', 18, 17, 'down', 0)
    relay = echo_scene('echo_cut', 8, 7, 'up', 1)
    tablet = echo_scene('echo_cut', 6, 10, 'up', 1)
    tablet._interact()
    open_cut = echo_scene('echo_cut', 8, 5, 'up', 2)
    at_arch = echo_scene('echo_cut', 3, 3, 'up', 2)
    cache = echo_scene('echo_cut', 4, 10, 'left', 1)
    atlas_cut = AtlasState(relay.app, 'echo_trail')
    atlas_link = AtlasState(open_cut.app)

    def pump_scene(mid, x, y, face, step):
        from game import quests
        data = GameData()
        data.map_id, data.px, data.py, data.facing = mid, x, y, face
        data.started = True
        data.party.add(Aether('pyrachs', 17))
        data.flags.update(('ranger1_beaten', 'bond_thread', 'tidewalk', 'mill_entry', 'mill_bridge',
                           'mill_restored', 'root_guardian', 'vinecall'))
        for obj in quests.QUESTS['lantern_run']['objectives'][:step]:
            data.set_flag(obj['flag'])
        quests.start(data, 'lantern_run')
        data.tracked_quest = 'lantern_run'
        view = SimpleNamespace(save=data, stack=[])
        room = OverworldState(view)
        view.stack.append(room)
        room.report_time = 0
        return room

    vines = pump_scene('hushwater', 2, 5, 'up', 0)
    cellar = pump_scene('wickroot', 7, 11, 'left', 1)
    lit = pump_scene('wickroot', 7, 11, 'left', 2)
    torch = pump_scene('wickroot', 4, 8, 'left', 3)
    coil = pump_scene('coilworks', 5, 10, 'right', 6)
    pond = pump_scene('verdant_village', 20, 10, 'right', 8)
    abilities = PauseMenuState(lit.app)
    abilities._open_time = .15
    abilities._build_abilities()
    abilities.menu.index = 4
    def living_scene(mid, x, y, face, clock):
        data = GameData()
        data.map_id, data.px, data.py, data.facing = mid, x, y, face
        data.started, data.world_clock = True, clock
        data.party.add(Aether('pyrachs', 17))
        data.quests.update(chasing_skies='active', tavi_shoalfin='done', echo_trail='done')
        data.quest_step['chasing_skies'] = 2
        data.flags.update(('vane_reed', 'vane_petal', 'hollow_pump', 'ranger1_beaten'))
        view = SimpleNamespace(save=data, stack=[])
        view.push = view.stack.append
        room = OverworldState(view)
        view.stack.append(room)
        room.anim_t, room.report_time = 1.4, 0
        return room

    sky = living_scene('breakwater', 15, 3, 'down', 144)
    sky.save.tracked_quest = 'chasing_skies'
    sky._interact()
    rare = living_scene('breakwater', 19, 5, 'up', 144)
    rare.save.explored['breakwater'].update((x,4) for x in range(15,23))
    visitors = AtlasState(rare.app, 'chasing_skies')
    visitors.page = 3
    moss = living_scene('grove', 21, 14, 'down', 18)
    suri = living_scene('verdant_village', 10, 7, 'up', 144)
    market = living_scene('verdant_village', 10, 7, 'up', 144)
    market._interact()
    market.app.stack.pop().on_done()
    partner = living_scene('whisper', 4, 8, 'down', 0)
    partner.facing = 'up'
    partner._interact()
    ranger = living_scene('grove', 21, 10, 'right', 38)
    ranger._rematch(ranger._front_interaction()[1])
    pool = living_scene('verdant_village', 22, 8, 'up', 150)
    workloads = (
        ('storm-vane', lambda s: (sky.draw(s), sky.app.stack[-1].draw(s))),
        ('rare-coilume', rare.draw), ('roaming-atlas', visitors.draw), ('trader-moss', moss.draw),
        ('night-market', suri.draw), ('market-stock', lambda s: (market.draw(s), market.app.stack[-1].draw(s))),
        ('companion-scout', lambda s: (partner.draw(s), partner.app.stack[-1].draw(s))),
        ('ranger-relay', lambda s: (ranger.draw(s), ranger.app.stack[-1].draw(s))),
        ('lily-fishing', pool.draw),
        ('mill-vines', vines.draw), ('wickroot-dark', cellar.draw), ('wickroot-lit', lit.draw),
        ('wickroot-torch', torch.draw), ('coilworks', coil.draw), ('lilies', pond.draw),
        ('field-abilities', lambda s: (lit.draw(s), abilities.draw(s))),
        ('coilworks-atlas', AtlasState(coil.app, 'lantern_run').draw),
        ('stonebreak', rock.draw),
        ('echo-relay', relay.draw),
        ('echo-open', open_cut.draw),
        ('echo-tablet', lambda s: (tablet.draw(s), tablet.app.stack[-1].draw(s))),
        ('echo-arch', at_arch.draw),
        ('echo-cache', cache.draw),
        ('echo-atlas', atlas_cut.draw),
        ('echo-shortcut', atlas_link.draw),
        ('wardrobe', wardrobe.draw),
        ('derby-board', draw_board),
        ('derby-fishing', lambda s: (pier_view.draw(s),fishing.draw(s))),
        ('harbor-sun', sunny.draw),
        ('harbor-rain', wet.draw),
        ('harbor-gale', gale.draw),
        ('derby-atlas', rain_atlas.draw),
        ('sanctuary', sanctuary.draw),
        ('companion', profile.draw),
        ('atlas-start', first.draw),
        ('atlas-route', travel.draw),
        ('atlas-vale', village.draw),
        ('atlas-local', local.draw),
        ('tracked-trail', guided.draw),
        ('wildlife-report', field.draw),
        ("vale", world.draw),
        ("vale-lane", vale_lane.draw),
        ("whisper-route", whisper.draw),
        ("hollow-grove", grove.draw),
        ("vale-storefront", vale_shop.draw),
        ("vale-home", home.draw),
        ("vale-clinic", clinic.draw),
        ("tomas-shop", shop.draw),
        ("tomas-stock", draw_shop),
        ("chandlery", storefront.draw),
        ("harbor-storefront", harbor_shop.draw),
        ("saltwind-pier", harbor.draw),
        ("breakwater", trail.draw),
        ("vault-threshold", lamps.draw),
        ("tidevault", vault.draw),
        ("spring", spring.draw),
        ("frostmere", frostmere.draw),
        ("frostmere-night", draw_frostmere_night),
        ("frostmere-lodge", lodge.draw),
        ("starwell", starwell.draw),
        ("starwell-map", draw_starwell_map),
        ("title", title.draw),
        ("opening-credits", intro.draw),
        ("save-slots", lambda s: (title.draw(s), slots.draw(s))),
        ("doubles", double.draw),
        ("doubles-swap", swap.draw),
        ("trainer-intro", trainer.draw),
        ("battle-fx", battle.draw),
        ("party", lambda s: (world.draw(s), pause.draw(s))),
        ("settings", lambda s: (world.draw(s), settings.draw(s))),
        ("held-charms", lambda s: (world.draw(s), gear.draw(s))),
        ("identifi", lambda s: (world.draw(s), catalog.draw(s))),
        ("identifi-unknown", lambda s: (world.draw(s), unknown.draw(s))),
        ("spread-attacks", spread.draw),
        ("victory", victory.draw),
        ("spring-battle", guardian.draw),
    )
    for label, draw in workloads:
        samples = []
        for frame in range(-45, args.frames):
            battle.bob_t = frame / 60
            battle.shake = 4.0 if frame % 30 < 8 else 0.0
            start = perf_counter_ns()
            draw(screen)
            if frame >= 0:
                samples.append((perf_counter_ns() - start) / 1e6)
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            pygame.image.save(screen, args.screenshots / f"{label}.png")
        p95 = sorted(samples)[int(0.95 * (len(samples) - 1))]
        print(f"{label:16} median {statistics.median(samples):.3f} ms   p95 {p95:.3f} ms")
    pygame.quit()


if __name__ == "__main__":
    main()
