"""
Spiritbound - headless logic tests.

Pure game-logic checks that run without a display or audio device. Run either
with pytest:

    pytest tests/

or directly:

    python tests/test_logic.py

Written by LJ "HawaiizFynest" Eblacas
"""

import os
import sys
import random
from collections import deque

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402
pygame.init()
pygame.font.init()

from game import config as C  # noqa: E402
from game.data import (ELEMENTS, MOVES, SPECIES, ITEMS, SHOP_STOCK,  # noqa: E402
                       type_multiplier, stage_mult, xp_for_level, xp_yield_for,
                       weaknesses, resistances, RARE_STOCK, RARE_STOCK_RANK,
                       roll_field_find, STATUSES, WEATHER, weather_mult,
                       matchup_score, matchup_verdict,
                       move_effect_blurb, CATEGORY_NAMES,
                       SLEEP_MIN, SLEEP_MAX)
from game.entities import (Aether, Party, Inventory, GameData,  # noqa: E402
                           make_wild, make_starter, MAX_LEVEL, MAX_MOVES,
                           apply_move_choice,
                           base_agility, base_spatk, base_spdef,
                           char_xp_for_level, CHAR_MAX_LEVEL)
from game import maps as M  # noqa: E402
from game.battle import BattleState  # noqa: E402
from game import quests as Q  # noqa: E402
from game import dex as D  # noqa: E402
from game import endings as E  # noqa: E402
from game import ai as AI  # noqa: E402
from game import adventure, fieldwork  # noqa: E402
from game.ui import Menu, MenuItem  # noqa: E402


# ---------------------------------------------------------------------------
# Type chart & helpers
# ---------------------------------------------------------------------------
def test_type_chart():
    assert type_multiplier("Ember", "Verdant") == 2.0
    assert type_multiplier("Verdant", "Tide") == 2.0
    assert type_multiplier("Tide", "Ember") == 2.0
    assert type_multiplier("Bolt", "Gale") == 2.0
    assert type_multiplier("Gale", "Terra") == 2.0
    assert type_multiplier("Terra", "Bolt") == 2.0
    # resisted (reverse direction)
    assert type_multiplier("Verdant", "Ember") == 0.5
    assert type_multiplier("Bolt", "Terra") == 0.5
    # neutral across triangles and None
    assert type_multiplier("Ember", "Bolt") == 1.0
    assert type_multiplier(None, "Ember") == 1.0


def test_weakness_resistance():
    # consistency with the chart, both directions
    assert weaknesses("Ember") == ["Tide"]
    assert resistances("Ember") == ["Verdant"]
    assert weaknesses("Bolt") == ["Terra"]
    assert resistances("Gale") == ["Terra"]
    assert weaknesses(None) == [] and resistances(None) == []
    for t in ELEMENTS:
        for a in weaknesses(t):
            assert type_multiplier(a, t) == 2.0
        for a in resistances(t):
            assert type_multiplier(a, t) == 0.5


def test_stage_mult():
    assert stage_mult(0) == 1.0
    assert stage_mult(2) > 1.0
    assert stage_mult(-2) < 1.0
    assert stage_mult(6) > stage_mult(2)
    assert stage_mult(-6) < stage_mult(-2)


# ---------------------------------------------------------------------------
# Data integrity
# ---------------------------------------------------------------------------
def test_species_table():
    assert len(SPECIES) >= 18
    for sid, sp in SPECIES.items():
        assert set(("name", "type", "base", "catch", "xp_yield",
                    "learnset", "evolve", "shape", "pal", "desc")).issubset(sp)
        assert sp["type"] in ELEMENTS
        assert 4 <= len(sp["base"]) <= 5
        assert len(sp["pal"]) == 3
        assert 1 <= sp["catch"] <= 255
        # agility is exposed for every creature (derived or explicit)
        assert Aether(sid, 10).raw_stat("agi") >= 1
        for lvl, mv in sp["learnset"]:
            assert 1 <= lvl <= MAX_LEVEL
            assert mv in MOVES, f"{sid} learns unknown move {mv}"
        if sp["evolve"] is not None:
            lvl, target = sp["evolve"]
            assert target in SPECIES, f"{sid} evolves into unknown {target}"
            assert 1 <= lvl <= MAX_LEVEL


def test_moves_table():
    assert len(MOVES) >= 28
    for mid, mv in MOVES.items():
        for key in ("name", "type", "power", "acc", "mp", "cat"):
            assert key in mv, f"{mid} missing {key}"
        assert mv["type"] is None or mv["type"] in ELEMENTS
        assert 0 <= mv["acc"] <= 100
        assert mv["mp"] >= 0
        eff = mv.get("effect")
        assert mv["target"] in ("enemy", "all_foes")
        if mv["target"] == "all_foes":
            assert mv["power"] > 0 and not eff
        if eff:
            assert eff["kind"] in ("heal", "heal_mp", "cure", "buff", "debuff",
                                   "poison", "status", "weather")
            assert eff.get("target") in ("self", "enemy", "ally")
            if eff["kind"] == "status":
                assert eff["status"] in STATUSES
            if eff["kind"] == "weather":
                assert eff["weather"] in WEATHER


def test_move_effect_blurb_covers_every_move():
    # every real move yields a non-empty sentence and never falls through to
    # the empty-string default (i.e. every effect kind is handled)
    for mid, mv in MOVES.items():
        blurb = move_effect_blurb(mv)
        assert blurb and blurb.endswith("."), f"{mid}: {blurb!r}"
        assert CATEGORY_NAMES[mv["cat"]] in ("Physical", "Special", "Status")


def test_move_effect_blurb_damage_and_status_defaults():
    assert move_effect_blurb(MOVES["strike"]) == "Deals damage."
    assert move_effect_blurb(MOVES["ember"]) == "Deals damage."
    # a status move with no rider effect describes itself sensibly
    bare = {"name": "Focus", "type": None, "power": 0, "acc": 100,
            "mp": 3, "cat": "status", "effect": None}
    assert move_effect_blurb(bare) == "No additional effect."


def test_move_effect_blurb_heal_and_buff_phrasing():
    assert move_effect_blurb(MOVES["bloom"]) == "Restores 50% of the user's HP."
    assert move_effect_blurb(MOVES["mend"]) == "Restores 50% of an ally's HP."
    assert move_effect_blurb(MOVES["meditate"]) == "Restores 45% of the user's MP."
    assert move_effect_blurb(MOVES["charge"]) == "Raises the user's Attack."
    # stage >= 2 reads as "Sharply"
    assert move_effect_blurb(MOVES["tailwind"]) == "Sharply raises the user's Speed."
    assert move_effect_blurb(MOVES["growl"]) == "Lowers the foe's Attack."


def test_move_effect_blurb_status_and_weather_phrasing():
    assert move_effect_blurb(MOVES["scorch"]) == "30% chance to burn the foe."
    assert move_effect_blurb(MOVES["emberveil"]) == "Burns the foe."
    assert move_effect_blurb(MOVES["staticbolt"]) == "30% chance to paralyze the foe."
    # sleep gets its own natural phrasing for both guaranteed and chance forms
    assert move_effect_blurb(MOVES["lullaby"]) == "Puts the foe to sleep."
    assert move_effect_blurb(MOVES["toxicspore"]) == "Poisons the foe."
    assert move_effect_blurb(MOVES["cleanse"]) == "Cures an ally's status condition."
    assert move_effect_blurb(MOVES["raindance"]) == "Summons rain."


def test_items_table():
    assert len(ITEMS) >= 8
    for iid, it in ITEMS.items():
        for key in ("name", "kind", "price", "desc"):
            assert key in it, f"{iid} missing {key}"
        assert it["kind"] in ("heal_hp", "heal_mp", "revive", "cure", "catch", "key",
                              "full_restore", "max_revive", "material", "gear")
        if it["kind"] == "gear":
            assert it["held"] and not it["battle"] and not it["field"]
    for iid in SHOP_STOCK:
        assert iid in ITEMS
    assert "spring_key" not in SHOP_STOCK  # key item is never sold


def test_catch_items_are_cards_not_crystals():
    # #26: catch items read as "cards" to the player, never "crystal" (the dict
    # ids stay *_crystal for save compatibility, which is fine — players never see them)
    catch = [iid for iid in ITEMS if ITEMS[iid]["kind"] == "catch"]
    assert catch, "no catch items found"
    for iid in catch:
        name, desc = ITEMS[iid]["name"], ITEMS[iid]["desc"]
        assert "Card" in name, f"{iid} should be a card, got name {name!r}"
        assert "crystal" not in name.lower(), f"{iid} name still says crystal: {name!r}"
        assert "crystal" not in desc.lower(), f"{iid} desc still says crystal: {desc!r}"


def test_fatal_hit_still_plays_its_fx():
    # regression: the killing blow must not skip its hit animation. The foe's FX
    # state is dropped only when its "fell!" line shows (deferred), so the move's
    # _reveal still fires the shake/flash/damage-pop on the lethal hit.
    from game.data import MOVES
    g = _save_with([("pyrachs", 40)])
    foe = make_wild("thornkin", 4)
    foe.hp = 1
    b = BattleState(_StubApp(g), [foe], kind="wild")
    _drain(b)                                    # run the intro to the menu
    active = b.active
    move = next((m for m in active.moves
                 if MOVES[m].get("power") and MOVES[m]["acc"] >= 100), active.moves[0])
    b.shake = 0.0
    b._use_move(active, foe, move, "player")     # lethal hit lands
    assert foe.fainted
    assert id(foe) in b._fx, "foe FX dropped before the hit could animate"
    b._post_round()                              # resolve + present the 'used X!' line
    assert b._move_fx is not None
    assert b.shake == 0, "impact fired before the move reached its target"
    b._animate(b._move_fx.impact + 0.01)
    assert b.shake > 0, "fatal hit skipped its impact FX"
    assert b.dmg_pops[-1]["val"] == 1 and b._fx[id(foe)]["show"] == 0
    _drain(b)                                    # finish; foe leaves on its 'fell!' line
    assert b.outcome == "win"
    assert id(foe) not in b._fx


def test_creature_features_cover_all_species():
    # every species (except the bespoke hollow boss) gets a distinguishing crown,
    # and all of them render in both facings without error
    import pygame
    from game import ui
    from game.data import SPECIES
    missing = [s for s, sp in SPECIES.items()
               if sp.get("shape") != "hollow" and s not in ui._CREATURE_FEAT]
    assert not missing, f"species without distinguishing features: {missing}"
    pygame.init()
    for sid in SPECIES:
        for face in (1, -1):
            spr, B, cyc = ui._render_creature(sid, 28, face)
            assert spr.get_width() == B and B > 0


def test_creature_sprite_pipeline():
    # #27: a missing sprite -> None (procedural fallback); the fitter returns a
    # square canvas and flips horizontally to match facing.
    import pygame
    from game import ui
    pygame.init()
    assert ui._load_creature_png("not_a_real_species_xyz") is None
    img = pygame.Surface((10, 20), pygame.SRCALPHA)
    img.set_at((0, 0), (255, 0, 0, 255))      # mark one corner
    right = ui._fit_png_creature(img, 44, face=1)
    left = ui._fit_png_creature(img, 44, face=-1)
    assert right.get_size() == (44, 44) and left.get_size() == (44, 44)
    # flipping must change the pixels (the marked corner moves to the other side)
    assert pygame.image.tobytes(right, "RGBA") != pygame.image.tobytes(left, "RGBA")


def test_character_sprite_pipeline():
    # #28: name->slug, missing sprite -> None, fitter shape, and the id->role
    # ->procedural precedence the lookup is built on.
    import os
    import pygame
    from game import ui, assets, config as C
    pygame.init()
    assert ui._slug("Mentor Wren") == "mentor_wren"
    assert ui._slug("Tender Iris") == "tender_iris"
    assert ui._char_png_for("zz_absent_character", "down") is None
    canvas, B, cyc = ui._fit_png_char(pygame.Surface((20, 30), pygame.SRCALPHA))
    assert canvas.get_size() == (B, B) and B == int(C.TILE * 1.8)

    cdir = assets.path("sprites", "characters")
    os.makedirs(cdir, exist_ok=True)
    idp = os.path.join(cdir, "ztest_npc.png")
    rolep = os.path.join(cdir, "ztest_role.png")
    pal = ((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0))
    try:
        red = pygame.Surface((4, 4), pygame.SRCALPHA); red.fill((255, 0, 0, 255))
        green = pygame.Surface((4, 4), pygame.SRCALPHA); green.fill((0, 255, 0, 255))
        pygame.image.save(red, idp)
        pygame.image.save(green, rolep)
        ui._char_png_cache.clear()
        # id present -> id wins over role
        spr, _, _ = ui._render_char(pal, "down", 0, key="ztest_npc", role="ztest_role")
        assert b"\xff\x00\x00\xff" in pygame.image.tobytes(spr, "RGBA")
        # id absent -> falls back to role
        ui._char_png_cache.clear()
        spr2, _, _ = ui._render_char(pal, "down", 0, key="zz_absent_character", role="ztest_role")
        assert b"\x00\xff\x00\xff" in pygame.image.tobytes(spr2, "RGBA")
    finally:
        for p in (idp, rolep):
            if os.path.exists(p):
                os.remove(p)
        ui._char_png_cache.clear()


def test_bundled_sprites_cover_aethers_and_overworld_cast():
    from game import ui

    sprites = [ui._load_creature_png(sid) for sid in SPECIES]
    assert all(sprite is not None and sprite.get_bounding_rect().height for sprite in sprites)
    assert len({pygame.image.tobytes(sprite, "RGBA") for sprite in sprites}) == len(SPECIES)
    cast = {ui._slug(npc["name"]) for entry in M.MAP_DEFS.values() for npc in entry.get("npcs", [])
            if not npc.get("sign") and not npc.get("creature")}
    for key in cast | {"player"}:
        for direction in ("down", "up", "right", "left"):
            sprite = ui._char_png_for(key, direction)
            assert sprite is not None and sprite.get_bounding_rect().height
    for direction in ("down", "up", "right", "left"):
        poses = [ui._char_png_for("player", direction, pose) for pose in (0, 1, 2)]
        assert all(sprite.get_bounding_rect().bottom == 39 for sprite in poses)
        assert len({pygame.image.tobytes(sprite, "RGBA") for sprite in poses}) == 3


def test_cached_map_scroll_and_water_animation():
    from unittest.mock import patch

    region = M.get_map("vale")
    whole = pygame.Surface((region.w * C.TILE, region.h * C.TILE))
    view = pygame.Surface((C.VIEW_W_PX, C.VIEW_H_PX))
    cam = (137, 51)
    with patch.object(pygame.time, "get_ticks", return_value=0):
        region.draw(view, *cam)
        assert 0 < len(region._terrain_chunks) < 12
        region.draw(whole, 0, 0)
    expected = whole.subsurface(pygame.Rect(cam, view.get_size()))
    assert pygame.image.tobytes(view, "RGB") == pygame.image.tobytes(expected, "RGB")
    with patch.object(pygame.time, "get_ticks", return_value=220):
        region.draw(view, *cam)
    assert pygame.image.tobytes(view, "RGB") != pygame.image.tobytes(expected, "RGB")


def test_terrain_canopies_cross_chunk_boundaries_and_arena_biomes_differ():
    from game import battle_backdrops

    region = M.get_map("whisper")
    whole = pygame.Surface((region.w * C.TILE, region.h * C.TILE))
    # A border tree on row 8 extends above a horizontal terrain chunk boundary.
    cam = (0, 8 * C.TILE - 20)
    crop = pygame.Surface((96, 72))
    region.draw(whole, 0, 0)
    region.draw(crop, *cam)
    assert pygame.image.tobytes(crop, "RGB") == pygame.image.tobytes(
        whole.subsurface(pygame.Rect(cam, crop.get_size())), "RGB"
    )
    _, _, crowns = region._terrain_chunk(0, 0)
    assert crowns.get_at((16, 8 * C.TILE - 3)).a > 0
    backgrounds = [battle_backdrops.backdrop(M.get_map(mid).biome) for mid in
                   ("vale", "whisper", "grove", "spring", "saltwind", "tidevault")]
    assert len({pygame.image.tobytes(bg, "RGB") for bg in backgrounds}) == len(backgrounds)


def test_bond_animation_holds_target_and_automatically_shows_result():
    from unittest.mock import Mock

    screen = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    for success, shakes in ((True, 4), (False, 0), (False, 2)):
        g = _save_with([("cindle", 12)], prime_crystal=1)
        other, target = make_wild("glimmer", 5), make_wild("driblet", 4)
        b = BattleState(_StubApp(g), [other, target], active_on_field=2)
        _drain(b)
        b._attempt_catch = Mock(return_value=(success, shakes))
        inp = Mock()
        inp.pressed.side_effect = lambda action: action == "confirm"
        inp.dir_repeat.return_value = None
        b._open_bond_menu()
        b.update(inp, 1 / 60)
        assert b.phase == "bond_target" and g.inventory.count("prime_crystal") == 1
        inp.dir_repeat.return_value = "down"
        b.update(inp, 1 / 60)
        animation = b._bond_fx
        assert animation.foe is target and b._visible_foes() == [other, target]
        assert g.inventory.count("prime_crystal") == 0
        assert (target in g.party.members) is success
        for _ in range(45):
            b.update(inp, 1 / 60)
        assert b._bond_fx is animation
        assert b.msg_queue[0][0].startswith("You played")
        b.draw(screen)
        while b._bond_fx:
            b.update(inp, 1 / 60)
        assert b.msg_queue[0][0] == (f"Gotcha! {target.name} was bonded!" if success
                                    else f"{target.name} broke free!")
        assert b._visible_foes() == ([other] if success else [other, target])
        _drain(b)


def test_audio_is_safe_without_device_or_files():
    # #13: the audio plumbing never raises - no device, no track files, muted, etc.
    import game.audio as A
    A.set_volume(0.5); assert abs(A.get_volume() - 0.5) < 1e-6
    A.set_volume(9);   assert A.get_volume() == 1.0       # clamped high
    A.set_volume(-3);  assert A.get_volume() == 0.0       # clamped low
    A.set_muted(True); assert A.is_muted() is True
    assert A.toggle_muted() is False and A.is_muted() is False
    A.apply_settings(True, 0.3)
    assert A.is_muted() is True and abs(A.get_volume() - 0.3) < 1e-6
    A.apply_settings(False, 0.6)
    A.init()                                  # guarded; safe with a dummy/no device
    A.play_music("overworld"); A.play_music("overworld"); A.play_music("battle")
    A.sfx("hit"); A.sfx("levelup"); A.sfx("nope_missing")
    A.play_music(None); A.sfx(None)           # tolerate empty names
    A.stop_music()


def test_audio_settings_round_trip():
    # #13: mute/volume persist through save/load and default safely on old saves
    g = GameData()
    assert g.audio_muted is False and abs(g.audio_volume - 0.6) < 1e-6
    g.audio_muted, g.audio_volume = True, 0.25
    g2 = GameData.from_dict(g.serialize())
    assert g2.audio_muted is True and abs(g2.audio_volume - 0.25) < 1e-6
    d = g.serialize(); d.pop("audio_muted"); d.pop("audio_volume")
    g3 = GameData.from_dict(d)
    assert g3.audio_muted is False and abs(g3.audio_volume - 0.6) < 1e-6


# ---------------------------------------------------------------------------
# XP / leveling / evolution
# ---------------------------------------------------------------------------
def test_xp_curve_monotonic():
    prev = -1
    for lvl in range(1, MAX_LEVEL + 1):
        cur = xp_for_level(lvl)
        assert cur >= prev
        prev = cur


def test_xp_into_level_boundaries():
    # the animated EXP bar (#19) reads this 0..1 fraction; lock its contract
    a = make_wild("sparrk", 10)
    assert a.xp_into_level() == 0.0                 # fresh at a level start = empty
    cur, nxt = xp_for_level(10), xp_for_level(11)
    a.xp = int(cur + 0.5 * (nxt - cur))
    assert 0.45 < a.xp_into_level() < 0.55          # ~half full
    # monotonic within a level, and never reaches/exceeds 1.0 before level-up
    a.xp = cur + 1
    lo = a.xp_into_level()
    a.xp = nxt - 1
    hi = a.xp_into_level()
    assert lo < hi < 1.0
    # at max level the fraction is defined (the bar special-cases it to full)
    mx = make_wild("sparrk", MAX_LEVEL)
    assert mx.xp_into_level() == 0.0


def test_agility_stat():
    # derived from speed + shape: birds/fish are nimbler, rocks slower
    assert base_agility(SPECIES["plumage"]) > SPECIES["plumage"]["base"][3]   # bird
    assert base_agility(SPECIES["finnow"]) > SPECIES["finnow"]["base"][3]     # fish
    assert base_agility(SPECIES["pebblit"]) < SPECIES["pebblit"]["base"][3]   # rock
    # blobs default to their speed value
    assert base_agility(SPECIES["cindle"]) == SPECIES["cindle"]["base"][3]
    # leveled agility scales and is always >= 1
    a = Aether("plumage", 30)
    assert a.raw_stat("agi") >= 1
    assert Aether("plumage", 40).raw_stat("agi") > Aether("plumage", 5).raw_stat("agi")


def test_special_stats():
    # casters lean special, bruisers lean physical
    assert base_spatk(SPECIES["glimmer"]) >= SPECIES["glimmer"]["base"][1]   # wisp
    assert base_spatk(SPECIES["pebblit"]) < SPECIES["pebblit"]["base"][1]    # rock
    assert base_spdef(SPECIES["coralisk"]) >= 1
    a = Aether("glimmer", 20)
    for k in ("spatk", "spdef"):
        assert a.raw_stat(k) >= 1
    # higher-level special stats scale up
    assert Aether("glimmer", 40).raw_stat("spatk") > Aether("glimmer", 5).raw_stat("spatk")


def test_character_stats_round_trip():
    g = GameData()
    assert g.charisma == 3 and g.luck == 3 and g.insight == 3 and g.vitality == 3
    g.charisma, g.luck, g.insight, g.vitality = 7, 5, 6, 4
    g2 = GameData.from_dict(g.serialize())
    assert (g2.charisma, g2.luck, g2.insight, g2.vitality) == (7, 5, 6, 4)
    # old saves without the fields fall back to defaults
    g3 = GameData.from_dict({"party": {}, "inventory": {}})
    assert (g3.charisma, g3.luck, g3.insight, g3.vitality) == (3, 3, 3, 3)


def test_rare_items_and_finds():
    import random
    from game.menus import apply_field_item
    # Premium healing items are sold at rank; the Aether Card is a quest reward.
    for iid in RARE_STOCK:
        assert iid in ITEMS and ITEMS[iid]["price"] >= 800
    assert RARE_STOCK_RANK >= 1
    assert "aether_crystal" not in SHOP_STOCK and "aether_crystal" not in RARE_STOCK
    # field finds: only valid ids or None; Luck raises the hit rate
    rng = random.Random(1)
    lo = sum(roll_field_find(0, rng) is not None for _ in range(5000))
    rng = random.Random(1)
    hi = sum(roll_field_find(10, rng) is not None for _ in range(5000))
    assert hi > lo and lo > 0
    rng = random.Random(5)
    for _ in range(1000):
        f = roll_field_find(8, rng)
        assert f is None or f in ITEMS
        assert f != "aether_crystal"
    # Full Restore heals HP + MP and cures status
    a = Aether("cindle", 25)
    a.hp = 1
    a.mp = 0
    a.status = "poison"
    g = GameData()
    g.inventory.add("full_restore", 1)
    msg = apply_field_item(g, "full_restore", a)
    assert msg and a.hp == a.max_hp and a.mp == a.max_mp and a.status is None
    assert g.inventory.count("full_restore") == 0
    # Max Revive brings a fainted Aether back to full
    b = Aether("driblet", 25)
    b.hp = 0
    g.inventory.add("max_revive", 1)
    assert apply_field_item(g, "max_revive", b) and b.hp == b.max_hp


def test_character_leveling():
    g = GameData()
    assert g.char_level == 1 and g.char_xp == 0
    # curve grows with level
    assert char_xp_for_level(2) > char_xp_for_level(1)
    base_cha = g.charisma
    ev = g.gain_char_xp(char_xp_for_level(1))   # exactly one level
    assert g.char_level == 2 and len(ev) == 1 and ev[0][0] == "level"
    # first level-up raises Charisma (first in the cycle)
    assert g.charisma == base_cha + 1
    # a big dump multi-levels and stays within cap
    g.gain_char_xp(100000)
    assert g.char_level == CHAR_MAX_LEVEL
    # round-trips
    g2 = GameData.from_dict(g.serialize())
    assert g2.char_level == g.char_level and g2.char_xp == g.char_xp


def test_catch_rank_gate():
    g = GameData()
    g.char_level = 1
    g.party.add(Aether("cindle", 8))
    g.inventory.add("bond_crystal", 2)
    app = _StubApp(g)
    foe = Aether("magmaw", 30)            # far above rank 1
    b = BattleState(app, [foe], kind="wild", can_catch=True)
    while b.phase == "msg":
        b._advance_message()
    consumed = b.take_item("bond_crystal")
    assert consumed is False                       # gate blocked the throw
    assert g.inventory.count("bond_crystal") == 2  # crystal not spent
    assert b.outcome is None                        # battle continues


def test_gain_xp_levels_and_evolves():
    a = Aether("cindle", 5)
    assert a.species_id == "cindle"
    # dump enough XP to blow past the evolution level (16)
    need = xp_for_level(20)
    events = a.gain_xp(need)
    kinds = [e[0] for e in events]
    assert "level" in kinds
    assert "evolve" in kinds
    assert a.species_id == "pyrachs"
    assert a.level >= 16


def test_move_cap():
    a = Aether("pyrachs", MAX_LEVEL)
    assert len(a.moves) <= 4


# ---------------------------------------------------------------------------
# Move-learning: 4-move cap replace/skip (#18)
# ---------------------------------------------------------------------------
def test_apply_move_choice_under_cap_appends():
    moves = ["strike", "ember"]
    out = apply_move_choice(moves, "flamefang", slot=None)
    assert out == ["strike", "ember", "flamefang"]   # room -> just added
    assert moves == ["strike", "ember"]              # input not mutated


def test_apply_move_choice_replaces_chosen_slot_at_cap():
    moves = ["strike", "ember", "flamefang", "screech"]
    out = apply_move_choice(moves, "inferno", slot=1)
    assert out == ["strike", "inferno", "flamefang", "screech"]  # slot 1 replaced
    assert "ember" not in out and out.count("inferno") == 1


def test_apply_move_choice_skip_leaves_moves_untouched():
    moves = ["strike", "ember", "flamefang", "screech"]
    assert apply_move_choice(moves, "inferno", slot=None) == moves


def test_apply_move_choice_known_move_is_noop():
    moves = ["strike", "ember", "flamefang", "screech"]
    assert apply_move_choice(moves, "ember", slot=2) == moves   # already known


def test_apply_move_choice_bad_slot_raises():
    moves = ["strike", "ember", "flamefang", "screech"]
    raised = False
    try:
        apply_move_choice(moves, "inferno", slot=9)
    except ValueError:
        raised = True
    assert raised


def test_gain_xp_emits_learn_at_cap_without_dropping():
    a = Aether("zephlit", 12)                 # [strike, gust, airslash, meditate]
    assert len(a.moves) == MAX_MOVES
    before = list(a.moves)
    events = a.gain_xp(xp_for_level(13) - a.xp)   # level 13 -> learns tailwind
    assert ("learn", "tailwind") in events
    assert ("move", "Tailwind") not in [(e[0], e[1] if len(e) > 1 else None) for e in events]
    assert a.moves == before                  # nothing silently dropped


def test_learn_or_replace_applies_decision():
    a = Aether("zephlit", 12)
    a.gain_xp(xp_for_level(13) - a.xp)
    # replace slot 0 (strike) with tailwind
    assert a.learn_or_replace("tailwind", 0) is True
    assert a.moves[0] == "tailwind" and "strike" not in a.moves
    # skipping a fresh candidate changes nothing
    assert a.learn_or_replace("cyclone", None) is False
    assert "cyclone" not in a.moves


def test_battle_take_learn_replace_and_skip():
    # the battle queues a cap-learn and resolves it via take_learn
    random.seed(0)
    g = GameData(); g.char_level = 30
    a = Aether("zephlit", 12)
    g.party.add(a)
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    # simulate the level-13 learn arriving from an XP award
    b._pending_learns.append((a, "tailwind"))
    b.take_learn(1)                            # replace airslash (slot 1)
    _drain(b)
    assert a.moves[1] == "tailwind" and len(a.moves) == MAX_MOVES
    assert not b._pending_learns
    # a second offer, skipped, leaves the set alone
    keep = list(a.moves)
    b._pending_learns.append((a, "cyclone"))
    b.take_learn(None)
    _drain(b)
    assert a.moves == keep and "cyclone" not in a.moves


def test_evolution_defers_cap_learn_instead_of_dropping():
    # an evolved creature at the move cap must OFFER its new move, not silently
    # drop one. cindle (->pyrachs at 16) is full at lv15, learns inferno at 18.
    a = Aether("cindle", 15)
    assert a.moves == ["strike", "ember", "flamefang", "screech"]
    before = list(a.moves)
    events = a.gain_xp(xp_for_level(19) - a.xp)
    assert ("evolve", "Cindle", "Pyrachs") in events
    assert ("learn", "inferno") in events       # deferred, not auto-applied
    assert a.moves == before                     # nothing dropped on its own
    # the player's choice still applies normally
    assert a.learn_or_replace("inferno", 3) is True
    assert a.moves == ["strike", "ember", "flamefang", "inferno"]


# ---------------------------------------------------------------------------
# Reorder a creature's moves (#20)
# ---------------------------------------------------------------------------
def test_move_to_reorders():
    a = Aether("zephlit", 12)                 # [strike, gust, airslash, meditate]
    base = list(a.moves)
    assert a.move_to(0, 2) is True            # pull strike to index 2
    assert a.moves == ["gust", "airslash", "strike", "meditate"]
    # the set of moves is preserved, only the order changed
    assert sorted(a.moves) == sorted(base)


def test_move_to_edge_cases():
    a = Aether("zephlit", 12)
    keep = list(a.moves)
    assert a.move_to(1, 1) is False           # same slot -> no-op
    assert a.move_to(0, 9) is False           # out of range -> no-op
    assert a.move_to(-1, 0) is False
    assert a.moves == keep


def test_swap_moves():
    a = Aether("zephlit", 12)
    assert a.swap_moves(0, 3) is True
    assert a.moves == ["meditate", "gust", "airslash", "strike"]
    assert a.swap_moves(2, 2) is False        # same index
    assert a.swap_moves(0, 7) is False        # out of range


def test_move_order_round_trips_through_save():
    a = Aether("zephlit", 12)
    a.move_to(3, 0)                            # meditate -> front
    order = list(a.moves)
    restored = Aether.from_dict(a.serialize())
    assert restored.moves == order             # order preserved across save/load


def test_pause_move_reorder_grab_move_drop():
    # the pause-menu reorder UI (#20): C enters reorder, A grabs, up/down slides
    # the grabbed move via swap_moves, A drops it.
    from game.menus import PauseMenuState

    class _In:
        def __init__(self, frames): self.frames, self.i = frames, -1
        def step(self): self.i += 1
        def pressed(self, a): return a in self.frames[self.i].get("press", ())
        def dir_repeat(self): return self.frames[self.i].get("dir")

    def _one(frame):
        x = _In([frame]); x.step(); return x

    g = GameData()
    a = Aether("zephlit", 12)                  # 4 moves at the cap
    g.party.add(a)
    g.party.add(make_wild("tidewyrm", 10))
    before = list(a.moves)
    ps = PauseMenuState(_StubApp(g))
    ps._build_party()

    # C enters reorder mode
    ps._update_party(_one({"press": ("menu",)}))
    assert ps.mode == "reorder"

    # grab move 0, slide it down twice (-> index 2), drop
    script = _In([
        {"press": ("confirm",)},               # grab slot 0
        {"dir": "down"},                        # -> swaps 0,1
        {"dir": "down"},                        # -> swaps 1,2
        {"press": ("confirm",)},                # drop
    ])
    for _ in range(4):
        script.step(); ps._update_reorder(script)
    assert ps._reorder_held is None
    assert a.moves[2] == before[0]             # the grabbed move moved two down
    assert a.moves[:2] == before[1:3]          # the two it passed shifted up
    assert sorted(a.moves) == sorted(before)   # nothing gained or lost

    # B exits reorder back to the party screen
    ps._update_reorder(_one({"press": ("cancel",)}))
    assert ps.mode == "party"


def test_level_cap():
    a = Aether("magmaw", 5)
    a.gain_xp(xp_for_level(MAX_LEVEL) * 4)
    assert a.level == MAX_LEVEL


# ---------------------------------------------------------------------------
# Party / inventory / save round-trip
# ---------------------------------------------------------------------------
def test_party_overflow_to_reserve():
    p = Party()
    for _ in range(Party.MAX_ACTIVE):
        assert p.add(Aether("sprigit", 4)) == "party"
    assert p.add(Aether("sprigit", 4)) == "reserve"
    assert len(p.members) == Party.MAX_ACTIVE
    assert len(p.reserve) == 1


def test_inventory_basic():
    inv = Inventory()
    inv.add("salve", 3)
    assert inv.count("salve") == 3
    assert inv.has("salve")
    inv.remove("salve")
    assert inv.count("salve") == 2
    inv.remove("salve", 5)
    assert inv.count("salve") == 0
    assert not inv.has("salve")


def test_save_round_trip():
    g = GameData()
    g.party.add(Aether("cindle", 8))
    g.party.add(make_starter("driblet"))
    g.inventory.add("bond_crystal", 4)
    g.money = 1234
    g.set_flag("got_starter_kit")
    g.map_id, g.px, g.py, g.facing = "grove", 12, 7, "left"
    import tempfile
    path = os.path.join(tempfile.gettempdir(), "aether_test_save.json")
    g.save_to_file(path)
    h = GameData.load_from_file(path)
    assert h.money == 1234
    assert h.has_flag("got_starter_kit")
    assert (h.map_id, h.px, h.py, h.facing) == ("grove", 12, 7, "left")
    assert len(h.party.members) == 2
    assert h.party.members[0].species_id == "cindle"
    assert h.party.members[0].level == 8
    assert h.inventory.count("bond_crystal") == 4
    os.remove(path)


# ---------------------------------------------------------------------------
# Maps: shape, validation, connectivity
# ---------------------------------------------------------------------------
def test_maps_rectangular_and_valid():
    core = {"vale", "whisper", "grove", "spring"}
    assert core <= set(M.ALL_MAP_IDS), "core story maps missing"
    assert len(M.ALL_MAP_IDS) >= 4
    for mid in M.ALL_MAP_IDS:
        m = M.get_map(mid)
        widths = {len(row) for row in M.MAP_DEFS[mid]["grid"]}
        assert len(widths) == 1, f"{mid} rows are not equal length"
        assert m.validate(opened_flags=set()) == [], f"{mid} failed validate()"


def _arrival_tiles(map_id):
    """Every tile the player can spawn on in this map (warp targets + start)."""
    tiles = []
    for src in M.ALL_MAP_IDS:
        m = M.get_map(src)
        for w in m.warps.values():
            if w["to"] == map_id:
                tiles.append((w["tx"], w["ty"]))
    if map_id == "vale":
        tiles.append((8, 8))
        tiles.append((19, 8))
    return tiles


def _flood(m, starts, blocked=()):
    seen = set()
    q = deque()
    for s in starts:
        if s not in blocked and m.tile_walkable(*s):
            seen.add(s)
            q.append(s)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in seen and n not in blocked and m.tile_walkable(*n):
                seen.add(n)
                q.append(n)
    return seen


def test_map_connectivity():
    for mid in M.ALL_MAP_IDS:
        m = M.get_map(mid)
        blocks = {(obj["x"], obj["y"]) for obj in m.npcs + m.chests}
        blocks |= {xy for xy, fixture in m.fixtures.items()
                   if fixture.get("block") and not fixture.get("unlock")}
        arrivals = _arrival_tiles(mid)
        reach = _flood(m, arrivals[:1], blocks)
        assert set(arrivals) <= reach, f"{mid}: at least one arrival is isolated or blocked"
        assert reach, f"{mid}: no reachable tiles from arrivals"
        for (wx, wy) in m.warps:
            assert (wx, wy) in reach, f"{mid}: warp ({wx},{wy}) unreachable"

        def neighbour_reachable(x, y):
            return any((x + dx, y + dy) in reach
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        for n in m.npcs:
            assert neighbour_reachable(n["x"], n["y"]), \
                f"{mid}: npc {n.get('name')} unreachable"
        for ch in m.chests:
            assert neighbour_reachable(ch["x"], ch["y"]), \
                f"{mid}: chest {ch.get('item')} unreachable"
        for (x, y), fixture in m.fixtures.items():
            assert neighbour_reachable(x, y), f"{mid}: fixture {fixture['name']} unreachable"
            if fixture.get("talk_to"):
                assert any(n["name"] == fixture["talk_to"] for n in m.npcs)


def test_warp_targets_walkable():
    for mid in M.ALL_MAP_IDS:
        m = M.get_map(mid)
        for (sx, sy), w in m.warps.items():
            dest = M.get_map(w["to"])
            assert dest.tile_walkable(w["tx"], w["ty"]), \
                f"{mid} warp -> {w['to']} lands on a wall"
            assert m.tile_walkable(sx, sy), \
                f"{mid} warp source ({sx},{sy}) is not walkable"


# ---------------------------------------------------------------------------
# Battle logic
# ---------------------------------------------------------------------------
class _StubApp:
    def __init__(self, save):
        self.save = save
        self.stack = ["overworld"]
        self.popped = False

    def push(self, state):
        self.stack.append(state)

    def pop(self):
        self.popped = True
        self.stack.pop()


def _save_with(team, **items):
    g = GameData()
    for sid, lvl in team:
        g.party.add(Aether(sid, lvl))
    for iid, n in items.items():
        g.inventory.add(iid, n)
    return g


def _best_damage_move(a):
    affordable = [m for m in a.moves
                  if MOVES[m]["mp"] <= a.mp and MOVES[m]["power"] > 0]
    if not affordable:
        return a.moves[0]
    return max(affordable, key=lambda m: MOVES[m]["power"])


def _drain(b):
    while b.phase == "msg" and not getattr(b, "_done", False):
        b._advance_message()


def _autoplay(b, cap=800):
    guard = 0
    while b.outcome is None and guard < cap and not getattr(b, "_done", False):
        guard += 1
        if b.phase == "msg":
            b._advance_message()
        elif b.phase in ("menu", "fight"):
            move = _best_damage_move(b.active)
            b.take_fight(move if MOVES[move]["mp"] <= b.active.mp else "strike")
        elif b.phase == "force_swap":
            picked = False
            for i in b._bench_indices():
                if b.take_swap(i, forced=True):
                    picked = True
                    break
            if not picked:
                break
        elif b.phase == "learn":
            b.take_learn(None)            # autoplay declines new moves at the cap
        elif b.phase == "swap":
            b._open_action_menu()         # decline a cancelable swap, keep fighting
        else:
            b._advance_message()
    _drain(b)
    return b.outcome


def test_battle_wild_ko_wins():
    random.seed(1)
    g = _save_with([("pyrachs", 30)], bond_crystal=10)
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    assert _autoplay(b) == "win"


def test_battle_catch_weak_foe():
    random.seed(7)
    g = _save_with([("pyrachs", 40)], bond_crystal=20)
    foe = make_wild("sparrk", 5)
    foe.hp = 1
    b = BattleState(_StubApp(g), [foe], kind="wild")
    _drain(b)
    for _ in range(10):
        if b.phase == "menu":
            b.take_item("bond_crystal")
        _drain(b)
        if b.outcome == "caught":
            break
    assert b.outcome == "caught"
    assert len(g.party.members) == 2


def test_battle_trainer_reward_and_no_flee():
    random.seed(3)
    g = _save_with([("tidewyrm", 45), ("boulderon", 45)])
    start = g.money
    app = _StubApp(g)
    b = BattleState(app, [make_wild("zephlit", 6), make_wild("magmaw", 7)],
                    kind="trainer", opponent_name="Rival Kade", reward=240,
                    on_win=lambda o: None)
    assert b.can_run is False and b.can_catch is False
    assert _autoplay(b) == "win"
    assert g.money - start == 240
    assert app.popped is True


def test_battle_loss_invokes_callback():
    random.seed(5)
    g = _save_with([("cindle", 2)])
    flag = {"lost": False}
    b = BattleState(_StubApp(g), [make_wild("nullith", 45)], kind="boss",
                    on_lose=lambda: flag.__setitem__("lost", True))
    assert _autoplay(b) == "lose"
    assert flag["lost"] is True


# ---------------------------------------------------------------------------
# Robbery + recovery (#7)
# ---------------------------------------------------------------------------
def test_rob_takes_items_and_all_but_one_creature():
    g = _save_with([("pyrachs", 10), ("boulderon", 10), ("finnow", 10)],
                   salve=3, bond_crystal=2)
    g.rob("masked_bandit")
    # bag emptied into the stash
    assert g.inventory.items == {}
    assert g.stashes["masked_bandit"]["items"] == {"salve": 3, "bond_crystal": 2}
    # exactly one creature kept, the other two stashed
    assert len(g.party.members) == 1
    assert len(g.stashes["masked_bandit"]["creatures"]) == 2
    assert g.has_stash("masked_bandit")


def test_rob_keeps_a_healthy_creature():
    g = _save_with([("pyrachs", 10), ("boulderon", 10)])
    g.party.members[0].hp = 0          # first creature is fainted
    g.rob("masked_bandit")
    assert len(g.party.members) == 1
    assert not g.party.members[0].fainted   # kept the healthy one, not the KO'd one


def test_rob_with_lone_creature_keeps_it():
    g = _save_with([("pyrachs", 10)], salve=2)
    g.rob("masked_bandit")
    assert len(g.party.members) == 1                 # never left creatureless
    assert g.stashes["masked_bandit"]["creatures"] == []
    assert g.inventory.items == {}                    # items still taken


def test_recover_stash_restores_exactly():
    g = _save_with([("pyrachs", 10), ("boulderon", 10), ("finnow", 10)],
                   salve=3, ether=1)
    before_species = sorted(a.species_id for a in g.party.members)
    g.rob("masked_bandit")
    assert g.recover_stash("masked_bandit") is True
    # bag and party are whole again
    assert g.inventory.items == {"salve": 3, "ether": 1}
    assert sorted(a.species_id for a in g.party.members) == before_species
    assert not g.has_stash("masked_bandit")
    # recovering an empty stash is a no-op
    assert g.recover_stash("masked_bandit") is False


def test_stash_round_trips_through_save():
    g = _save_with([("pyrachs", 10), ("boulderon", 10)], salve=2)
    g.rob("masked_bandit")
    g2 = GameData.from_dict(g.serialize())
    assert g2.has_stash("masked_bandit")
    assert g2.stashes["masked_bandit"]["items"] == {"salve": 2}
    assert len(g2.stashes["masked_bandit"]["creatures"]) == 1
    # and it recovers correctly after a load
    assert g2.recover_stash("masked_bandit") is True
    assert g2.inventory.items == {"salve": 2}
    assert len(g2.party.members) == 2


def test_stash_defaults_empty_and_old_save_safe():
    g = GameData()
    assert g.stashes == {} and not g.has_stash("masked_bandit")
    g3 = GameData.from_dict({"party": {}, "inventory": {}})
    assert g3.stashes == {}


def test_robber_npc_is_wired():
    # the Masked Bandit on Whisper Route is flagged as a robber with a real team
    bandit = None
    for npc in M.get_map("whisper").npcs:
        if npc.get("robber"):
            bandit = npc
            break
    assert bandit is not None, "no robber NPC found on whisper route"
    assert bandit["robber"] == "masked_bandit"
    assert bandit.get("defeat_flag")
    for sid, lvl in bandit["battle"]:
        assert sid in SPECIES


# ---------------------------------------------------------------------------
# Active-hunting trainers: sight + pursuit math (#8)
# ---------------------------------------------------------------------------
def test_sight_cone_sees_player_straight_ahead():
    # NPC at (5,5) facing down sees a player directly below within range
    assert AI.in_sight_cone(5, 5, "down", 5, 7, sight=4) is True
    assert AI.in_sight_cone(5, 5, "down", 5, 9, sight=4) is True    # depth 4 == range
    assert AI.in_sight_cone(5, 5, "down", 5, 10, sight=4) is False  # depth 5 too far
    assert AI.in_sight_cone(5, 5, "down", 5, 3, sight=4) is False   # behind


def test_sight_cone_widens_with_distance():
    # one tile ahead: must be nearly dead-ahead (lateral <= 1)
    assert AI.in_sight_cone(5, 5, "down", 6, 6, sight=4) is True    # depth1 lat1
    assert AI.in_sight_cone(5, 5, "down", 7, 6, sight=4) is False   # depth1 lat2
    # three tiles ahead: cone is wider (lateral up to 3 allowed)
    assert AI.in_sight_cone(5, 5, "down", 8, 8, sight=4) is True    # depth3 lat3
    assert AI.in_sight_cone(5, 5, "down", 9, 8, sight=4) is False   # depth3 lat4


def test_sight_cone_respects_facing():
    # facing right only sees to the right
    assert AI.in_sight_cone(5, 5, "right", 8, 5, sight=4) is True
    assert AI.in_sight_cone(5, 5, "left", 8, 5, sight=4) is False
    # the player's own tile is never a "sighting" (depth 0)
    assert AI.in_sight_cone(5, 5, "down", 5, 5, sight=4) is False


def test_step_toward_closes_larger_axis_first():
    assert AI.step_toward(0, 0, 5, 2) == (1, 0)     # x gap bigger -> step x
    assert AI.step_toward(0, 0, 2, 5) == (0, 1)     # y gap bigger -> step y
    assert AI.step_toward(0, 0, -3, 1) == (-1, 0)
    assert AI.step_toward(3, 3, 3, 3) == (0, 0)     # already there


def test_facing_toward_matches_step():
    assert AI.facing_toward(0, 0, 5, 0) == "right"
    assert AI.facing_toward(0, 0, -5, 0) == "left"
    assert AI.facing_toward(0, 0, 0, 5) == "down"
    assert AI.facing_toward(0, 0, 0, -5) == "up"


def test_hunter_npc_is_wired():
    # at least one hunting trainer exists with a sane sight range + a real team
    found = False
    for mid in M.ALL_MAP_IDS:
        for npc in M.get_map(mid).npcs:
            if npc.get("hunt"):
                found = True
                assert npc.get("battle"), f"{npc.get('name')} hunts but has no team"
                assert npc.get("defeat_flag")
                assert npc["hunt"].get("sight", 4) >= 1
    assert found, "no active-hunting trainer found on any map"


def test_hunter_spot_raises_alert_then_speaks():
    # spotting the player starts a "!" beat (turn to face them, no dialogue yet);
    # the alert dialogue fires only once the beat elapses (#8)
    from game.overworld import OverworldState

    class _App:
        def __init__(self, save): self.save, self.pushed = save, []
        def push(self, st): self.pushed.append(st)
        def pop(self): pass

    g = GameData()
    g.map_id = "whisper"            # Hiker Bem hunts here at (24, 14) facing down
    g.px, g.py, g.facing = 24, 17, "up"   # standing in his downward sight cone
    g.party.add(make_wild("sparrk", 8))
    ow = OverworldState(_App(g))
    hib = next(h for h in ow._hunters.values() if h["npc"]["name"] == "Hiker Bem")
    assert not hib["chasing"] and hib["exclaim"] == 0.0

    # the spot frame: beat starts, trainer faces the player, nothing said yet
    assert ow._update_hunters(0.0) is True
    assert hib["chasing"] and hib["exclaim"] > 0.0
    assert hib["facing"] == "down"
    assert ow.app.pushed == []

    # let the beat elapse -> exactly one alert dialogue is pushed
    for _ in range(120):
        ow._update_hunters(1 / 60)
        if ow.app.pushed:
            break
    assert hib["exclaim"] == 0.0
    assert len(ow.app.pushed) == 1


# ---------------------------------------------------------------------------
# Quests
# ---------------------------------------------------------------------------
def test_quest_table_integrity():
    assert Q.MAIN_QUEST_ID in Q.QUESTS
    assert Q.QUESTS[Q.MAIN_QUEST_ID]["main"] is True
    valid = ("talk", "defeat", "bond", "collect", "reach", "flag")
    for qid, q in Q.QUESTS.items():
        for key in ("title", "desc", "giver", "objectives", "rewards"):
            assert key in q, f"{qid} missing {key}"
        assert q["objectives"], f"{qid} has no objectives"
        for obj in q["objectives"]:
            assert obj["kind"] in valid, f"{qid} bad objective kind {obj['kind']}"
            assert obj.get("text")
            if obj["kind"] == "collect":
                assert obj["item"] in ITEMS
            if obj["kind"] == "bond" and obj.get("species"):
                assert obj["species"] in SPECIES
            if obj["kind"] == "reach":
                assert obj["map"] in M.ALL_MAP_IDS
        # reward items must be real
        for iid, n in q["rewards"].get("items", []):
            assert iid in ITEMS and n >= 1


def test_quest_state_defaults_and_round_trip():
    g = GameData()
    assert g.quests == {} and g.quest_step == {}
    assert Q.status(g, "main") == Q.NOT_STARTED
    Q.start(g, "main")
    assert Q.is_active(g, "main")
    g2 = GameData.from_dict(g.serialize())
    assert Q.status(g2, "main") == Q.ACTIVE
    assert Q.step_index(g2, "main") == Q.step_index(g, "main")
    # old saves without quest fields fall back cleanly
    g3 = GameData.from_dict({"party": {}, "inventory": {}})
    assert g3.quests == {} and g3.quest_step == {}


def test_quest_start_is_idempotent():
    g = GameData()
    first = Q.start(g, "pell_salves")
    assert first  # got a start message
    assert Q.start(g, "pell_salves") is None  # already active -> no-op
    assert Q.start(g, "not_a_real_quest") is None


def test_collect_quest_advances_and_rewards():
    g = GameData()
    start_coin = g.money
    Q.start(g, "pell_salves")          # collect 3 salves
    assert Q.is_active(g, "pell_salves")
    g.inventory.add("salve", 2)
    assert Q.notify(g, "collect", item="salve") == []   # not enough yet
    assert Q.is_active(g, "pell_salves")
    g.inventory.add("salve", 1)        # now at 3
    msgs = Q.notify(g, "collect", item="salve")
    assert any("complete" in m.lower() for m in msgs)
    assert Q.is_done(g, "pell_salves")
    assert g.money == start_coin + Q.QUESTS["pell_salves"]["rewards"]["coin"]


def test_bond_quest_species_specific():
    g = GameData()
    Q.start(g, "edda_finnow")          # bond a Finnow
    # bonding a non-Finnow does nothing
    g.party.add(Aether("cindle", 5))
    assert Q.notify(g, "bond", species="cindle") == []
    assert Q.is_active(g, "edda_finnow")
    # bonding a Finnow completes it
    g.party.add(Aether("finnow", 6))
    msgs = Q.notify(g, "bond", species="finnow")
    assert Q.is_done(g, "edda_finnow")
    assert g.inventory.count("greater_salve") >= 2   # reward granted


def test_wren_refines_cards_from_exploration():
    from unittest.mock import Mock, patch
    from game.menus import CardUpgradeState, DialogueState, PauseMenuState
    from game.overworld import OverworldState

    def press(state, action):
        inp = Mock()
        inp.pressed.side_effect = lambda key: key == action
        inp.dir_repeat.return_value = None
        state.update(inp, 1 / 60)

    def finish_dialogue(app):
        for _ in range(16):
            if not isinstance(app.stack[-1], DialogueState):
                return
            press(app.stack[-1], "confirm")
        assert not isinstance(app.stack[-1], DialogueState)

    g = _save_with([("cindle", 5)], bond_crystal=1)
    g.started = True
    g.map_id, g.px, g.py, g.facing = "whisper", 26, 5, "right"
    app = _StubApp(g)
    route = OverworldState(app)
    assert route._interact() and g.inventory.count("sigil_shard") == 1
    finish_dialogue(app)
    assert not route._interact()  # the same chest only pays out once

    # The material is visible in the Bag and selecting it offers directions.
    bag = PauseMenuState(app)
    bag._build_bag()
    bag.menu.move("down")
    assert bag.menu.selected() == "sigil_shard"
    press(bag, "confirm")
    assert bag.mode == "bag" and "Mentor Wren" in bag.msg

    # Use the normal talk flow, preserving Wren's heal and checking the trade.
    g.map_id, g.px, g.py, g.facing = "vale", 19, 6, "up"
    g.party.members[0].hp = 1
    vale = OverworldState(app)
    assert vale._interact()
    assert g.party.members[0].hp == g.party.members[0].max_hp
    finish_dialogue(app)
    upgrade = app.stack[-1]
    assert isinstance(upgrade, CardUpgradeState)
    press(upgrade, "cancel")
    assert g.inventory.serialize() == {"bond_crystal": 1, "sigil_shard": 1}
    assert vale._interact()
    finish_dialogue(app)
    upgrade = app.stack[-1]
    press(upgrade, "confirm")
    assert g.inventory.serialize() == {"prime_crystal": 1} and g.money == 500
    assert upgrade.menu.selected() == "leave" and not upgrade.menu.items[0].enabled
    press(upgrade, "confirm")
    assert g.inventory.serialize() == {"prime_crystal": 1}

    # A crafted card survives save/load and a healthy wild foe can be bonded.
    restored = GameData.from_dict(g.serialize())
    assert restored.has_flag("chest_whisper_sigil")
    foe = Aether("thornkin", 4)
    b = BattleState(_StubApp(restored), [foe], kind="wild")
    _drain(b)
    b._open_bond_menu()
    assert b.menu.selected() == "prime_crystal" and foe.hp == foe.max_hp
    with patch("game.battle.random.random", return_value=0.72):
        press(b, "confirm")
    assert b.outcome == "caught" and b._bond_fx is not None
    assert restored.inventory.count("prime_crystal") == 0


def test_low_hp_improves_bond_card_odds():
    from unittest.mock import patch

    g = _save_with([("cindle", 5)])
    foe = Aether("thornkin", 4)
    battle = BattleState(_StubApp(g), [foe], kind="wild")
    with patch("game.battle.random.random", return_value=0.72):
        assert not battle._attempt_catch("bond_crystal")[0]
        foe.hp = foe.max_hp // 2
        assert battle._attempt_catch("bond_crystal")[0]


def test_first_bonds_requires_a_wild_bond_and_rewards_once():
    from unittest.mock import patch

    g = _save_with([("cindle", 5)], bond_crystal=1)
    g.started = True
    Q.start(g, "kade_starter_lesson")
    assert Q.is_active(g, "kade_starter_lesson") and not g.inventory.has("prime_crystal")
    foe = Aether("thornkin", 4)
    b = BattleState(_StubApp(g), [foe], kind="wild")
    _drain(b)
    with patch("game.battle.random.random", return_value=0.1):
        assert b.take_item("bond_crystal")
    assert Q.is_done(g, "kade_starter_lesson") and g.inventory.count("prime_crystal") == 1
    assert not Q.start(g, "kade_starter_lesson")
    legacy = g.serialize()
    legacy.update(flags=[], quests={}, quest_step={}, inventory={})
    restored = GameData.from_dict(legacy)
    Q.start(restored, "kade_starter_lesson")
    assert Q.is_done(restored, "kade_starter_lesson")
    assert restored.inventory.count("prime_crystal") == 1


def test_main_quest_full_walkthrough():
    g = GameData()
    Q.start(g, "main")
    obj = Q.current_objective(g, "main")
    assert obj["kind"] == "flag" and obj["flag"] == "got_starter_kit"
    # step 0: got starter
    g.set_flag("got_starter_kit")
    Q.notify(g, "flag", flag="got_starter_kit")
    assert Q.current_objective(g, "main")["kind"] == "reach"
    # walk the rest of the line in order
    g.set_flag("rival1_beaten")        # set ahead; reach gates it
    Q.notify(g, "reach", map="whisper")
    Q.notify(g, "defeat", flag="rival1_beaten")
    Q.notify(g, "reach", map="grove")
    g.set_flag("ranger1_beaten")
    Q.notify(g, "defeat", flag="ranger1_beaten")
    g.inventory.add("spring_key", 1)
    Q.notify(g, "collect", item="spring_key")
    Q.notify(g, "reach", map="spring")
    g.set_flag("nullith_beaten")
    msgs = Q.notify(g, "defeat", flag="nullith_beaten")
    assert Q.is_done(g, "main")
    assert any("complete" in m.lower() for m in msgs)
    # final reward landed
    assert g.inventory.count("aether_crystal") >= 1


def test_reach_only_advances_one_step_per_event():
    # two consecutive reach objectives must not both clear on a single warp
    g = GameData()
    Q.start(g, "main")
    g.set_flag("got_starter_kit")
    Q.notify(g, "flag", flag="got_starter_kit")   # now on "reach whisper"
    before = Q.step_index(g, "main")
    Q.notify(g, "reach", map="grove")             # wrong map: no advance
    assert Q.step_index(g, "main") == before


# ---------------------------------------------------------------------------
# iDentifi
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Status conditions & weather
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Multi-creature battles (2v1, 3v1)
# ---------------------------------------------------------------------------
def test_multi_enemy_field_setup():
    g = _save_with([("pyrachs", 40)])
    b = BattleState(_StubApp(g),
                    [make_wild("thornkin", 8), make_wild("sparrk", 8)],
                    kind="wild", active_on_field=2)
    # both foes are on the field at once, none held in reserve
    assert len(b.enemies) == 2 and b.enemy_reserve == []
    # the primary-target property points at a living foe
    assert b.enemy in b.enemies and not b.enemy.fainted
    # each foe has its own animation state
    assert all(id(f) in b._fx for f in b.enemies)


def test_multi_enemy_reserve_sends_out():
    g = _save_with([("pyrachs", 45)])
    team = [make_wild("thornkin", 6), make_wild("sparrk", 6), make_wild("magmaw", 6)]
    b = BattleState(_StubApp(g), team, kind="wild", active_on_field=2)
    assert len(b.enemies) == 2 and len(b.enemy_reserve) == 1
    # everything in the encounter is seen immediately (dex), reserve included
    for f in team:
        assert f.species_id in g.dex_seen


def test_multi_enemy_target_index_redirects_when_target_faints():
    g = _save_with([("pyrachs", 45)])
    a, b_foe = make_wild("thornkin", 5), make_wild("sparrk", 5)
    bt = BattleState(_StubApp(g), [a, b_foe], kind="wild", active_on_field=2)
    _drain(bt)
    # aim at foe 1, then kill it directly; the primary-target property redirects
    bt.target_index = 1
    b_foe.hp = 0
    assert bt.enemy is a and not bt.enemy.fainted


def test_multi_enemy_autoplay_wins():
    random.seed(11)
    g = _save_with([("pyrachs", 40), ("boulderon", 40)])
    b = BattleState(_StubApp(g),
                    [make_wild("thornkin", 6), make_wild("sparrk", 6)],
                    kind="wild", active_on_field=2)
    assert _autoplay(b) == "win"
    # both foes ended up fainted/removed
    assert all(f.fainted for f in b.enemy_team)


def test_multi_enemy_catch_one_continues_battle():
    random.seed(3)
    g = _save_with([("pyrachs", 45)], bond_crystal=30)
    weak = make_wild("sparrk", 5); weak.hp = 1
    strong = make_wild("magmaw", 8)
    b = BattleState(_StubApp(g), [weak, strong], kind="wild", active_on_field=2)
    _drain(b)
    # throw crystals at the weak primary target until it's bonded
    caught = False
    for _ in range(12):
        if b.phase == "menu":
            b.target_index = b.enemies.index(weak) if weak in b.enemies else 0
            b.take_item("bond_crystal")
        _drain(b)
        if weak not in b.enemies:
            caught = True
            break
    assert caught                                  # the weak foe was bonded
    assert weak.species_id in g.dex_bonded
    assert b.outcome is None                        # the other foe keeps fighting
    assert strong in b.enemies


def test_multi_enemy_all_foes_act_in_a_round():
    # with two foes, a single fight exchange lets BOTH foes act on the player
    random.seed(2)
    g = _save_with([("boulderon", 30)])
    foes = [make_wild("voltagon", 18), make_wild("galecrest", 18)]
    b = BattleState(_StubApp(g), foes, kind="wild", active_on_field=2)
    _drain(b)
    before = b.active.hp
    # player uses a weak move; both foes should retaliate in the same round
    b.take_fight("strike", target_index=0)
    _drain(b)
    assert b.active.hp < before     # took damage from (up to) two foes


def test_single_enemy_path_unchanged():
    # the classic 1v1 still behaves exactly as before
    random.seed(1)
    g = _save_with([("pyrachs", 30)], bond_crystal=10)
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    assert len(b.enemies) == 1 and b.enemy_reserve == []
    assert _autoplay(b) == "win"


# ---------------------------------------------------------------------------
# Ally-target healing / support (player picks which party member to aid)
# ---------------------------------------------------------------------------
def test_ally_move_detection():
    # only effects whose target is "ally" route to the ally-pick step
    assert BattleState._move_targets_ally("mend")        # heal -> ally
    assert BattleState._move_targets_ally("sharemind")   # heal_mp -> ally
    assert BattleState._move_targets_ally("cleanse")     # cure -> ally
    assert not BattleState._move_targets_ally("aquaheal")  # heal -> self
    assert not BattleState._move_targets_ally("ember")     # plain damage


def _battle_with_healer(active_sid, *bench, heal_move="mend"):
    """A party whose active has the healing move; the rest sit on the bench."""
    g = GameData()
    g.char_level = 30          # high rank so the level-30 healer always obeys
    healer = Aether(active_sid, 30)
    if heal_move not in healer.moves:
        healer.moves.append(heal_move)
    g.party.add(healer)
    for sid, lvl in bench:
        g.party.add(Aether(sid, lvl))
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    return g, b


def test_ally_heal_restores_selected_benched_ally_only():
    random.seed(0)
    g, b = _battle_with_healer("marlance", ("boulderon", 30), ("pyrachs", 30),
                               heal_move="mend")
    hurt = g.party.members[1]      # the benched Boulderon
    other = g.party.members[2]
    hurt.hp = 5
    other.hp = 7
    before_other = other.hp
    b.take_fight("mend", ally_index=1)   # aim Mend at the hurt benched ally
    _drain(b)
    assert hurt.hp > 5                    # the chosen ally was healed
    assert other.hp == before_other       # the wrong ally was never touched


def test_ally_heal_can_target_the_active_creature():
    random.seed(0)
    g, b = _battle_with_healer("marlance", ("boulderon", 30), heal_move="mend")
    active = b.active
    active.hp = max(1, active.max_hp // 4)
    before = active.hp
    b.take_fight("mend", ally_index=0)   # the active creature is index 0
    _drain(b)
    assert active.hp > before


def test_ally_mp_restore_targets_chosen_ally():
    random.seed(0)
    g, b = _battle_with_healer("glimmer", ("boulderon", 30), heal_move="sharemind")
    ally = g.party.members[1]
    ally.mp = 0
    b.take_fight("sharemind", ally_index=1)
    _drain(b)
    assert ally.mp > 0


def test_ally_cleanse_cures_chosen_ally_status():
    random.seed(0)
    g, b = _battle_with_healer("saltoad", ("boulderon", 30), heal_move="cleanse")
    ally = g.party.members[1]
    ally.status = "poison"
    b.take_fight("cleanse", ally_index=1)
    _drain(b)
    assert ally.status is None


def test_ally_heal_no_op_on_fainted_target():
    # take_fight must never resurrect a fainted ally with a heal
    random.seed(0)
    g, b = _battle_with_healer("marlance", ("boulderon", 30), heal_move="mend")
    downed = g.party.members[1]
    downed.hp = 0
    assert downed.fainted
    b.take_fight("mend", ally_index=1)
    _drain(b)
    assert downed.hp == 0 and downed.fainted


# ---------------------------------------------------------------------------
# Out-of-MP auto-offer swap (#25)
# ---------------------------------------------------------------------------
def test_active_out_of_mp_predicate():
    random.seed(0)
    g = GameData(); g.char_level = 30
    a = Aether("pyrachs", 20)         # has MP-costing moves
    g.party.add(a)
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    assert any(MOVES[m]["mp"] > 0 for m in a.moves)   # sanity: it has costed moves
    a.mp = a.max_mp
    assert b._active_out_of_mp() is False              # full MP -> fine
    a.mp = 0
    assert b._active_out_of_mp() is True               # drained -> out of gas


def test_out_of_mp_predicate_false_for_free_only_movesets():
    # a creature whose only move is the 0-MP fallback is never "out of MP"
    random.seed(0)
    g = GameData(); g.char_level = 30
    a = Aether("pyrachs", 20)
    a.moves = ["strike"]              # Strike costs 0 MP
    g.party.add(a)
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    a.mp = 0
    assert b._active_out_of_mp() is False


def test_out_of_mp_offers_swap_once_with_healthy_bench():
    random.seed(0)
    g = GameData(); g.char_level = 30
    a = Aether("pyrachs", 20)
    g.party.add(a)
    g.party.add(Aether("boulderon", 20))   # healthy bench to swap to
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    a.mp = 0
    b._post_round()
    assert b.after_phase == "offer_swap"
    _drain(b)
    assert b.phase == "swap"                # opened a cancelable swap menu
    assert b._low_mp_offered is True
    # it must not nag again on the next round while still empty
    a.mp = 0
    b._post_round()
    assert b.after_phase != "offer_swap"


def test_out_of_mp_no_offer_without_a_bench():
    random.seed(0)
    g = GameData(); g.char_level = 30
    a = Aether("pyrachs", 20)
    g.party.add(a)                          # lone creature: nothing to swap to
    b = BattleState(_StubApp(g), [make_wild("thornkin", 4)], kind="wild")
    _drain(b)
    a.mp = 0
    b._post_round()
    assert b.after_phase != "offer_swap"


# ---------------------------------------------------------------------------
# Bottom-of-screen layout: menus must never spill past the screen (#22)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Switch-out recommendation scorer (#24)
# ---------------------------------------------------------------------------
def test_matchup_score_offense_and_defense():
    # Ember beats Verdant on offense AND resists it on defense -> strongly favored
    assert matchup_score("Ember", "Verdant") > 0
    assert matchup_verdict("Ember", "Verdant") == "+"
    # the mirror is strongly against
    assert matchup_score("Verdant", "Ember") < 0
    assert matchup_verdict("Verdant", "Ember") == "-"


def test_matchup_score_neutral_pair_is_blank():
    # unrelated elements (no super/weak relation either way) net to zero
    assert matchup_score("Ember", "Bolt") == 0.0
    assert matchup_verdict("Ember", "Bolt") == ""


def test_matchup_score_aggregates_multiple_foes():
    # strong vs one foe, weak vs another -> they cancel to neutral
    assert matchup_score("Ember", ["Verdant", "Tide"]) == 0.0
    assert matchup_verdict("Ember", ["Verdant", "Tide"]) == ""
    # but two favorable foes stack
    assert matchup_score("Ember", ["Verdant", "Verdant"]) > 0
    assert matchup_verdict("Ember", ["Verdant", "Verdant"]) == "+"


def test_matchup_score_handles_none_and_string():
    assert matchup_score("Ember", None) == 0.0
    assert matchup_verdict("Ember", None) == ""
    # a single string foe-type works the same as a one-element list
    assert matchup_score("Ember", "Verdant") == matchup_score("Ember", ["Verdant"])


def test_swap_verdict_reflects_current_foe():
    # With levels matched and full HP, the verdict isolates the TYPE matchup:
    # vs a Verdant foe an Ember ally is + and a Verdant ally is neutral.
    random.seed(0)
    g = GameData(); g.char_level = 30
    g.party.add(Aether("boulderon", 6))        # active (Terra)
    g.party.add(Aether("cindle", 6))           # Ember  -> good into Verdant
    g.party.add(Aether("mawbug", 6))           # Verdant -> neutral into Verdant
    b = BattleState(_StubApp(g), [make_wild("thornkin", 6)], kind="wild")
    _drain(b)
    assert b.enemy.type == "Verdant"
    assert b._swap_verdict(0) == ""                      # the active gets no tag
    assert b._swap_verdict(1) == "+"                     # Ember favored vs Verdant
    assert b._swap_verdict(2) == ""                      # Verdant mirror: neutral
    # a fainted candidate gets no tag
    g.party.members[2].hp = 0
    assert b._swap_verdict(2) == ""


def test_swap_score_rewards_a_level_edge():
    # a neutral-type candidate that badly outlevels the foe still reads as a
    # good send-in; the reverse (badly underleveled) reads as a bad one.
    random.seed(0)
    g = GameData(); g.char_level = 30
    g.party.add(Aether("boulderon", 20))       # active
    g.party.add(Aether("mawbug", 35))          # Verdant, way above a Verdant foe
    g.party.add(Aether("puffcap", 5))          # Verdant, way below
    b = BattleState(_StubApp(g), [make_wild("thornkin", 20)], kind="wild")
    _drain(b)
    assert b._swap_verdict(1) == "+"           # neutral type but big level edge
    assert b._swap_verdict(2) == "-"           # neutral type but far underleveled


def test_swap_score_penalizes_low_health():
    # a type-favored candidate that's nearly fainted should NOT read as a
    # confident send-in (the HP penalty cancels the type edge).
    random.seed(0)
    g = GameData(); g.char_level = 30
    g.party.add(Aether("boulderon", 12))       # active
    g.party.add(Aether("cindle", 12))          # Ember, favored vs Verdant foe
    b = BattleState(_StubApp(g), [make_wild("thornkin", 12)], kind="wild")
    _drain(b)
    ally = g.party.members[1]
    ally.hp = ally.max_hp                        # healthy -> the type edge shows
    assert b._swap_verdict(1) == "+"
    ally.hp = 1                                  # near-fainted -> no longer "+"
    assert b._swap_verdict(1) != "+"


def test_menus_never_overflow_bottom_of_screen():
    # mirror the tallest battle menu anchors; all must clamp on-screen
    anchors = [
        (C.SCREEN_H - 132, 5, 22, False, 5),   # action menu
        (C.SCREEN_H - 150, 4, 22, True, 4),    # move / bond menu
        (C.SCREEN_H - 170, 5, 22, True, 5),    # item menu
        (C.SCREEN_H - 200, 6, 22, True, 6),    # foe / ally / item target
        (C.SCREEN_H - 210, 6, 22, True, 6),    # swap menu
    ]
    for y, vis, size, title, n in anchors:
        items = [MenuItem(f"Row {i}", i) for i in range(n)]
        m = Menu(items, 24, y, width=360, visible=vis, size=size,
                 title="T" if title else None)
        assert m.y + m.height() <= C.SCREEN_H, \
            f"menu at anchor {y} overflows: bottom={m.y + m.height()}"
        assert m.y >= 0


def test_status_table_integrity():
    for sid, st in STATUSES.items():
        for key in ("abbr", "color", "verb", "tick", "skip_chance",
                    "sleep", "phys_cut", "catch_mult"):
            assert key in st, f"{sid} missing {key}"
        assert len(st["color"]) == 3
        assert 0.0 <= st["tick"] <= 1.0
        assert 0.0 <= st["skip_chance"] <= 1.0
    # the classics are present
    assert {"poison", "burn", "paralysis", "sleep"} <= set(STATUSES)
    assert STATUSES["burn"]["phys_cut"] < 1.0          # burn weakens physical
    assert STATUSES["poison"]["tick"] > 0              # poison ticks
    assert STATUSES["sleep"]["sleep"] is True
    assert 1 <= SLEEP_MIN <= SLEEP_MAX


def test_weather_table_and_mult():
    for wid, w in WEATHER.items():
        for key in ("name", "blurb", "boost", "weaken", "chip", "immune"):
            assert key in w
    # rain boosts Tide, weakens Ember; neutral otherwise and for None
    assert weather_mult("rain", "Tide") == 1.5
    assert weather_mult("rain", "Ember") == 0.5
    assert weather_mult("rain", "Bolt") == 1.0
    assert weather_mult(None, "Tide") == 1.0
    assert weather_mult("sandstorm", None) == 1.0


def test_status_inflict_and_immune_to_second():
    random.seed(1)
    g = _save_with([("pyrachs", 30)])
    b = BattleState(_StubApp(g), [make_wild("thornkin", 10)], kind="wild")
    _drain(b)
    foe = b.enemy
    b._inflict_status(foe, "burn")
    assert foe.status == "burn"
    # a second status can't overwrite the first
    b._inflict_status(foe, "poison")
    assert foe.status == "burn"


def test_sleep_sets_turns_and_wakes():
    random.seed(2)
    g = _save_with([("pyrachs", 30)])
    b = BattleState(_StubApp(g), [make_wild("thornkin", 10)], kind="wild")
    _drain(b)
    foe = b.enemy
    b._inflict_status(foe, "sleep")
    assert foe.status == "sleep" and foe.status_turns >= SLEEP_MIN
    # _can_act ticks the sleep counter down and eventually wakes
    woke = False
    for _ in range(SLEEP_MAX + 2):
        acted = b._can_act(foe)
        if foe.status is None:        # woke up this call
            woke = True
            assert acted is True
            break
        assert acted is False         # still asleep -> lost the turn
    assert woke


def test_paralysis_can_skip_turn():
    random.seed(0)
    g = _save_with([("pyrachs", 30)])
    b = BattleState(_StubApp(g), [make_wild("thornkin", 10)], kind="wild")
    _drain(b)
    foe = b.enemy
    foe.status = "paralysis"
    # over many rolls, at least one turn is skipped (skip_chance > 0)
    skips = sum(0 if b._can_act(foe) else 1 for _ in range(200))
    assert skips > 0


def test_burn_reduces_physical_damage():
    random.seed(3)
    g = _save_with([("boulderon", 40)])    # uses physical Terra moves
    b = BattleState(_StubApp(g), [make_wild("thornkin", 30)], kind="wild")
    _drain(b)
    user, target = b.active, b.enemy
    pebble = MOVES["pebble"]               # a physical move
    # average a batch of rolls with and without burn to beat RNG variance
    def avg_dmg():
        random.seed(99)
        return sum(b._calc_damage(user, target, pebble)[0] for _ in range(80))
    user.status = None
    clean = avg_dmg()
    user.status = "burn"
    burned = avg_dmg()
    assert burned < clean


def test_weather_scales_damage_in_battle():
    random.seed(4)
    g = _save_with([("tidewyrm", 40)])     # Tide attacker
    target = make_wild("thornkin", 30)
    torrent = MOVES["torrent"]             # a Tide move
    def avg(weather):
        b = BattleState(_StubApp(g), [make_wild("thornkin", 30)], kind="wild",
                        weather=weather)
        _drain(b)
        random.seed(7)
        return sum(b._calc_damage(b.active, b.enemy, torrent)[0] for _ in range(80))
    assert avg("rain") > avg(None) > avg("sun")   # rain boosts Tide, sun weakens it


def test_status_tick_damages_in_post_round():
    random.seed(5)
    g = _save_with([("pyrachs", 40)])
    b = BattleState(_StubApp(g), [make_wild("boulderon", 40)], kind="wild")
    _drain(b)
    b.enemy.status = "poison"
    before = b.enemy.hp
    b._post_round()
    assert b.enemy.hp < before            # poison ticked


def test_status_catch_bonus_from_table():
    random.seed(6)
    g = _save_with([("pyrachs", 40)], bond_crystal=5)
    foe = make_wild("sparrk", 5)
    foe.hp = max(1, foe.max_hp // 2)
    b = BattleState(_StubApp(g), [foe], kind="wild")
    _drain(b)
    # sleep gives the biggest catch bonus in the table
    assert STATUSES["sleep"]["catch_mult"] >= STATUSES["poison"]["catch_mult"]
    foe.status = "sleep"
    random.seed(6)
    _, shakes_sleep = b._attempt_catch("bond_crystal")
    foe.status = None
    random.seed(6)
    _, shakes_none = b._attempt_catch("bond_crystal")
    assert shakes_sleep >= shakes_none


def test_weather_clears_outside_battle():
    # weather lives on the battle only; it never touches GameData/save
    g = _save_with([("pyrachs", 20)])
    assert not hasattr(g, "weather")
    b = BattleState(_StubApp(g), [make_wild("thornkin", 6)], kind="wild",
                    weather="rain")
    assert b.weather == "rain"


def test_pause_party_pick_swap_reorders():
    # #30: from the party list, A picks a creature, move the cursor, A again
    # swaps the two -> the lead order changes
    from game.menus import PauseMenuState

    class _In:
        def __init__(self, frames): self.frames, self.i = frames, -1
        def step(self): self.i += 1
        def pressed(self, a): return a in self.frames[self.i].get("press", ())
        def dir_repeat(self): return self.frames[self.i].get("dir")

    def _one(frame):
        x = _In([frame]); x.step(); return x

    class _App:
        def __init__(self, save): self.save = save
        def pop(self): pass

    g = GameData()
    for sid, lv in [("sparrk", 10), ("tidewyrm", 12), ("cindle", 8)]:
        g.party.add(make_wild(sid, lv))
    before = [m.species_id for m in g.party.members]
    ps = PauseMenuState(_App(g))
    ps._build_party()

    ps._update_party(_one({"press": ("confirm",)}))   # pick member 0
    assert ps.swap_sel == 0
    ps.menu.index = 2                                   # move cursor to member 2
    ps._update_party(_one({"press": ("confirm",)}))    # swap 0 <-> 2
    after = [m.species_id for m in g.party.members]
    assert ps.swap_sel is None
    assert after[0] == before[2] and after[2] == before[0] and after[1] == before[1]


def test_dex_defaults_empty():
    g = GameData()
    assert g.dex_seen == set() and g.dex_bonded == set()
    assert D.seen_count(g) == 0 and D.bonded_count(g) == 0
    assert D.entry_status(g, "cindle") == D.UNKNOWN


def test_identifi_label_in_ui():
    # #31: the creature log is "iDentifi" in the UI, never "Aetherdex"
    from game.menus import PauseMenuState

    class _App:
        def __init__(self, save): self.save = save
        def pop(self): pass

    g = GameData()
    g.party.add(make_wild("sparrk", 5))
    ps = PauseMenuState(_App(g))
    labels = [it.label for it in ps.menu.items]
    assert "iDentifi" in labels
    assert "Aetherdex" not in labels
    ps._build_dex()
    assert ps.menu.title == "iDentifi"


def test_dex_see_and_bond():
    g = GameData()
    assert g.dex_see("magmaw") is True          # first sighting
    assert g.dex_see("magmaw") is False         # already seen
    assert D.entry_status(g, "magmaw") == D.SEEN
    # bonding marks it bonded AND seen, and is idempotent
    assert g.dex_bond("sparrk") is True
    assert g.dex_bond("sparrk") is False
    assert "sparrk" in g.dex_seen and "sparrk" in g.dex_bonded
    assert D.entry_status(g, "sparrk") == D.BONDED


def test_dex_bonded_implies_seen():
    g = GameData()
    g.dex_bond("driblet")
    assert D.is_known(g, "driblet")
    # a bonded species can never be merely "seen" in the status
    assert D.entry_status(g, "driblet") == D.BONDED


def test_dex_completion_excludes_boss():
    g = GameData()
    # Guardians can be seen but never count toward bonded completion.
    assert {"nullith", "bellreign"} <= D.UNBONDABLE
    assert D.UNBONDABLE.isdisjoint(D.bondable_species())
    assert D.bondable_total() == D.total_species() - len(D.UNBONDABLE)
    # bond every bondable species -> dex complete even though boss isn't bonded
    for sid in D.bondable_species():
        g.dex_bond(sid)
    for sid in D.UNBONDABLE:
        g.dex_see(sid)
    assert D.is_complete(g)
    assert D.bonded_pct(g) == 1.0
    assert D.seen_count(g) == D.total_species()   # boss seen too


def test_dex_entry_view_hides_unknown():
    g = GameData()
    unk = D.entry_view(g, "galecrest")
    assert unk["known"] is False and unk["name"] == "?????" and unk["type"] is None
    g.dex_see("galecrest")
    known = D.entry_view(g, "galecrest")
    assert known["known"] is True
    assert known["name"] == SPECIES["galecrest"]["name"]
    assert known["type"] == SPECIES["galecrest"]["type"]
    # weak/resist mirror the type chart helpers
    assert known["weak"] == weaknesses(known["type"])
    assert known["resist"] == resistances(known["type"])


def test_dex_save_round_trip_and_party_backfill():
    g = GameData()
    g.dex_see("magmaw")
    g.dex_bond("cindle")
    h = GameData.from_dict(g.serialize())
    assert h.dex_seen == g.dex_seen and h.dex_bonded == g.dex_bonded
    # legacy save: a party member with no dex entry is backfilled as bonded+seen
    legacy = {"party": {"members": [Aether("thornkin", 6).serialize()]},
              "inventory": {}}
    h2 = GameData.from_dict(legacy)
    assert "thornkin" in h2.dex_bonded and "thornkin" in h2.dex_seen
    assert D.entry_status(h2, "thornkin") == D.BONDED


def test_dex_order_covers_all_species():
    order = D.order()
    assert set(order) == set(SPECIES)
    assert len(order) == len(SPECIES)


def test_quest_start_returns_announcement_even_when_first_step_auto_clears():
    # The main quest's first objective is a flag already set at grant time; start()
    # must still return the "New quest" announcement (regression: it was dropped).
    g = GameData()
    g.set_flag("got_starter_kit")
    lines = Q.start(g, "main")
    assert lines and any("new quest" in m.lower() for m in lines)
    # and it advanced past the satisfied flag step on start
    assert Q.current_objective(g, "main")["kind"] == "reach"


def test_quest_giver_offers_resolve():
    # every qid referenced by an NPC "offers" list must be a real quest
    for mid in M.ALL_MAP_IDS:
        for npc in M.get_map(mid).npcs:
            for qid in npc.get("offers", []):
                assert qid in Q.QUESTS, f"{npc.get('name')} offers unknown quest {qid}"


# ---------------------------------------------------------------------------
# Branching endings
# ---------------------------------------------------------------------------
def test_endings_table_integrity():
    assert E.DEFAULT_ENDING in E.ENDINGS
    for eid, e in E.ENDINGS.items():
        assert e["id"] == eid
        assert e["title"] and e["lines"]
        assert all(isinstance(ln, str) and ln for ln in e["lines"])


def test_endings_choose_is_total_and_defaults():
    # a fresh save (nothing done) gets the canonical restorer ending
    g = GameData()
    assert E.choose(g) == "restorer"
    assert E.choose(g) in E.ENDINGS


def _bond_fraction(g, frac):
    """Bond roughly `frac` of the bondable roster on the dex."""
    bondable = D.bondable_species()
    n = int(round(frac * len(bondable)))
    for sid in bondable[:n]:
        g.dex_bond(sid)


def test_ending_liberator_from_freeing():
    g = GameData()
    g.creatures_freed = 6      # freed more than the small bonded roster
    _bond_fraction(g, 0.05)
    assert E.choose(g) == "liberator"


def test_ending_guardian_from_bonds_and_kindness():
    g = GameData()
    _bond_fraction(g, 0.6)     # broad bond
    g.kindness = 6             # and generous
    assert E.choose(g) == "guardian"


def test_ending_collector_from_full_dex():
    g = GameData()
    _bond_fraction(g, 0.8)     # nearly the whole roster
    g.kindness = 0             # but not especially kind
    assert E.choose(g) == "collector"


def test_ending_restorer_is_fallback():
    g = GameData()
    _bond_fraction(g, 0.3)     # modest bond, no strong signal either way
    g.kindness = 1
    g.creatures_freed = 0
    assert E.choose(g) == "restorer"


def test_kindness_counter_round_trip_and_quest_bump():
    g = GameData()
    assert g.kindness == 0 and g.creatures_freed == 0
    # finishing a quest bumps kindness (helping the folk of Aetheria)
    Q.start(g, "pell_salves")
    g.inventory.add("salve", 3)
    Q.notify(g, "collect", item="salve")
    assert Q.is_done(g, "pell_salves")
    assert g.kindness == 1
    # round-trips, with old-save defaults
    g.creatures_freed = 4
    h = GameData.from_dict(g.serialize())
    assert h.kindness == 1 and h.creatures_freed == 4
    h2 = GameData.from_dict({"party": {}, "inventory": {}})
    assert h2.kindness == 0 and h2.creatures_freed == 0


# ---------------------------------------------------------------------------
# Saltwind expansion
# ---------------------------------------------------------------------------
def _world_at(save, mid, x, y, facing):
    from game.overworld import OverworldState
    save.map_id, save.px, save.py, save.facing = mid, x, y, facing
    app = _StubApp(save)
    world = OverworldState(app)
    app.stack[:] = [world]
    return world


def _dismiss_world_dialogue(world):
    from unittest.mock import Mock
    from game.menus import DialogueState
    inp = Mock()
    inp.pressed.side_effect = lambda action: action == "confirm"
    for _ in range(24):
        top = world.app.stack[-1]
        if not isinstance(top, DialogueState):
            return top
        top.update(inp, 2)
    raise AssertionError("Dialogue wait exceeded")


def _accept_guardian(world):
    from game.menus import ChoiceState
    choice = _dismiss_world_dialogue(world)
    assert isinstance(choice, ChoiceState)
    choice.update(_menu_input(action='confirm'), 0)
    return world.app.stack[-1]


def test_coast_story_from_legacy_save():
    from game.menus import DialogueState

    save = _save_with([("tidewyrm", 27), ("voltagon", 27)], prime_crystal=1)
    save.char_level = 28
    fen = _world_at(save, "saltwind", 18, 8, "up")
    assert fen._interact()
    assert Q.status(save, "coast_main") == Q.NOT_STARTED
    coast = _world_at(save, "breakwater", 12, 6, "up")
    assert coast._interact() and not save.has_flag("coast_lantern_dune")
    sea = _world_at(save, "breakwater", 28, 9, "up")
    sea.move_to = (28, 8)
    sea._on_arrive(None)
    assert sea._fade_warp is None and isinstance(sea.app.stack[-1], DialogueState)

    # A pre-expansion save only needs the original guardian flag.
    save = GameData.from_dict({**save.serialize(), "flags": ["nullith_beaten"], "quests": {"main": Q.DONE}})
    fen = _world_at(save, "saltwind", 18, 8, "up")
    assert fen._interact() and Q.step_index(save, "coast_main") == 0
    sea = _world_at(save, "breakwater", 28, 10, "right")
    assert sea._interact() and not save.has_flag("coast_lantern_sea")
    dune = _world_at(save, "breakwater", 12, 6, "up")
    assert dune._interact() and Q.step_index(save, "coast_main") == 1
    assert dune._interact() and Q.step_index(save, "coast_main") == 1
    save = GameData.from_dict(save.serialize())
    walk = _world_at(save, "breakwater", 7, 12, "up")
    assert walk._interact() and Q.step_index(save, "coast_main") == 2
    sea = _world_at(save, "breakwater", 28, 10, "right")
    assert sea._interact() and Q.step_index(save, "coast_main") == 3
    _dismiss_world_dialogue(sea)
    sea.move_to = (28, 8)
    sea._on_arrive(None)
    sea._do_warp()
    assert save.map_id == "tidevault"
    save.party.members[0].hp = 1
    sea.px, sea.py, sea.facing = 11, 10, "up"
    assert sea._interact() and save.party.members[0].hp == save.party.members[0].max_hp
    _dismiss_world_dialogue(sea)
    sea.px, sea.py = 11, 5
    assert sea._interact()
    battle = _accept_guardian(sea)
    assert isinstance(battle, BattleState) and not battle.can_catch and battle.weather == "rain"
    assert battle.biome == "vault"
    random.seed(7)
    assert _autoplay(battle) == "win"
    assert _dismiss_world_dialogue(sea) is sea  # Bellreign does not roll the Spring credits.
    assert save.has_flag("bellreign_calmed") and Q.step_index(save, "coast_main") == 4
    assert sea._interact() and _dismiss_world_dialogue(sea) is sea  # no repeat battle
    fen = _world_at(save, "saltwind", 18, 8, "up")
    assert fen._interact() and Q.is_done(save, "coast_main")
    assert save.inventory.count("prime_crystal") == 4
    money = save.money
    assert fen._interact() and save.money == money


def test_coast_fishing_and_satchel_turn_in():
    from unittest.mock import patch

    save = _save_with([("cindle", 6)], prime_crystal=1)
    pier = _world_at(save, "saltwind", 30, 8, "right")
    assert pier._interact() and _dismiss_world_dialogue(pier) is pier
    tavi = _world_at(save, "saltwind", 29, 8, "down")
    assert tavi._interact() and Q.is_active(save, "tavi_shoalfin")
    pier = _world_at(save, "saltwind", 30, 8, "right")
    with patch("game.maps.random.uniform", return_value=1):
        assert pier._interact()
        fishing = pier.app.stack[-1]
        fishing.update(_menu_input(action="confirm"), 0.4)
        assert fishing.result.startswith("Too early")
        fishing.update(_menu_input(action="confirm"), 0)
        fishing.update(_menu_input(action="confirm"), 1.1)
    battle = pier.app.stack[-1]
    assert isinstance(battle, BattleState) and battle.enemy.species_id == "shoalfin"
    assert battle.enemy.level == 5 and battle.can_catch
    _drain(battle)
    with patch.object(battle, "_attempt_catch", return_value=(True, 4)):
        assert battle.take_item("prime_crystal")
    _drain(battle)
    assert Q.step_index(save, "tavi_shoalfin") == 1
    tavi = _world_at(save, "saltwind", 29, 8, "down")
    assert tavi._interact() and Q.is_done(save, "tavi_shoalfin")
    assert any(a.species_id == "shoalfin" for a in save.party.members)

    shore = _world_at(save, "breakwater", 23, 16, "right")
    assert shore._interact()
    _dismiss_world_dialogue(shore)
    assert save.inventory.count("trade_satchel") == 1
    olin = _world_at(save, "chandlery_in", 9, 5, "up")
    assert olin._interact() and Q.is_done(save, "olin_cargo")
    assert not save.inventory.has("trade_satchel")
    assert save.inventory.count("greater_salve") == 2
    assert olin._interact() and save.inventory.count("greater_salve") == 2


def test_building_door_and_service_counters():
    from unittest.mock import Mock
    from game.menus import ShopState

    save = _save_with([("cindle", 5)], salve=2)
    vale = _world_at(save, "vale", 22, 14, "up")
    assert vale._interact()
    vale._do_warp()
    assert (save.map_id, save.px, save.py) == ("shop_in", 6, 7)
    vale.px, vale.py = 4, 4
    Q.start(save, "pell_salves")
    assert vale._interact()
    shop = _dismiss_world_dialogue(vale)
    assert isinstance(shop, ShopState) and shop.menu.selected() == "salve"
    inp = Mock()
    inp.dir_repeat.return_value = None
    inp.pressed.side_effect = lambda action: action == "confirm"
    shop.update(inp, 1 / 60)
    assert Q.is_done(save, "pell_salves") and save.inventory.count("salve") == 3
    clinic = _world_at(save, "clinic_in", 4, 4, "up")
    save.party.members[0].hp = 1
    assert clinic._interact() and save.party.members[0].hp == save.party.members[0].max_hp
    harbor = _world_at(save, "chandlery_in", 8, 4, "up")
    assert harbor._interact()
    shop = _dismiss_world_dialogue(harbor)
    assert isinstance(shop, ShopState) and shop.menu.selected() == "bond_crystal"


# ---------------------------------------------------------------------------
# Handoff features
# ---------------------------------------------------------------------------
def _menu_input(direction=None, action=None):
    from types import SimpleNamespace
    return SimpleNamespace(dir_repeat=lambda: direction, pressed=lambda key: key == action)


def test_spread_move_resolves_per_foe_and_keeps_reserve_safe():
    from unittest.mock import patch

    save = _save_with([("palewing", 23)])
    foes = [Aether(sid, 10) for sid in ("cindle", "glimmer", "brineback", "breezel")]
    battle = BattleState(_StubApp(save), foes, active_on_field=3)
    _drain(battle)
    foes[2].hp = 0
    first_hp, second_hp, reserve_hp = foes[0].hp, foes[1].hp, foes[3].hp
    first_mp = battle.active.mp
    with (patch("game.battle.random.random", side_effect=(0.0, 0.99)),
          patch.object(battle, "_calc_damage", return_value=(7, 2.0, False)) as damage):
        battle._use_move(battle.active, foes[0], "breakers", "player")
        assert damage.call_count == 1
    assert battle.active.mp == first_mp - MOVES["breakers"]["mp"]
    assert foes[0].hp == first_hp - 7 and foes[1].hp == second_hp and foes[3].hp == reserve_hp
    assert any("dodged" in text for text, _ in battle.msg_queue)
    battle._start_drain()
    assert battle._fx[id(foes[0])]["show"] == first_hp and len(battle._spread_fx) == 1
    battle._animate(battle._move_fx.impact)
    assert battle._fx[id(foes[0])]["show"] == first_hp - 7
    assert battle._fx[id(foes[1])]["show"] == second_hp and len(battle.dmg_pops) == 1


def test_spread_move_skips_picker_and_plays_victory_after_knockouts():
    from unittest.mock import patch

    save = _save_with([("palewing", 22)])
    save.char_level = 25
    battle = BattleState(_StubApp(save), [Aether("magmaw", 3), Aether("cindle", 3)], active_on_field=2)
    _drain(battle)
    battle.active.moves = ["breakers"]
    for foe in battle.enemies:
        foe.hp = 1
        battle._init_fx(foe)
    battle._open_move_menu()
    with patch("game.battle.random.random", return_value=0):
        battle._move_input(_menu_input(action="confirm"))
    assert battle.phase == "msg" and battle.outcome == "win" and len(battle._move_impact) == 2
    battle._animate(battle._move_fx.impact)
    assert [pop["val"] for pop in battle.dmg_pops] == [1, 1]
    assert battle._victory_t is None
    _drain(battle)
    assert battle._done and battle._victory_t == 0.0


def test_enemy_move_choice_uses_damage_and_avoids_wasted_status():
    save = _save_with([("magmaw", 25), ("cindle", 20)])
    enemy = Aether("palewing", 25)
    battle = BattleState(_StubApp(save), [enemy], weather="rain")
    enemy.moves = ["strike", "torrent", "aquaheal", "toxicspore"]
    assert battle._enemy_choose_move(enemy, battle.active) == "torrent"
    enemy.moves = ["strike", "aquaheal"]
    assert battle._enemy_choose_move(enemy, battle.active) == "strike"
    bench = save.party.members[1]
    battle._ally_target = bench
    bench.hp = enemy.hp = 1
    assert battle._enemy_choose_move(enemy, battle.active) == "aquaheal"
    battle._apply_effect(enemy, battle.active, MOVES["mend"]["effect"])
    assert enemy.hp > 1 and bench.hp == 1
    battle.active.status = "poison"
    enemy.moves = ["toxicspore", "strike"]
    assert battle._enemy_choose_move(enemy, battle.active) == "strike"


def test_held_charms_inventory_round_trip_and_combat():
    from unittest.mock import patch
    from game.menus import PauseMenuState

    save = _save_with([("cindle", 5)], keen_charm=1, bond_charm=1, moss_charm=1, salve=1)
    member = save.party.members[0]
    assert not save.equip(member, "salve") and not save.equip(Aether("cindle", 5), "keen_charm")
    menu = PauseMenuState(_StubApp(save))
    menu._build_party()
    menu.update(_menu_input(action="start"), 1 / 60)
    assert menu.mode == "gear" and menu.menu.selected() == "keen_charm"
    menu.update(_menu_input(action="confirm"), 1 / 60)
    assert member.held_item == "keen_charm" and not save.inventory.has("keen_charm")
    foe = Aether("finnow", 5)
    battle = BattleState(_StubApp(save), [foe])
    crit_rate = 1 / 16 + min(0.10, member.battle_stat("agi") / 900.0)
    with patch("game.battle.random.random", return_value=crit_rate + 0.04):
        assert battle._calc_damage(member, foe, MOVES["strike"])[2]
    threshold = ((foe.species['catch'] / 255) / 3 * (1 + 0.03 * save.luck)) ** 0.25
    with patch("game.battle.random.random", return_value=threshold * 1.025):
        assert not battle._attempt_catch("bond_crystal")[0]
        assert save.equip(member, "bond_charm") and battle._attempt_catch("bond_crystal")[0]
    assert save.equip(member, "moss_charm") and save.inventory.count("keen_charm") == 1
    battle._inflict_status(member, "poison")
    assert member.status is None
    battle._inflict_status(member, "burn")
    assert member.status == "burn"
    restored = GameData.from_dict(save.serialize())
    assert restored.party.members[0].held_item == "moss_charm"
    assert restored.equip(restored.party.members[0], None) and restored.inventory.count("moss_charm") == 1
    snapshot = member.serialize()
    snapshot.pop("held_item")
    assert Aether.from_dict(snapshot).held_item is None


def test_settings_controls_and_instant_text_page_behavior():
    from unittest.mock import patch
    from game.menus import DialogueState, PauseMenuState
    from game.ui import Textbox

    app = _StubApp(_save_with([("cindle", 5)]))
    menu = PauseMenuState(app)
    menu._build_settings()
    menu.update(_menu_input(direction="right"), 1 / 60)
    assert DialogueState(app, ["Hello."]).box.speed == 120.0
    menu.update(_menu_input(direction="right"), 1 / 60)
    assert DialogueState(app, ["Hello."]).box.revealed()
    box = Textbox("One\nTwo\nThree\nFour", speed=0)
    assert box.revealed() and box.confirm() == "more" and box.revealed()
    menu.update(_menu_input(direction="down"), 1 / 60)
    with patch("game.menus.audio.set_volume") as apply_volume:
        menu.update(_menu_input(direction="left"), 1 / 60)
    apply_volume.assert_called_once_with(0.5)
    menu.update(_menu_input(direction="down"), 1 / 60)
    with patch("game.menus.audio.set_muted") as apply_mute:
        menu.update(_menu_input(action="confirm"), 1 / 60)
    apply_mute.assert_called_once_with(True)
    restored = GameData.from_dict(app.save.serialize())
    assert restored.text_speed == "instant" and restored.audio_volume == 0.5 and restored.audio_muted
    assert GameData.from_dict({}).text_speed == "normal"
    assert BattleState(_StubApp(restored), [Aether("finnow", 5)]).msgbox.revealed()


def test_identifi_filters_keep_numbers_and_hide_unseen_names():
    from game.menus import PauseMenuState

    save = GameData()
    save.dex_see("bellreign")
    save.dex_bond("shoalfin")
    menu = PauseMenuState(_StubApp(save))
    menu._build_dex()
    assert "?????" in menu.menu.items[0].label
    menu.update(_menu_input(direction="right"), 1 / 60)
    assert [it.value for it in menu.menu.items] == ["shoalfin", "bellreign"]
    assert menu.menu.items[0].label == f"{D.order().index('shoalfin') + 1:02d} Shoalfin"
    menu.update(_menu_input(direction="right"), 1 / 60)
    assert [it.value for it in menu.menu.items] == ["shoalfin"]
    for element in ELEMENTS:
        menu.update(_menu_input(action="menu"), 1 / 60)
        assert menu._dex_element == element
        expected = "shoalfin" if SPECIES["shoalfin"]["type"] == element else None
        assert menu.menu.selected() == expected
    menu.update(_menu_input(action="menu"), 1 / 60)
    assert menu._dex_element is None and menu.menu.selected() == "shoalfin"


def test_save_slots_keep_legacy_save_and_confirm_replacement():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import Mock
    from game.save_slots import slot_path, load_slot
    from game.menus import SaveSlotState

    with TemporaryDirectory() as root:
        base = Path(root) / "spiritbound_save.json"
        old = GameData()
        old.money = 777
        old.save_to_file(base)
        slot_path(base, 2).write_text("{broken", encoding="utf-8")
        app = _StubApp(old)
        app.first_save_path = base
        title = Mock()
        picker = SaveSlotState(app, title, new=False)
        assert not picker.menu.items[1].enabled
        picker.update(_menu_input(action="confirm"), 0)
        assert title._continue.call_args.args[1].money == 777
        picker = SaveSlotState(app, title, new=True)
        picker.update(_menu_input(action="confirm"), 0)
        picker.update(_menu_input(action="cancel"), 0)
        assert load_slot(base).money == 777
        picker.menu.index = 2
        picker.update(_menu_input(action="confirm"), 0)
        assert title._new_game.call_args.args[0] == slot_path(base, 3)
        assert load_slot(slot_path(base, 3)).money == 500
        assert load_slot(base).money == 777


def test_title_continues_an_old_save_through_slot_one():
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from game.core import App
    from game.menus import SaveSlotState, TitleState
    from game.overworld import OverworldState

    with TemporaryDirectory() as root:
        base = Path(root) / "spiritbound_save.json"
        legacy = _save_with([("cindle", 10)]).serialize()
        for key in ("playtime", "world_clock", "blocks", "tonics_used"):
            legacy.pop(key)
        legacy.update(map_id="whisper", px=29, py=10, facing="right", started=True)
        base.write_text(json.dumps(legacy), encoding="utf-8")
        original = base.read_bytes()
        app = App.__new__(App)
        app.stack = []
        app.first_save_path = app.save_path = base
        app.push(TitleState(app))
        app.stack[-1].update(_menu_input(direction="down", action="confirm"), 0)
        assert isinstance(app.stack[-1], SaveSlotState)
        app.stack[-1].update(_menu_input(action="confirm"), 0)
        world = app.stack[-1]
        assert isinstance(world, OverworldState) and len(app.stack) == 1
        assert (world.map.id, world.px, world.py) == ("whisper", 29, 10)
        assert app.save_path == base and app.save.playtime == 0
        assert app.save.party.members[0].name == "Cindle"
        assert base.read_bytes() == original


def test_bag_order_survives_save_round_trip():
    from game.menus import PauseMenuState

    save = GameData()
    save.inventory.add("salve", 2)
    save.inventory.add("bond_crystal", 5)
    menu = PauseMenuState(_StubApp(save))
    menu._build_bag()
    menu.update(_menu_input(action="menu"), 0)
    menu.update(_menu_input(direction="down"), 0)
    menu.update(_menu_input(action="confirm"), 0)
    restored = GameData.from_dict(save.serialize())
    assert restored.inventory.ordered_ids() == ["bond_crystal", "salve"]
    assert restored.inventory.count("salve") == 2


def test_double_battle_queues_both_actors_and_redirects_after_knockout():
    from unittest.mock import patch

    save = GameData()
    save.char_level = 25
    save.party.add(Aether("galecrest", 20))
    save.party.add(Aether("palewing", 19))
    foes = [Aether("sprigit", 4), Aether("driblet", 4)]
    for foe in foes:
        foe.hp = 1
    battle = BattleState(_StubApp(save), foes, active_on_field=2, player_on_field=2)
    battle._open_action_menu()
    battle.take_fight("strike", target_index=0)
    assert battle.phase == "fight" and battle.active.name == "Palewing"
    assert [foe.hp for foe in foes] == [1, 1]
    battle._move_input(_menu_input(action="cancel"))
    assert battle.active.name == "Galecrest" and not battle._commands
    with patch("game.battle.random.random", return_value=0.25):
        battle.take_fight("strike", target_index=0)
        battle.take_fight("strike", target_index=0)
    assert battle.outcome == "win" and all(foe.fainted for foe in foes)
    battle.draw(pygame.Surface((C.SCREEN_W, C.SCREEN_H)))


def test_double_battle_swap_picker_replaces_the_selected_partner():
    from unittest.mock import patch

    save = _save_with([("cindle", 10), ("sprigit", 10), ("driblet", 10)])
    lead, partner, bench = save.party.members
    battle = BattleState(_StubApp(save), [Aether("finnow", 3)], player_on_field=2)
    _drain(battle)
    battle.menu.index = next(i for i, row in enumerate(battle.menu.items) if row.value == "swap")
    battle.update(_menu_input(action="confirm"), 0)
    assert battle.phase == "swap_slot"
    battle.update(_menu_input(direction="down", action="confirm"), 0)
    assert battle.phase == "swap" and battle.active is partner
    assert battle.menu.selected() == 2
    with patch.object(battle, "_enemy_turn_only") as enemy_turn:
        battle.update(_menu_input(action="confirm"), 0)
        enemy_turn.assert_called_once_with()
    assert battle._field_players() == [lead, bench]


def test_double_battle_enemy_targets_and_replaces_the_fainted_slot():
    from unittest.mock import patch

    save = GameData()
    for sid in ("cindle", "sprigit", "driblet"):
        save.party.add(Aether(sid, 10))
    lead, partner, bench = save.party.members
    partner.hp = 1
    enemy = Aether("pyrachs", 10)
    enemy.moves = ["strike"]
    battle = BattleState(_StubApp(save), [enemy], player_on_field=2)
    assert battle._player_anchor(lead) != battle._player_anchor(partner)
    with patch("game.battle.random.random", return_value=0.25):
        battle._enemy_turn_only()
    assert partner.fainted and lead.hp == lead.max_hp
    battle._post_round()
    assert battle.need_swap and battle._swap_slot == 1
    assert battle.take_swap(2, forced=True)
    assert battle._field_players() == [lead, bench] and not battle.need_swap


def test_enemy_spread_hits_both_player_slots_and_reveals_individual_hp():
    from unittest.mock import patch

    save = GameData()
    for sid in ("driblet", "sprigit"):
        save.party.add(Aether(sid, 20))
    foe = Aether("palewing", 18)
    battle = BattleState(_StubApp(save), [foe], player_on_field=2)
    battle.msg_queue.clear()
    with patch("game.battle.random.random", return_value=0.25):
        battle._use_move(foe, battle.active, "breakers", "enemy")
    battle._start_drain()
    battle._apply_move_impact()
    assert len(battle.dmg_pops) == 2
    for ally in battle._field_players():
        assert ally.hp < ally.max_hp and battle._fx[id(ally)]["show"] == ally.hp


def test_frostmere_starwell_quest_from_entry_to_reward():
    from unittest.mock import patch

    from types import SimpleNamespace

    def tick(world, direction=None, action=None, dt=0.25):
        world.update(SimpleNamespace(down=lambda key: key == direction,
                                     pressed=lambda key: key == action), dt)

    save = _save_with([("galecrest", 43), ("boulderon", 43)])
    save.started = True
    save.char_level = 45
    grove = _world_at(save, "grove", 4, 2, "up")
    grove._use_warp(grove.map.warp_at(4, 1))
    assert grove._fade_warp is None
    _dismiss_world_dialogue(grove)
    save.set_flag("bellreign_calmed")
    grove._use_warp(grove.map.warp_at(4, 1))
    grove._do_warp()
    assert save.map_id == "frostmere"
    lodge = _world_at(save, "frost_lodge", 9, 4, "up")
    assert lodge._interact()
    duel = _dismiss_world_dialogue(lodge)
    assert isinstance(duel, BattleState) and len(duel._living_players()) == 2
    with patch("game.battle.random.random", return_value=0.25):
        assert _autoplay(duel) == "win"
    assert save.has_flag("frost_badge") and Q.is_active(save, "starwell_main")
    _dismiss_world_dialogue(lodge)
    dungeon = _world_at(save, "frost_lodge", 9, 1, "up")
    tick(dungeon, direction="up")
    tick(dungeon)
    tick(dungeon)
    assert save.map_id == "starwell" and dungeon._blocked(11, 10)
    assert (dungeon.px, dungeon.py) == (11, 14)

    def walk(world, direction, count):
        for _ in range(count):
            if world.facing != direction:
                tick(world, direction=direction)
            tick(world, direction=direction)
            assert world.moving
            tick(world)

    walk(dungeon, "left", 5)
    tick(dungeon, direction="up")
    tick(dungeon, action="confirm")
    assert save.inventory.has("starwell_map")
    _dismiss_world_dialogue(dungeon)
    walk(dungeon, "right", 2)
    walk(dungeon, "up", 2)
    tick(dungeon, direction="right")
    for push in range(4):
        tick(dungeon, action="confirm")
        if push < 3:
            walk(dungeon, "right", 1)
    assert not dungeon._blocked(11, 10) and save.has_flag("starwell_plate")
    _dismiss_world_dialogue(dungeon)
    restored = GameData.from_dict(save.serialize())
    dungeon = _world_at(restored, "starwell", restored.px, restored.py, restored.facing)
    assert dungeon._block_tile() == (13, 12)
    walk(dungeon, "up", 4)
    walk(dungeon, "right", 6)
    tick(dungeon, direction="up")
    tick(dungeon, action="confirm")
    assert restored.inventory.has("starwell_key")
    _dismiss_world_dialogue(dungeon)
    walk(dungeon, "left", 6)
    walk(dungeon, "up", 2)
    assert dungeon._blocked(11, 5)
    tick(dungeon, action="confirm")
    assert not dungeon._blocked(11, 5) and not restored.inventory.has("starwell_key")
    _dismiss_world_dialogue(dungeon)
    walk(dungeon, "up", 3)
    tick(dungeon, action="confirm")
    with patch("game.battle.random.random", return_value=0.25):
        assert _autoplay(_accept_guardian(dungeon)) == "win"
    _dismiss_world_dialogue(dungeon)
    walk(dungeon, "down", 12)
    tick(dungeon)
    assert restored.map_id == "frost_lodge"
    walk(dungeon, "down", 1)
    tick(dungeon, action="confirm")
    assert Q.is_done(restored, "starwell_main")
    assert restored.inventory.count("aether_crystal") == 2
    _dismiss_world_dialogue(dungeon)
    tick(dungeon, action="confirm")
    assert restored.inventory.count("aether_crystal") == 2


def test_frostmere_search_rest_and_night_quest():
    from unittest.mock import patch

    save = _save_with([("cindle", 16)])
    luma = _world_at(save, "frostmere", 14, 7, "right")
    assert luma._interact() and Q.is_active(save, "luma_survey")
    pond = _world_at(save, "frostmere", 17, 11, "down")
    assert pond._interact() and save.inventory.has("survey_lens")
    luma._interact()
    assert Q.is_done(save, "luma_survey") and not save.inventory.has("survey_lens")
    luma._interact()
    assert Q.is_active(save, "luma_night")
    drift = _world_at(save, "frostmere", 5, 3, "down")
    assert drift._interact() and not save.inventory.has("insight_tonic")
    save.luck = 4
    assert drift._interact() and save.use_tonic() and save.insight == 4
    lodge = _world_at(save, "frost_lodge", 14, 9, "up")
    assert lodge._interact() and save.night
    trail = _world_at(save, "frostmere", 6, 6, "right")
    with patch("game.maps.random.uniform", return_value=0):
        trail._start_encounter()
    assert trail.app.stack[-1].enemy.species_id == "noctisk"


def test_signal_corner_charges_once_and_rewards_a_correct_sequence():
    from unittest.mock import patch
    from game.activities import SignalGame

    save = GameData()
    signal = SignalGame(_StubApp(save))
    sequence = ["up", "left", "right", "down", "up"]
    with patch("game.activities.random.choices", return_value=sequence):
        signal.update(_menu_input(action="confirm"), 0)
    assert save.money == 440
    signal.update(_menu_input(), 4)
    for arrow in sequence:
        signal.update(_menu_input(action=arrow), 0.1)
    assert signal.phase == "done" and save.inventory.count("prime_crystal") == 1
    signal.update(_menu_input(action="up"), 0)
    assert save.money == 440 and save.inventory.count("prime_crystal") == 1
    save.money = 59
    signal.update(_menu_input(action="confirm"), 0)
    assert save.money == 59 and signal.phase == "done"


def test_release_returns_charm_and_parley_resolves_without_combat():
    from game.menus import ChoiceState

    save = _save_with([("cindle", 5), ("sprigit", 5)], keen_charm=1)
    first, second = save.party.members
    assert save.equip(first, "keen_charm") and save.release(first)
    assert save.inventory.has("keen_charm") and save.creatures_freed == 1
    assert not save.release(second)
    save.charisma = 5
    bandit = _world_at(save, "whisper", 6, 19, "down")
    assert bandit._interact()
    choice = _dismiss_world_dialogue(bandit)
    assert isinstance(choice, ChoiceState)
    choice.update(_menu_input(action="confirm"), 0)
    assert save.has_flag("bandit_spared") and save.kindness == 2
    assert not isinstance(_dismiss_world_dialogue(bandit), BattleState)


def test_catalog_species_can_all_be_bonded_and_aldo_rewards_them_once():
    available = {sid for m in M.MAP_DEFS.values()
                 for sid, *_ in m.get("encounters", []) + m.get("night_encounters", [])}
    available |= {sid for m in M.MAP_DEFS.values() for fixture in m.get("fixtures", [])
                  for sid, *_ in fixture.get("encounters", [])}
    available |= {data["evolve"][1] for sid, data in SPECIES.items()
                  if sid in available and data["evolve"]}
    assert set(D.bondable_species()) <= available
    save = GameData()
    for sid in D.bondable_species():
        save.dex_bond(sid)
    aldo = _world_at(save, "vale", 16, 13, "up")
    assert aldo._interact() and Q.is_done(save, "catalog_reward")
    assert save.inventory.count("aether_crystal") == 3
    assert aldo._interact() and save.inventory.count("aether_crystal") == 3


# ---------------------------------------------------------------------------
# Field atlas, exploration, and wildlife
# ---------------------------------------------------------------------------
def test_atlas_old_save_infers_only_known_regions_and_persists_footsteps():
    from tempfile import TemporaryDirectory
    from game.navigation import record_position
    from game.save_slots import slot_path
    save = GameData.from_dict({'map_id': 'chandlery_in', 'px': 6, 'py': 7,
                               'flags': ['ranger1_beaten'], 'quests': {'edda_finnow': Q.ACTIVE}})
    record_position(save)
    assert set(save.explored) == {'vale', 'whisper', 'saltwind', 'chandlery_in', 'grove', 'house_in'}
    assert not save.explored['grove'] and save.explored['chandlery_in'] == {(6,7)}
    save.tracked_quest = 'edda_finnow'
    with TemporaryDirectory() as tmp:
        first = os.path.join(tmp, 'spiritbound_save.json')
        save.save_to_file(first)
        other = GameData()
        record_position(other)
        other.save_to_file(slot_path(first, 2))
        loaded = GameData.load_from_file(first)
        assert loaded.tracked_quest == 'edda_finnow' and loaded.explored == save.explored
        assert GameData.load_from_file(slot_path(first, 2)).explored == {'vale': {(8,8)}}


def test_atlas_offers_follow_story_locks_and_prerequisites():
    from game import navigation as nav
    from game.atlas import LANDMARKS
    save = GameData()
    assert set(LANDMARKS) == set(M.MAP_DEFS) == set(nav.routes('vale'))
    assert nav.missions(save)[0] == 'main'
    assert nav.objective(save, 'main').tile == (19,5)
    assert 'luma_night' not in nav.missions(save)
    assert 'coast_main' not in nav.missions(save)
    assert 'starwell_main' not in nav.missions(save)
    assert 'spring' not in nav.routes('vale', save)
    save.inventory.add('spring_key')
    save.set_flag('nullith_beaten')
    assert 'spring' in nav.routes('vale', save) and 'coast_main' in nav.missions(save)
    assert 'tidevault' not in nav.routes('vale', save)
    save.set_flag('coast_lantern_sea')
    save.set_flag('bellreign_calmed')
    assert 'tidevault' in nav.routes('vale', save)
    assert 'starwell_main' in nav.missions(save) and 'starwell' not in nav.routes('vale', save)
    save.quests['luma_survey'] = Q.DONE
    assert 'luma_night' in nav.missions(save) and 'luma_survey' not in nav.missions(save)
    save.set_flag('frost_badge')
    locked_v2 = {'echo_cut', 'hushwater', 'verdant_village', 'verdant_sanctuary', 'wickroot', 'coilworks'}
    assert set(nav.routes('vale', save)) == set(M.MAP_DEFS) - locked_v2
    save.set_flag('echo_entry')
    assert set(nav.routes('vale', save)) == set(M.MAP_DEFS) - (locked_v2 - {'echo_cut'})
    save.set_flag('mill_entry')
    assert 'hushwater' in nav.routes('vale', save)
    assert 'verdant_village' not in nav.routes('vale', save)
    save.set_flag('mill_restored')
    assert 'verdant_village' in nav.routes('vale', save)
    assert 'verdant_sanctuary' not in nav.routes('vale', save)
    save.set_flag('verdant_entry')
    assert 'verdant_sanctuary' in nav.routes('vale', save)
    assert set(M.MAP_DEFS) - nav.routes('vale', save).keys() == {'wickroot', 'coilworks'}
    save.set_flag(fieldwork.CELLAR)
    assert set(M.MAP_DEFS) - nav.routes('vale', save).keys() == {'coilworks'}
    save.set_flag(fieldwork.LIFT)
    assert set(nav.routes('vale', save)) == set(M.MAP_DEFS)


def test_atlas_every_objective_has_a_reachable_target():
    from game import navigation as nav
    for qid, quest in Q.QUESTS.items():
        for i, obj in enumerate(quest['objectives']):
            save = GameData()
            save.quests[qid], save.quest_step[qid] = Q.ACTIVE, i
            save.flags.update(('coast_lantern_sea','bellreign_calmed','frost_badge'))
            if i >= 2:
                save.set_flag('starwell_plate')
            if i >= 3:
                save.set_flag('starwell_door')
            save.inventory.add('spring_key')
            if qid == 'lantern_run':
                save.flags.update((adventure.MILL_BRIDGE, adventure.MILL_RESTORED, adventure.ROOT_GUARDIAN,
                                   fieldwork.VINECALL))
                save.flags.update(previous['flag'] for previous in quest['objectives'][:i])
            if qid == 'root_song' and i >= 2:
                save.set_flag(adventure.ROOT_BRIDGE)
            if qid == 'root_song' and i >= 3:
                save.set_flag(adventure.TIDEWALK)
            pin = nav.objective(save, qid)
            assert pin and pin.area in M.MAP_DEFS, (qid, i)
            if obj['kind'] == 'reach':
                assert pin.area == obj['map']
                continue
            entrance = next(w for d in M.MAP_DEFS.values() for w in d['warps'].values()
                            if w['to'] == pin.area)
            world = _world_at(save, pin.area, entrance['tx'], entrance['ty'], 'up')
            dest, path, action = nav.guidance(world, pin)
            assert path and action and dest, (qid,i)
            assert not any(world._blocked(*p) or p in world.map.warps for p in path)
            if pin.tile:
                assert dest == pin.tile
                assert abs(path[-1][0]-dest[0]) + abs(path[-1][1]-dest[1]) == 1
            else:
                assert world.map.is_tall(*dest)


def test_atlas_trail_advances_on_actual_warp_and_tracks_moving_npc():
    save = GameData()
    save.started = True
    save.set_flag('got_starter_kit')
    Q.start(save, 'main')
    world = _world_at(save,'vale',8,8,'right')
    save.tracked_quest = 'main'
    dest,path,_ = world._tracked_route()
    assert dest in ((27,9),(27,10)) and path[-1] == dest
    for p in path[1:]:
        assert not world._blocked(*p)
        world.move_to = p
        world._on_arrive(None)
    world._do_warp()
    assert Q.step_index(save,'main') == 2 and world._tracked_route()[0] == (9,12)
    assert save.explored['vale'] == set(path) and save.explored['whisper'] == {(1,dest[1])}
    assert world.report_time > 0
    Q.start(save, 'bem_patrol')
    save.tracked_quest = 'bem_patrol'
    hunter = next(iter(world._hunters.values()))
    assert world._tracked_route()[0] == (24,14)
    hunter.update(x=23, y=14)
    assert world._tracked_route()[0] == (23,14)
    save.set_flag('hiker1_beaten')
    Q.notify(save,'defeat')
    assert world._tracked_route()[0] in ((0,9),(0,10))
    Q.notify(save,'talk', who='Elder Mara')
    assert save.tracked_quest is None and not world._tracked_route()[1]


def test_atlas_stone_approach_and_key_objectives():
    save = GameData()
    save.inventory.add('starwell_map')
    Q.start(save,'starwell_main')
    save.tracked_quest = 'starwell_main'
    world = _world_at(save, 'starwell', 11,14,'right')
    for x in range(9,13):
        dest,path,_ = world._tracked_route()
        assert dest == (x,12) and path[-1] == (x-1,12)
        world.px,world.py = path[-1]
        assert world._interact()
    assert save.has_flag('starwell_plate') and world._tracked_route()[0] == (17,7)
    save.inventory.add('starwell_key')
    assert world._tracked_route()[0] == (11,5)
    save.set_flag('starwell_door')
    Q.notify(save,'flag')
    assert world._tracked_route()[0] == (11,2)


def test_atlas_wildlife_and_night_quest_use_actual_spawn_tables():
    from types import SimpleNamespace
    from game.atlas import wildlife
    from game.navigation import objective
    save = GameData()
    save.set_flag('bellreign_calmed')
    save.world_clock = 139.99
    world = _world_at(save,'frostmere',12,10,'up')
    Q.start(save,'luma_night')
    assert objective(save,'luma_night').tile == (14,8)
    assert wildlife(world.map,False)[0][0] == 'rimehare'
    world.report_time = 0
    idle = SimpleNamespace(pressed=lambda key: False, down=lambda key: False)
    world.update(idle, .02)
    assert world.report_time > 0 and wildlife(world.map,True)[0][0] == 'noctisk'
    assert objective(save,'luma_night').area == 'frostmere'
    for _ in range(100):
        world.update(idle,.05)
    assert world.report_time == 0 and not save.dex_seen
    assert not wildlife(M.get_map('vale'), False)
    Q.start(save,'tavi_shoalfin')
    spot = objective(save, 'tavi_shoalfin')
    assert spot.tile == (31,8) and spot.area == 'saltwind'


def test_atlas_input_rendering_and_browsing_never_explore_remote_areas():
    from game.atlas import AtlasState
    from game.menus import PauseMenuState
    save = GameData()
    world = _world_at(save,'vale',8,8,'up')
    world.update(_menu_input(action='map'), .01)
    atlas = world.app.stack[-1]
    assert isinstance(atlas, AtlasState)
    screen = pygame.Surface((C.SCREEN_W,C.SCREEN_H))
    atlas.draw(screen)
    initial = pygame.image.tobytes(screen,'RGB')
    atlas.update(_menu_input(action='menu'), .01)
    atlas.draw(screen)
    assert atlas.local and pygame.image.tobytes(screen,'RGB') != initial
    for _ in M.MAP_DEFS:
        atlas.update(_menu_input('right'), .01)
        atlas.draw(screen)
    assert save.explored == {'vale': {(8,8)}} and not save.dex_seen
    atlas.update(_menu_input(action='confirm'), .01)
    assert save.tracked_quest == 'main'
    atlas.update(_menu_input(action='confirm'), .01)
    assert save.tracked_quest is None
    atlas.update(_menu_input(action='cancel'), .01)
    assert world.app.stack == [world]
    Q.start(save, 'bem_patrol')
    pause = PauseMenuState(world.app)
    world.app.push(pause)
    pause._build_quests()
    pause.update(_menu_input(action='confirm'),.01)
    atlas = world.app.stack[-1]
    assert isinstance(atlas,AtlasState) and atlas.qid == 'bem_patrol' and atlas.local
    atlas.update(_menu_input(action='map'), .01)
    assert world.app.stack[-1] == pause


def test_atlas_recovery_when_the_bandit_took_the_spring_key():
    from game.navigation import objective
    save = _save_with([('cindle',10)], spring_key=1)
    save.quests['main'], save.quest_step['main'] = Q.ACTIVE, 6
    save.rob('masked_bandit')
    assert objective(save, 'main').tile == (6,20)
    save.recover_stash('masked_bandit')
    assert objective(save, 'main').area == 'spring'


def test_atlas_opens_after_a_step_and_shows_separate_pier_table():
    from game.atlas import AtlasState
    from unittest.mock import patch
    save = GameData()
    world = _world_at(save,'saltwind',29,8,'right')
    world._begin_move(30,8,True)
    world.update(_menu_input(action='map'), .01)
    assert world.app.stack[-1] is world
    world.update(_menu_input(), .1)
    atlas = world.app.stack[-1]
    assert isinstance(atlas,AtlasState) and (30,8) in save.explored['saltwind']
    for _ in range(2):
        atlas.update(_menu_input(action='run'),.01)
    with patch('game.atlas.draw_creature') as draw:
        atlas.draw(pygame.Surface((C.SCREEN_W,C.SCREEN_H)))
        assert [call.args[1] for call in draw.call_args_list] == ['shoalfin','finnow','brineback']
    assert not save.dex_seen


def test_atlas_catalog_guides_bonding_evolution_and_turn_in():
    from game.navigation import objective
    save = _save_with([('cindle', 8)])
    Q.start(save, 'catalog_reward')
    save.dex_bonded = set(D.bondable_species()) - {'pyrachs','finnow'}
    assert objective(save,'catalog_reward').area == 'grove'
    save.dex_bond('finnow')
    assert 'Lv 16' in objective(save,'catalog_reward').action
    save.dex_bond('pyrachs')
    assert objective(save,'catalog_reward').tile == (16,12)


# ---------------------------------------------------------------------------
# Companion update
# ---------------------------------------------------------------------------
def test_recovery_keeps_previous_valid_slot_and_never_writes_on_preview():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from unittest.mock import Mock
    from game.save_slots import slot_path, backup_path, preview_slot, load_slot
    from game.menus import TitleState, SaveSlotState
    with TemporaryDirectory() as root:
        base = Path(root) / 'spiritbound_save.json'
        path = slot_path(base, 2)
        save = _save_with([('cindle', 7)])
        save.save_to_file(path)
        previous = path.read_bytes()
        save.money += 10
        save.save_to_file(path)
        bak = backup_path(path)
        assert bak.read_bytes() == previous and not backup_path(base).exists()
        assert preview_slot(path)[0].money == 510
        path.write_bytes(b'{bad')
        app = _StubApp(save)
        app.first_save_path = base
        title = Mock()
        slots = SaveSlotState(app, title, new=False)
        assert 'Backup' in slots.menu.items[1].right
        slots.menu.index = 1
        slots.update(_menu_input(action='confirm'), 0)
        target, recovered = title._continue.call_args.args
        assert target == path and recovered.money == 500 and path.read_bytes() == b'{bad'
        recovered.money = 864
        recovered.save_to_file(target)
        assert load_slot(path).money == 864 and bak.read_bytes() == previous
        path.unlink()
        assert TitleState(app)._save_exists() and preview_slot(path)[1]
        bak.write_bytes(b'{}')
        assert preview_slot(path) == (None, False)


def test_sanctuary_transfers_exact_duplicates_without_losing_charms():
    party = _save_with([('cindle', 6)]*8).party
    first, other = party.members[0], party.reserve[1]
    other.nickname, other.held_item = 'Gold', 'moss_charm'
    assert not party.transfer(incoming=other)
    assert party.transfer(first, other) and party.members[0] is other and party.reserve[1] is first
    assert party.transfer(other) and other in party.reserve
    assert party.transfer(incoming=other) and other.held_item == 'moss_charm'
    for a in party.members[:-1] + party.reserve:
        a.hp = 0
    assert not party.transfer(other) and not party.transfer(other, first)
    assert party.lead is other and len(set(party.members + party.reserve)) == 8


def test_sanctuary_clinic_input_search_paging_and_cancel():
    from game.companions import SanctuaryState
    save = _save_with([('sprigit', 5)]*12 + [('cindle', 6)])
    world = _world_at(save, 'clinic_in', 2, 4, 'up')
    assert world._interact()
    box = world.app.stack[-1]
    assert isinstance(box, SanctuaryState)
    member = save.party.reserve[-1]
    member.nickname, member.favorite = 'Mango', True
    box.update(_menu_input(action='menu'), 0)
    assert box.index[1] == 6
    box.update(_menu_input(action='confirm'), 0)
    box.update(_menu_input(action='cancel'), 0)
    assert box.pending is None and member in save.party.reserve
    box.update(_menu_input(action='start'), 0)
    box.draw(pygame.Surface((800,576)))
    box.update(_menu_input('down'), 0)
    box.update(_menu_input('right'), 0)
    box.update(_menu_input('down'), 0)
    for _ in range(6):
        box.update(_menu_input('right'), 0)
    box.update(_menu_input('down'), 0)
    box.update(_menu_input(action='confirm'), 0)
    box.update(_menu_input(action='cancel'), 0)
    box._search('ang')
    assert box.results() == [member]
    box._search('cind')
    assert box.results() == [member]
    box.update(_menu_input(action='confirm'), 0)
    box.update(_menu_input(action='confirm'), 0)
    box.draw(pygame.Surface((800,576)))
    assert save.party.members[0] is member and not box.results()


def test_companion_traits_persist_in_stash_and_migrate_from_old_saves():
    save = _save_with([('sprigit', 5), ('cindle', 7)])
    old = save.serialize()
    for a in old['party']['members']:
        for key in ('favorite', 'personality', 'steps', 'friendship'):
            del a[key]
    del old['show_follower']
    first, second = GameData.from_dict(old), GameData.from_dict(old)
    a = first.party.members[1]
    assert first.show_follower and a.personality == second.party.members[1].personality
    assert not a.favorite and a.friendship == a.steps == 0
    a.favorite, a.nickname, a.steps, a.friendship = True, 'Berry', 101, 43
    assert not first.release(a)
    first.rob('thief')
    restored = GameData.from_dict(first.serialize())
    assert restored.recover_stash('thief') and restored.party.members[1].serialize() == a.serialize()


def test_profile_nickname_favorite_and_treat_from_party():
    from game.menus import PauseMenuState
    from game.companions import ProfileState
    save = _save_with([('cindle', 15), ('finnow', 10)], trail_treat=2)
    app = _StubApp(save)
    menu = PauseMenuState(app)
    app.push(menu)
    menu._build_party()
    screen = pygame.Surface((800,576))
    menu.draw(screen)
    menu.update(_menu_input(action='map'), 0)
    profile = app.stack[-1]
    assert isinstance(profile, ProfileState)
    profile.update(_menu_input(action='confirm'), 0)
    keyboard = app.stack[-1]
    keyboard.draw(screen)
    for action in ('confirm', 'confirm', 'run', 'start'):
        keyboard.update(_menu_input(action=action), 0)
    lead = save.party.lead
    assert lead.nickname == 'A' and app.stack[-1] is profile
    profile.update(_menu_input(action='menu'), 0)
    profile.update(_menu_input(action='run'), 0)
    profile.draw(screen)
    assert lead.favorite and lead.friendship == 3 and save.inventory.count('trail_treat') == 1
    lead.befriend('quest')
    for _ in range(100):
        lead.befriend('walk')
    profile.update(_menu_input(action='run'), 0)
    assert lead.friendship == 100 and save.inventory.count('trail_treat') == 1
    profile.update(_menu_input(action='cancel'), 0)
    menu.update(_menu_input(action='run'), 0)
    assert app.stack[-1] is menu and 'protected' in menu.msg
    lead.gain_xp(xp_for_level(16)-lead.xp)
    assert lead.species_id == 'pyrachs' and lead.name == 'A' and lead.favorite
    assert GameData.from_dict(save.serialize()).party.lead.friendship == 100


def test_companion_friendship_walk_care_win_and_follower_option():
    from game.menus import PauseMenuState
    save = _save_with([('sprigit', 7), ('finnow', 5)])
    a, b = save.party.members
    a.personality = 'Brave'
    for _ in range(32):
        a.walk_step()
    assert a.friendship == 1 and b.friendship == 0
    a.take_damage(4)
    save.party.heal_all()
    save.party.heal_all()
    assert a.friendship == 2
    app = _StubApp(save)
    battle = BattleState(app, [Aether('finnow', 4)])
    app.push(battle)
    battle.outcome = 'win'
    battle._finish()
    assert a.friendship == 5 and b.friendship == 0
    menu = PauseMenuState(app)
    menu._build_settings()
    menu.menu.index = 3
    menu.update(_menu_input(action='confirm'), 0)
    assert not GameData.from_dict(save.serialize()).show_follower


def test_companion_quests_actual_interactions_gates_rewards_and_routes():
    from game import navigation as nav
    save = GameData()
    assert 'pond_echo' not in nav.missions(save)
    save.party.add(Aether('cindle', 8))
    save.party.add(Aether('finnow', 5))
    save.started = True
    assert 'pond_echo' in nav.missions(save) and 'shell_song' not in nav.missions(save)

    def interact(mid, x, y, face):
        world = _world_at(save, mid, x, y, face)
        assert world._interact()
        assert _dismiss_world_dialogue(world) is world

    interact('vale', 12, 8, 'right')
    assert not save.has_flag('heard_pond')
    interact('clinic_in', 9, 5, 'right')
    assert nav.objective(save, 'pond_echo').tile == (13,8)
    save.tracked_quest = 'pond_echo'
    interact('vale', 12, 8, 'right')
    interact('vale', 12, 8, 'right')
    assert save.party.lead.friendship == 5 and nav.objective(save, 'pond_echo').area == 'clinic_in'
    interact('clinic_in', 9, 5, 'right')
    assert Q.is_done(save, 'pond_echo') and save.tracked_quest is None and save.inventory.count('trail_treat') == 2
    assert 'shell_song' in nav.missions(save)
    interact('house_in', 4, 5, 'left')
    assert nav.objective(save, 'shell_song').tile == (24,13)
    save.party.members.reverse()
    interact('saltwind', 24, 12, 'down')
    assert not save.has_flag('heard_shell')
    save.party.members.reverse()
    save.show_follower = False
    interact('saltwind', 24, 12, 'down')
    save = GameData.from_dict(save.serialize())
    assert nav.objective(save, 'shell_song').area == 'house_in'
    interact('house_in', 4, 5, 'left')
    interact('house_in', 4, 5, 'left')
    assert Q.is_done(save, 'shell_song') and save.inventory.count('sigil_shard') == 1
    assert save.party.lead.friendship == 10 and save.money == 920


def test_companion_tracks_steps_turns_warps_and_party_swaps():
    from types import SimpleNamespace
    save = _save_with([('driblet', 8), ('cindle', 5)])
    world = _world_at(save, 'vale', 8, 8, 'right')
    assert world.companion_tile == (7,8) and not world._blocked(7,8)
    inp = SimpleNamespace(pressed=lambda key: False, down=lambda key: False)
    for x,y,run in ((9,8,False), (9,9,True), (9,8,True), (8,8,False)):
        origin = world.px, world.py
        world._begin_move(x, y, run)
        world.update(inp, world.move_dur / 2)
        assert world._follower()[-1][1] in (1,2)
        world.draw(pygame.Surface((800,576)))
        world.update(inp, world.move_dur)
        assert world.companion_tile == origin and (world.px,world.py) == (x,y)
    assert save.party.lead.steps == 4
    world.facing = 'right'
    assert world._front_interaction()[0] == 'companion' and world._interact()
    _dismiss_world_dialogue(world)
    save.party.members[0].hp = 0
    assert world._follower()[3] is save.party.members[1]
    save.show_follower = False
    assert not world._follower() and not world._front_interaction()
    save.show_follower = True
    for area in M.MAP_DEFS.values():
        for w in area['warps'].values():
            world._start_warp(w['to'], w['tx'], w['ty'], w.get('face', 'up'))
            world._do_warp()
            if world.companion_tile:
                assert not world._blocked(*world.companion_tile) and world.companion_tile not in world.map.warps
                assert world._follower()
    assert save.party.lead.steps == 0


def test_companion_frames_distinct_and_inside_canvas():
    from game.companion_art import field_pose, battle_pose
    for sid in SPECIES:
        for direction in ('down','up','left','right'):
            frames = [field_pose(sid, direction, i) for i in range(3)]
            assert all(pygame.Rect(1,1,30,30).contains(f.get_bounding_rect()) for f in frames), (sid,direction)
            assert len({pygame.image.tobytes(f, 'RGBA') for f in frames}) == 3, (sid,direction)
        assert len({pygame.image.tobytes(battle_pose(sid, i), 'RGBA') for i in range(3)}) == 3, sid


def test_companion_catalog_points_to_stored_evolution_and_back():
    from game.navigation import objective
    save = _save_with([('sprigit', 6)]*6 + [('cindle', 8)])
    save.dex_bonded = set(D.bondable_species()) - {'pyrachs'}
    Q.start(save, 'catalog_reward')
    pin = objective(save, 'catalog_reward')
    assert pin.area == 'clinic_in' and M.get_map(pin.area).fixtures[pin.tile]['sanctuary']
    assert save.party.transfer(save.party.members[0], save.party.reserve[0])
    assert objective(save, 'catalog_reward').area == 'whisper'


def test_backup_failure_preserves_primary_and_removes_temporary_files():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from unittest.mock import patch
    with TemporaryDirectory() as root:
        path = Path(root) / 'spiritbound_save.json'
        save = GameData()
        save.save_to_file(path)
        old = path.read_bytes()
        save.money += 15
        with patch('game.save_slots.os.replace', side_effect=OSError('disk full')):
            try:
                save.save_to_file(path)
            except OSError:
                pass
            else:
                raise AssertionError('save should have failed')
        assert path.read_bytes() == old and not list(path.parent.glob('*.tmp'))


# Living World
# ---------------------------------------------------------------------------
def test_forecast_boundaries_weather_habitats_and_fixed_arenas():
    from game.forecast import outlook, next_rain
    from game.atlas import wildlife
    from game.navigation import objective
    from types import SimpleNamespace
    from unittest.mock import patch
    for tick, sky in ((0,None),(40,'sun'),(80,'rain'),(140,'storm'),(180,'rain'),(240,None)):
        assert outlook('saltwind', tick)[0] == sky == outlook('breakwater', tick)[0]
        assert outlook('shop_in', tick) == (None,None,0)
    assert next_rain(32) == 80 and next_rain(91) == 91 and next_rain(152) == 180
    save = _save_with([('cindle',9)])
    save.world_clock = 79.99
    world = _world_at(save, 'saltwind', 14, 14, 'up')
    assert world.sky == 'sun'
    save.dex_bonded = set(D.bondable_species()) - {'kelpup'}
    Q.start(save, 'catalog_reward')
    assert objective(save, 'catalog_reward').area == 'breakwater'
    world.report_time = 0
    world.update(SimpleNamespace(pressed=lambda k: False, down=lambda k: False), .02)
    assert world.sky == 'rain' and world.report_time > 0
    assert objective(save, 'catalog_reward').area == 'saltwind'
    assert wildlife(world.map, False, world.sky)[0][0] == 'kelpup'
    with patch('game.maps.random.uniform', return_value=1):
        world._start_encounter()
    b = world.app.stack[-1]
    assert b.weather == 'rain' and b.enemy.species_id == 'kelpup' and b.on_win is None
    b.weather = 'sun'
    assert world.sky == 'rain'
    for area, expected in [('grove','sandstorm'),('tidevault','rain'),('starwell','storm')]:
        m = M.get_map(area)
        assert m.weather == expected and not outlook(area,80)[0]


def test_rainbell_board_time_skip_and_atlas_match_actual_pier():
    from game.forecast import PierBoard
    from game.atlas import AtlasState
    from unittest.mock import patch
    save = _save_with([('sprigit',8)])
    save.world_clock = 151
    board = _world_at(save,'saltwind',24,8,'up')
    assert board._interact() and isinstance(board.app.stack[-1],PierBoard)
    screen = pygame.Surface((800,576))
    board.app.stack[-1].draw(screen)
    board.app.stack[-1].update(_menu_input(action='cancel'),0)
    assert save.world_clock == 151
    board._interact()
    board.app.stack[-1].update(_menu_input(action='confirm'),0)
    assert save.world_clock == 180 and board.sky == 'rain' and save.night
    assert not save.quests and not save.dex_seen
    pier = _world_at(save,'saltwind',30,8,'right')
    pier._interact()
    assert _dismiss_world_dialogue(pier) is pier
    atlas = AtlasState(pier.app)
    atlas.page = 2
    with patch('game.atlas.draw_creature') as draw:
        atlas.draw(screen)
        assert [c.args[1] for c in draw.call_args_list] == ['finnow','shoalfin','brineback']
    assert not save.dex_seen


def test_rainbell_stamps_repeat_and_only_reward_rainy_pier_bonds():
    from unittest.mock import patch
    from game.activities import FishingState
    save = _save_with([('sprigit',9)], bond_crystal=8)
    save.quests['tavi_shoalfin'] = Q.DONE
    for tick, outcome, count in [(0,'caught',0),(81,'ran',0),(92,'win',0),(99,'caught',1),
                                  (149,'caught',1),(183,'caught',2),(201,'caught',3),(220,'caught',4)]:
        save.world_clock = tick
        world = _world_at(save,'saltwind',30,8,'right')
        assert world._interact()
        fishing = world.app.stack[-1]
        assert isinstance(fishing,FishingState) and fishing.derby == (world.sky == 'rain')
        fishing.draw(pygame.Surface((800,576)))
        with patch('game.maps.random.uniform',return_value=1):
            fishing.update(_menu_input(action='confirm'),fishing.bite+.05)
        battle = world.app.stack[-1]
        assert battle.enemy.species_id == ('finnow' if fishing.derby else 'shoalfin')
        if outcome == 'caught':
            _drain(battle)
            with patch.object(battle,'_attempt_catch',return_value=(True,4)):
                assert battle.take_item('bond_crystal')
            _drain(battle)
        else:
            battle.outcome = outcome
            battle._finish()
        assert _dismiss_world_dialogue(world) is world
        save = GameData.from_dict(save.serialize())
        assert save.derby_count == count and save.inventory.count('prime_crystal') == count//2
        assert save.inventory.count('trail_treat') == 2*(count//2)
    assert GameData.from_dict({}).derby_count == 0


def test_town_routines_follow_clock_reserve_tiles_and_keep_markers_live():
    from game import routines, navigation
    from game.atlas import AtlasState
    from types import SimpleNamespace
    save = _save_with([('breezel',7)])
    save.tracked_quest = 'tavi_shoalfin'
    save.world_clock = 39.99
    world = _world_at(save,'saltwind',24,8,'right')
    assert world._tracked_route()[0] == (29,9)
    idle = SimpleNamespace(pressed=lambda key:False, down=lambda key:False)
    world.update(idle,.02)
    tavi = next(iter(world.residents.values()))
    assert tavi['target'] == (28,9) and world._blocked(28,9) and world._blocked(29,9)
    world.update(idle,routines.STEP/2)
    assert routines.position(tavi) == (28.5,9)
    world.draw(pygame.Surface((800,576)))
    assert world._tracked_route()[1]
    for _ in range(22):
        world.update(idle,.05)
    assert not world._blocked(29,9) and world._blocked(27,9)
    assert world._tracked_route()[0] == (27,9)
    assert AtlasState(world.app).pins['tavi_shoalfin'].tile == (27,9)
    assert M.get_map('saltwind').npc_at(29,9)['name'] == 'Tavi'
    # Standing on a scheduled stop when loading and standing beside a resident both take priority.
    save.world_clock = 150
    world = _world_at(save,'saltwind',25,9,'right')
    assert not world._blocked(25,9)
    assert navigation.objective(save,'tavi_shoalfin',world.live_positions()).tile == (26,9)
    assert world._front_interaction()[2] == 'Tavi' and world._interact()
    assert Q.is_active(save,'tavi_shoalfin')
    assert navigation.objective(GameData(),'tavi_shoalfin').tile == (29,9)


def test_derby_quest_changes_from_board_to_pier_then_live_turn_in_once():
    from game import navigation
    save = _save_with([('finnow',8)])
    assert 'rainbell' not in navigation.missions(save)
    save.quests['tavi_shoalfin'] = Q.DONE
    assert 'rainbell' in navigation.missions(save)
    world = _world_at(save,'saltwind',29,8,'down')
    assert world._interact() and Q.is_active(save,'rainbell')
    save.tracked_quest = 'rainbell'
    board = _world_at(save,'saltwind',24,8,'up')
    assert board._tracked_route()[0] == (24,7) and board._interact()
    board.app.stack[-1].update(_menu_input(action='confirm'),0)
    assert board._tracked_route()[0] == (31,8)
    board._derby_finish('caught')
    assert '1/2' in board._tracked_route()[2]
    save = GameData.from_dict(save.serialize())
    pier = _world_at(save,'saltwind',30,8,'right')
    pier._derby_finish('caught')
    assert save.has_flag('rainbell_won') and Q.step_index(save,'rainbell') == 1
    save.world_clock = 149
    world = _world_at(save,'saltwind',25,8,'down')
    assert world._tracked_route()[0] == (25,9)
    assert world._interact() and Q.is_done(save,'rainbell') and save.tracked_quest is None
    assert save.money == 720 and save.inventory.count('prime_crystal') == 1
    _dismiss_world_dialogue(world)
    world._interact()
    assert save.money == 720


def test_living_world_wardrobe_preview_commit_cancel_unlock_and_legacy():
    from game import style
    from game.menus import PauseMenuState
    from game.wardrobe import WardrobeState
    save = GameData.from_dict({'started':False})
    assert save.outfit == style.DEFAULT
    app = _StubApp(save)
    pause = PauseMenuState(app)
    pause.menu.index = next(i for i,m in enumerate(pause.menu.items) if m.value=='wardrobe')
    pause.update(_menu_input(action='confirm'),0)
    state = app.stack[-1]
    assert isinstance(state,WardrobeState)
    state.update(_menu_input('left'),0)
    assert state.locked()
    state.update(_menu_input(action='confirm'),0)
    assert app.stack[-1] is state and save.outfit == style.DEFAULT
    state.update(_menu_input(action='cancel'),0)
    assert save.outfit == style.DEFAULT
    state = WardrobeState(app)
    app.push(state)
    state.update(_menu_input(action='run'),0)
    for _ in range(5):
        state.update(_menu_input('right'),.15)
        state.update(_menu_input('down'),.15)
        state.update(_menu_input(action='menu'),.15)
        state.draw(pygame.Surface((800,576)))
    assert save.outfit == style.DEFAULT
    state.update(_menu_input(action='confirm'),0)
    assert save.outfit == ('Berry','Mint','Chestnut','Peach','Trail cap')
    assert GameData.from_dict(save.serialize()).outfit == save.outfit
    assert GameData().outfit == style.DEFAULT
    bad = GameData.from_dict({'outfit':{'Coat':'Rainbell','Skin':[], 'Hair':'Bogus'}})
    assert bad.outfit == style.DEFAULT
    save.set_flag('rainbell_won')
    state = WardrobeState(app)
    app.push(state)
    state.update(_menu_input(action='run'),0)
    state.update(_menu_input('left'),0)
    assert not state.locked()
    state.update(_menu_input(action='confirm'),0)
    assert GameData.from_dict(save.serialize()).outfit[0] == 'Rainbell'


def test_living_world_every_walk_frame_and_headwear_preserve_source():
    from game import ui, style, routines
    from game.wardrobe import player_frame
    def pixels(s):
        return pygame.image.tobytes(s,'RGBA')
    for d in ('left','right','up','down'):
        for name in routines.ROUTES:
            steps = [ui._char_png_for(ui._slug(name),d,i) for i in range(3)]
            assert len({pixels(s) for s in steps}) == 3 and all(s.get_bounding_rect().bottom==39 for s in steps)
        for i in range(3):
            original = pixels(ui._char_png_for('player',d,i))
            assert original == pixels(player_frame(style.DEFAULT,d,i))
            for hat in style.PALETTES['Headwear']:
                look = ('Rainbell','Rose','Honey','Umber',hat)
                art = player_frame(look,d,i)
                assert pixels(art) != original and art.get_bounding_rect().bottom==39
            assert pixels(ui._char_png_for('player',d,i)) == original


def test_living_world_all_routine_stops_are_safe_and_offers_are_reachable():
    from game import routines, navigation
    for mid, x,y in (('vale',25,9),('saltwind',1,8)):
        save = _save_with([('sprigit',6)])
        for npc in M.MAP_DEFS[mid]['npcs']:
            route = routines.ROUTES.get(npc['name'])
            if not route:
                continue
            path, times = route
            assert path[0] == (npc['x'],npc['y'])
            for a,b in zip(path,path[1:]):
                assert abs(a[0]-b[0])+abs(a[1]-b[1]) == 1
            for clock,_ in times:
                save.world_clock = clock
                world = _world_at(save,mid,x,y,'left')
                for p in path:
                    assert world.map.tile_walkable(*p) and p not in world.map.warps and p not in world.map.fixtures
                for qid in npc.get('offers',()):
                    pin = navigation.objective(save,qid,world.live_positions())
                    assert pin.tile == routines.destination(npc['name'],clock)
                    assert navigation.guidance(world,pin)[1], (clock,qid,pin)


# Adventure Mechanics
# ---------------------------------------------------------------------------
def _cut_start():
    from game import echo
    save = _save_with([('driblet', 8)])
    save.started = True
    save.set_flag(echo.STONEBREAK)
    save.tracked_quest = 'echo_trail'
    world = _world_at(save, 'whisper', 18, 17, 'down')
    assert world._interact() and save.has_flag(echo.ENTRY)
    _dismiss_world_dialogue(world)
    assert world._front_interaction()[0] == 'door' and world._interact()
    world._do_warp()
    assert save.map_id == 'echo_cut' and echo.lights(save) == (False, True, False)
    return world


def _cut_walk(world, target, warp=False):
    """Walk each step of a real guidance path, then face the target or take the exit."""
    from game import navigation as nav
    pin = nav.Pin(world.map.id, target, 'Test route', walk=warp)
    dest, path, _ = nav.guidance(world, pin)
    assert dest == target and path, (world.map.id, target)
    for x, y in path[1:]:
        assert not world._blocked(x, y) and world._fade_warp is None
        world.facing = AI.facing_toward(world.px, world.py, x, y)
        world._begin_move(x, y, False)
        world.moving = False
        world._on_arrive(None)
    if warp:
        assert world._fade_warp
        world._do_warp()
        assert not world._blocked(world.px, world.py)
        assert (world.px, world.py) not in world.map.warps
    else:
        world.facing = AI.facing_toward(world.px, world.py, *target)
        world._sync_save()
        assert world._front_tile() == target


def test_stonebreak_story_unlock_only_after_sela_win():
    from game import echo, navigation as nav
    save = _save_with([('sprigit', 16), ('voltkit', 14)])
    assert 'echo_trail' not in nav.missions(save)
    world = _world_at(save, 'whisper', 18, 17, 'down')
    assert world._blocked(18, 18) and world._interact()
    assert 'Ranger Sela' in world.app.stack[-1].lines[0]
    assert not save.has_flag(echo.ENTRY) and 'echo_cut' not in nav.routes('vale', save)
    grove = _world_at(save, 'grove', 23, 10, 'left')
    assert grove._interact()
    battle = _dismiss_world_dialogue(grove)
    assert isinstance(battle, BattleState) and not save.has_flag(echo.STONEBREAK)
    battle.outcome = 'win'
    battle._finish()
    assert save.has_flag(echo.STONEBREAK) and Q.is_active(save, 'echo_trail')
    assert any('Stonebreak' in line for line in grove.app.stack[-1].lines)
    assert nav.objective(save, 'echo_trail').tile == (18, 18)
    assert not save.has_flag(echo.ENTRY) and grove._blocked(23, 9)


def test_stonebreak_legacy_party_independence_and_entrance_collision():
    from copy import deepcopy
    from game import echo, navigation as nav
    original = deepcopy(M.MAP_DEFS)
    for sid in ('cindle', 'sprigit', 'driblet', 'breezel', 'pebblit', 'voltkit'):
        old = _save_with([(sid, 7)]).serialize()
        old.update(flags=['ranger1_beaten'], show_follower=False, started=True)
        save = GameData.from_dict(old)
        world = _world_at(save, 'whisper', 18, 17, 'down')
        assert 'echo_trail' in nav.missions(save) and 'echo_cut' not in save.explored
        save.tracked_quest = 'echo_trail'
        assert world._tracked_route()[:2] == ((18, 18), [(18, 17)])
        partner = save.party.lead
        partner.hp = 0
        assert world._interact() and world._blocked(18, 18)
        assert not save.has_flag(echo.ENTRY) and 'echo_trail' not in save.quests
        _dismiss_world_dialogue(world)
        partner.hp = 1
        before = partner.serialize()
        world.update(_menu_input(action='confirm'), .01)
        assert partner.serialize() == before and not world._blocked(18, 18)
        assert world._hunter_move_blocked(None, 18, 18)
        assert Q.step_index(save, 'echo_trail') == 1 and world._tracked_route()[1][-1] == (18, 18)
        assert echo.stonebreak(save, world.map.fixtures[18, 18]) == []
        assert _world_at(GameData(), 'whisper', 18, 17, 'down')._blocked(18, 18)
    assert M.MAP_DEFS == original


def test_echo_shortcut_opens_both_ways_without_bypassing_story_gates():
    from game import echo, navigation as nav
    world = _cut_start()
    save = world.save
    long_way = ['grove', 'whisper', 'saltwind', 'breakwater']
    assert nav.routes('grove', save)['breakwater'] == long_way
    for pos in ((3, 2), (13, 2), (8, 3), (3, 10)):
        assert world._blocked(*pos)
        _cut_walk(world, pos)
        assert world._front_interaction()[0] == 'fixture'
        if pos != (3, 10):
            assert world._interact() and not world._fade_warp
            _dismiss_world_dialogue(world)
    for target in ((8, 1), (1, 10)):
        assert not nav.guidance(world, nav.Pin('echo_cut', target, 'Sealed'))[1]
    _cut_walk(world, (8, 12), warp=True)
    assert save.map_id == 'whisper' and world._tracked_route()[0] == (18, 18)
    _cut_walk(world, (18, 18), warp=True)
    for x in (4, 12):
        _cut_walk(world, (x, 6))
        assert world._interact()
    assert save.has_flag(echo.LINK) and Q.step_index(save, 'echo_trail') == 2
    _dismiss_world_dialogue(world)
    assert world._tracked_route()[0] == (3, 2)
    assert nav.routes('grove', save)['breakwater'] == ['grove', 'echo_cut', 'breakwater']
    assert nav.routes('breakwater', save)['grove'] == ['breakwater', 'echo_cut', 'grove']
    assert not {'spring', 'frostmere', 'tidevault', 'starwell'}.intersection(nav.routes('echo_cut', save))
    for pos, dest in (((13, 2), 'breakwater'), ((8, 9), 'echo_cut'),
                      ((3, 2), 'grove'), ((23, 9), 'echo_cut'), ((3, 2), 'grove')):
        _cut_walk(world, pos, warp=True)
        assert world.map.id == dest
    assert world._tracked_route()[0] == (22, 10)
    _cut_walk(world, (22, 10))
    before = save.money
    assert world._interact() and Q.is_done(save, 'echo_trail') and not save.tracked_quest
    assert save.money == before + 350 and any('60 Trainer EXP' in line for line in world.app.stack[-1].lines)
    _dismiss_world_dialogue(world)
    assert world._interact() and save.money == before + 350


def test_echo_hints_are_optional_and_solve_every_pattern():
    from game import echo
    from game.menus import ChoiceState
    world = _cut_start()
    save = world.save
    assert world._tracked_route()[0] == (6, 9)
    _cut_walk(world, (6, 9))
    for action in ('cancel', 'confirm'):
        assert world._interact() and isinstance(world.app.stack[-1], ChoiceState)
        world.app.stack[-1].update(_menu_input(action=action), .01)
        _dismiss_world_dialogue(world)
        assert not save.has_flag('echo_hint') and echo.lights(save) == (False, True, False)
    assert world._interact()
    world.app.stack[-1].update(_menu_input('down'), .01)
    world.app.stack[-1].update(_menu_input(action='confirm'), .01)
    _dismiss_world_dialogue(world)
    assert world._tracked_route()[0] == (4, 6)
    _cut_walk(world, (8, 6))  # Not the suggested move: the hint must expire anyway.
    assert world._interact() and not save.has_flag('echo_hint')
    assert world._tracked_route()[0] == (6, 9) and '2/3' in world._tracked_route()[2]
    for mask in range(8):
        state = GameData()
        state.flags.update(flag for i, flag in enumerate(echo.LIGHTS) if mask & (1 << i))
        if mask == 7:
            state.set_flag(echo.LINK)
        for _ in range(3):
            if state.has_flag(echo.LINK):
                break
            move = echo.next_move(state)
            assert move is not None and echo.NAMES[move] in echo.hint(state)
            echo.strike(state, move)
        assert all(echo.lights(state)) and state.has_flag(echo.LINK)
        assert echo.next_move(state) is None and 'Breakwater' in echo.hint(state)
        for i in range(3):
            echo.strike(state, i)
            assert all(echo.lights(state)) and state.has_flag(echo.LINK)


def test_echo_mid_puzzle_save_backup_and_isolated_slots():
    from tempfile import TemporaryDirectory
    from game import echo
    from game.save_slots import preview_slot, slot_path, load_slot
    from game.overworld import OverworldState
    world = _cut_start()
    _cut_walk(world, (4, 6))
    assert world._interact() and echo.lights(world.save) == (True, False, False)
    echo.hint(world.save)
    with TemporaryDirectory() as tmp:
        first = os.path.join(tmp, C.SAVE_FILE)
        other = slot_path(first, 2)
        GameData().save_to_file(other)
        world.save.save_to_file(first)
        world = OverworldState(_StubApp(load_slot(first)))
        world.app.stack[:] = [world]
        assert world._tracked_route()[0] == (12, 6) and not world._blocked(world.px, world.py)
        _cut_walk(world, (12, 6))
        assert world._interact() and world.save.has_flag(echo.LINK)
        world.save.save_to_file(first)
        assert all(echo.lights(load_slot(first))) and load_slot(first).has_flag(echo.LINK)
        assert not load_slot(other).has_flag(echo.ENTRY) and 'echo_cut' not in load_slot(other).explored
        with open(first, 'w', encoding='utf-8') as f:
            f.write('{')
        recovered, backup = preview_slot(first)
        assert backup and recovered.map_id == 'echo_cut' and not recovered.has_flag(echo.LINK)
        assert echo.lights(recovered) == (True, False, False) and recovered.has_flag('echo_hint')
        _cut_walk(OverworldState(_StubApp(recovered)), (8, 12), warp=True)
        assert recovered.map_id == 'whisper'


def test_echo_cache_and_treasury_pay_only_once_and_stay_open():
    from game import echo
    world = _cut_start()
    _cut_walk(world, (3, 10))
    assert world._interact() and world.save.has_flag(echo.CACHE)
    _dismiss_world_dialogue(world)
    assert not world._blocked(3, 10) and not world._front_interaction()
    _cut_walk(world, (1, 10))
    assert world._interact() and world.save.inventory.count('sigil_shard') == 2
    _dismiss_world_dialogue(world)
    for x in (12, 4):
        _cut_walk(world, (x, 6))
        assert world._interact()
    _dismiss_world_dialogue(world)
    _cut_walk(world, (8, 1))
    assert world._interact() and world.save.inventory.count('prime_crystal') == 2
    _dismiss_world_dialogue(world)
    save = GameData.from_dict(world.save.serialize())
    world = _world_at(save, save.map_id, save.px, save.py, save.facing)
    for p in ((8, 1), (8, 3), (1, 10), (3, 10)):
        assert not world._blocked(*p)
        _cut_walk(world, p)
        assert not world._front_interaction() or world._front_interaction()[0] == 'companion'
    assert save.inventory.count('prime_crystal') == save.inventory.count('sigil_shard') == 2
    _cut_walk(world, (8, 12), warp=True)


def test_echo_art_atlas_and_crystal_chimes():
    from pathlib import Path
    from unittest.mock import patch
    from game import audio, echo, world_art
    from game.atlas import AtlasState
    screen = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    world = _cut_start()
    before = world.save.serialize()
    for local in (True, False):
        atlas = AtlasState(world.app)
        atlas.local = local
        atlas.draw(screen)
        assert atlas.pins['echo_trail'].tile == (6, 9)
    world.draw(screen)
    assert before == world.save.serialize()
    for key in ('arch', 'relay'):
        assert pygame.image.tobytes(world_art.prop(key), 'RGBA') != pygame.image.tobytes(world_art.prop(key, True), 'RGBA')
    _cut_walk(world, (3, 10))
    assert world._interact()
    with patch('pygame.time.get_ticks', return_value=world._shatter[2]+170):
        world.draw(screen)
    _dismiss_world_dialogue(world)
    paths = audio.status()['sfx']
    assert len({Path(paths[name]).read_bytes() for name in echo.LIGHTS}) == 3
    with patch.object(audio, 'sfx') as sound:
        for x in (4, 12):
            _cut_walk(world, (x, 6))
            assert world._interact()
        assert [c.args[0] for c in sound.call_args_list] == ['echo_west', *echo.LIGHTS]
    world.draw(screen)


def test_v2_roster_family_distribution_and_habitat_completeness():
    targets = {data['evolve'][1] for data in SPECIES.values() if data.get('evolve')}
    roots = [sid for sid in SPECIES if sid not in targets]
    lengths = []
    for root in roots:
        species = root
        length = 0
        while SPECIES[species].get('evolve'):
            species = SPECIES[species]['evolve'][1]
            length += 1
        lengths.append(length)
    assert len(SPECIES) == 100
    assert {length: lengths.count(length) for length in set(lengths)} == {0: 20, 1: 22, 2: 12}
    available = {sid for region in M.MAP_DEFS.values()
                 for sid, *_ in region.get('encounters', []) + region.get('night_encounters', [])}
    available |= {sid for region in M.MAP_DEFS.values()
                  for fixture in region.get('fixtures', [])
                  for sid, *_ in fixture.get('encounters', [])}
    available |= {data['evolve'][1] for sid, data in SPECIES.items()
                  if sid in available and data.get('evolve')}
    assert set(D.bondable_species()) <= available
    assert set(D.UNBONDABLE) == {'nullith', 'bellreign'}


def test_v2_field_tools_persist_and_require_prerequisites():
    save = _save_with([('driblet', 12)])
    save.started = True
    rock = adventure.cracked(1, 1, adventure.MILL_ENTRY)
    assert adventure.breakrock(save, rock)
    assert not save.has_flag(adventure.MILL_ENTRY)
    save.set_flag(adventure.STONEBREAK)
    assert adventure.breakrock(save, rock)
    assert save.has_flag(adventure.MILL_ENTRY)
    assert adventure.learn_tool(save, adventure.BOND_THREAD, 'Bond Thread')
    assert adventure.toggle_thread(save, 'hushwater', (3, 11))
    assert adventure.anchor_position(save, 'hushwater') == (3, 11)
    assert not adventure.thread_passes((3, 11), (8, 10), (10, 11))
    assert adventure.thread_passes((3, 11), (17, 11), (10, 11))
    bell = adventure.thread_target(10, 11, adventure.MILL_BRIDGE)
    lines = adventure.use_target(save, 'hushwater', (17, 11), bell)
    assert save.has_flag(adventure.MILL_BRIDGE)
    assert any('upper-right' in line for line in lines)
    restored = GameData.from_dict(save.serialize())
    assert restored.has_flag(adventure.MILL_BRIDGE)
    assert restored.adventure == save.adventure


def test_v2_tidewalk_collision_and_water_save_reload():
    save = _save_with([('driblet', 18)])
    save.started = True
    world = _world_at(save, 'verdant_sanctuary', 12, 14, 'down')
    assert world._blocked(17, 4)
    save.set_flag(adventure.TIDEWALK)
    assert not world._blocked(17, 4)
    assert not world._blocked(18, 4)
    assert world._blocked(16, 4)  # the stone spine is never Tidewalkable
    save.px, save.py = 17, 4
    loaded = GameData.from_dict(save.serialize())
    assert loaded.map_id == 'verdant_sanctuary' and (loaded.px, loaded.py) == (17, 4)
    assert loaded.has_flag(adventure.TIDEWALK)


def test_v2_keeper_aria_opens_root_gate_and_guardian_rewards_once():
    save = _save_with([('cindle', 40), ('sprigit', 40)])
    save.started = True
    save.set_flag(adventure.MILL_RESTORED)
    save.quests['hollow_beyond'] = Q.DONE
    world = _world_at(save, 'verdant_village', 7, 8, 'right')
    assert world._interact()
    _dismiss_world_dialogue(world)
    assert Q.is_active(save, 'root_song')
    assert save.has_flag(adventure.VERDANT_ENTRY)
    assert save.has_flag('root_song_started')
    sanctuary = _world_at(save, 'verdant_sanctuary', 12, 3, 'up')
    assert sanctuary._interact()
    battle = _accept_guardian(sanctuary)
    assert isinstance(battle, BattleState)
    battle.outcome = 'win'
    battle._finish()
    assert save.has_flag(adventure.ROOT_GUARDIAN)
    money = save.money
    assert sanctuary._npc_visible(next(n for n in sanctuary.map.npcs if n.get('boss')) ) is False
    assert save.money == money


def test_guardian_levels_use_party_not_trainer_and_stay_put_after_training():
    for area in ('spring', 'tidevault', 'starwell', 'verdant_sanctuary'):
        npc = next(n for n in M.get_map(area).npcs if n.get('boss'))
        original = list(npc['battle'])
        floor, edge = npc['challenge']
        for level in (1, 14, 20, 50):
            save = _save_with([('cindle',level)])
            team = adventure.guardian_team(save, npc)
            ceiling = max(lv for _, lv in original)
            assert max(lv for _, lv in team) == min(ceiling, max(floor, level+edge))
            assert npc['battle'] == original
    save = _save_with([('cindle',13), ('pebblit',16), ('breezel',15), ('zephlit',15)])
    save.char_level = 22
    save.party.members[1].hp = 0
    save.flags.add(adventure.TIDEWALK)
    world = _world_at(save, 'verdant_sanctuary', 12, 3, 'up')
    assert save.adventure['challenge:root_guardian'] == 19
    assert world._interact()
    choice = _dismiss_world_dialogue(world)
    choice.update(_menu_input(action='cancel'), 0)
    assert world.app.stack == [world] and not save.has_flag(adventure.ROOT_GUARDIAN)
    save.party.members[0].gain_xp(xp_for_level(30))
    save = GameData.from_dict(save.serialize())
    world = _world_at(save, 'verdant_sanctuary', 12, 3, 'up')
    assert world._interact()
    battle = _accept_guardian(world)
    assert [a.level for a in battle.enemy_team] == [19, 17]
    assert all('vinewhip' in a.moves for a in battle.enemy_team)
    assert not battle.can_catch and not battle.can_run
    save.adventure['challenge:root_guardian'] = 'bad'
    # Recompute from the trained team only when the stored level is corrupt.
    # Clamp the Lv 30 outlier to 19: ceil((19+16+15)/3) + 3 = 20.
    guardian = next(n for n in world.map.npcs if n.get('boss'))
    assert adventure.guardian_team(save, guardian)[0][1] == 20


def test_rootsong_practice_is_repeatable_and_loss_stays_at_the_sign():
    save = _save_with([('pyrachs', 28), ('tidewyrm', 28)])
    save.char_level = 28
    world = _world_at(save, 'verdant_sanctuary', 12, 12, 'right')
    old_money, old_flags = save.money, set(save.flags)
    for index, level in enumerate((13, 16)):
        before = [a.xp for a in save.party.members]
        assert world._interact()
        choice = world.app.stack[-1]
        if index:
            choice.update(_menu_input(direction='down'), 0)
        choice.update(_menu_input(action='confirm'), 0)
        battle = world.app.stack[-1]
        assert not battle.can_catch and [a.level for a in battle.enemies] == [level,level]
        assert _autoplay(battle) == 'win'
        assert all(a.xp > xp for a, xp in zip(save.party.members, before))
        assert save.money == old_money and save.flags == old_flags
    assert world._interact()
    world.app.stack[-1].update(_menu_input(action='confirm'), 0)
    for a in save.party.members:
        a.hp = 0
    battle = world.app.stack[-1]
    battle.outcome = 'lose'
    battle._finish()
    assert _dismiss_world_dialogue(world) is world
    assert save.map_id == 'verdant_sanctuary' and all(a.hp == a.max_hp for a in save.party.members)


def test_bond_rank_is_visible_and_costs_no_card_over_the_limit():
    save = _save_with([('cindle', 15)], bond_crystal=1)
    save.char_level = 22
    battle = BattleState(_StubApp(save), [Aether('solmane', 28)])
    _drain(battle)
    bond = next(i for i in battle.menu.items if i.value == 'bond')
    assert bond.right == 'Limit Lv 27'
    assert not battle.take_item('bond_crystal') and save.inventory.count('bond_crystal') == 1
    assert any('Trainer Lv 23' in line for line, _ in battle.msg_queue)


def test_rootsong_wildlife_and_atlas_change_together_after_guardian():
    from game.atlas import wildlife
    from game import navigation
    save = _save_with([('cindle', 15)])
    world = _world_at(save, 'verdant_sanctuary', 12, 14, 'up')
    m = world.map
    for won in (False, True):
        if won:
            save.set_flag(adventure.ROOT_GUARDIAN)
        for night in (False, True):
            table = wildlife(m, night, flags=save.flags)
            assert (min(row[2] for row in table), max(row[3] for row in table)) == ((20,28) if won else (15,18))
            assert bool(navigation._habitat(save, 'briarhart', [m.id])) is won
        world._start_encounter()
        battle = world.app.stack[-1]
        assert battle.can_catch and any(sid == battle.enemy.species_id and lo <= battle.enemy.level <= hi
                                        for sid, _, lo, hi in table)
        world.app.pop()


def test_exit_prompts_follow_warps_without_revealing_hidden_passages():
    save = _save_with([('cindle', 15)])
    world = _world_at(save, 'whisper', 20, 17, 'right')
    assert not world._nearby_exit() and world._front_interaction()[0] == 'fixture'
    save.set_flag(adventure.MILL_ENTRY)
    assert world._nearby_exit() == 'To Hushwater Mill'
    for mid, data in M.MAP_DEFS.items():
        for (x, y), warp in data['warps'].items():
            if 'need_flag' in warp:
                save.set_flag(warp['need_flag'])
            if 'need_item' in warp:
                save.inventory.add(warp['need_item'])
            world = _world_at(save, mid, x, y+1, 'up')
            assert world._front_interaction() == ('door', warp, 'To ' + M.MAP_DEFS[warp['to']]['name']), mid
            assert world._interact() and world._fade_warp[0] == warp['to']


def test_mill_and_root_gates_have_visible_open_and_closed_states():
    from game import world_art
    save = _save_with([('cindle', 15)])
    assert len({pygame.image.tobytes(world_art.trail_exit(d), 'RGBA')
                for d in ('up', 'down', 'left', 'right')}) == 4
    for mid, x, y, direction, flag in [('hushwater',19,2,'up',adventure.MILL_RESTORED),
                                        ('verdant_village',12,14,'down',adventure.VERDANT_ENTRY)]:
        world = _world_at(save, mid, x, y, direction)
        world.report_time = 0
        p = world._front_tile()
        assert world.map.char_at(*p) == '=' and world._nearby_exit().startswith('Locked: ')
        assert world._interact() and not world._fade_warp
        _dismiss_world_dialogue(world)
        def gate_pixels():
            screen = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
            world.draw(screen)
            cx, cy = world._camera(*world._player_pixel())
            tile = world._world.subsurface(p[0]*C.TILE-cx, p[1]*C.TILE-cy, C.TILE, C.TILE)
            return pygame.image.tobytes(tile, 'RGB')
        closed = gate_pixels()
        save.set_flag(flag)
        assert world._nearby_exit().startswith('To ') and gate_pixels() != closed
        assert world._interact() and world._fade_warp
        world._do_warp()
        assert not world._blocked(world.px, world.py)


def test_v2_visible_reedpip_is_a_one_time_discovery():
    save = _save_with([('cindle', 12)])
    save.started = True
    save.set_flag(adventure.MILL_BRIDGE)
    world = _world_at(save, 'hushwater', 8, 6, 'right')
    reedpip = next(n for n in world.map.npcs if n.get('wild'))
    assert world._npc_visible(reedpip)
    assert world._interact()
    battle = _dismiss_world_dialogue(world)
    assert isinstance(battle, BattleState)
    battle.outcome = 'caught'
    battle._finish()
    assert save.has_flag(adventure.visible_key(reedpip))
    assert not world._npc_visible(reedpip)


# Adventure Expansion
# ---------------------------------------------------------------------------
def _lantern_save():
    save = _save_with([('breezel', 15), ('driblet', 12)])
    save.started, save.show_follower = True, False
    save.flags.update((adventure.STONEBREAK, adventure.MILL_ENTRY, adventure.MILL_BRIDGE,
                       adventure.MILL_RESTORED, adventure.BOND_THREAD, adventure.VERDANT_ENTRY,
                       adventure.ROOT_BRIDGE, adventure.TIDEWALK, adventure.ROOT_GUARDIAN,
                       'hiker1_beaten', 'bandit_beaten'))
    save.quests['hollow_beyond'] = Q.DONE
    save.adventure['challenge:root_guardian'] = 19
    return save


def _follow_objective(world, wait_for=None):
    """Follow the displayed path, including real arrivals, then use the marked object."""
    for _ in range(8):
        dest, path, hint = world._tracked_route()
        assert dest and path, (world.map.id, dest, hint, world.save.quest_step)
        for x, y in path[1:]:
            assert not world._blocked(x, y) and abs(x-world.px)+abs(y-world.py) == 1
            world.facing = AI.facing_toward(world.px, world.py, x, y)
            world._begin_move(x, y, False)
            world.moving = False
            world._on_arrive(None)
        if world._fade_warp:
            world._do_warp()
            assert not world._blocked(world.px, world.py)
            assert (world.px, world.py) not in world.map.warps
            continue
        world.facing = AI.facing_toward(world.px, world.py, *dest)
        world._sync_save()
        assert world._front_tile() == dest and world._interact(), (world.map.id, dest, hint)
        if wait_for:
            _pick_field_option(world, 'Wait for ' + wait_for)
            assert world._interact()
            _pick_field_option(world, 'Listen')
        assert _dismiss_world_dialogue(world) is world
        return dest
    raise AssertionError(f'{world.save.tracked_quest} route loops between maps')


def test_lantern_run_can_be_walked_from_offer_to_report_with_no_shortcuts():
    from unittest.mock import patch
    from game import navigation
    save = _lantern_save()
    save.quests['root_song'], save.quest_step['root_song'] = Q.ACTIVE, 4
    world = _world_at(save, 'verdant_village', 7, 8, 'right')
    assert world._interact() and Q.is_done(save, 'root_song')
    assert any('Herbalist Fen' in line for line in world.app.stack[-1].lines)
    _dismiss_world_dialogue(world)
    assert 'lantern_run' in navigation.missions(save)
    save.tracked_quest = 'lantern_run'
    lead, other = save.party.members
    before, second, mp, money = lead.xp, other.xp, lead.mp, save.money
    with patch.object(C, 'ENCOUNTER_CHANCE', 0):
        assert _follow_objective(world) == (21, 10) and save.has_flag(fieldwork.VINECALL)
        assert Q.is_active(save, 'lantern_run') and 'wickroot' not in save.explored
        for step, target in enumerate(((2,4), (6,11), (3,8), (13,8), (8,3), (8,1)), 1):
            assert _follow_objective(world) == target
            assert Q.step_index(save, 'lantern_run') == step
        assert set(fieldwork.ABILITIES) <= save.flags
        for pos in [(x,10) for x in range(6,12)] + [(11,9)]:
            assert _follow_objective(world) == pos
        assert save.has_flag(fieldwork.PLATE) and world._block_tile() == (11,8)
        assert _follow_objective(world) == (9,3) and save.has_flag(fieldwork.PUMP)
        assert _follow_objective(world) == (21,10) and Q.is_done(save, 'lantern_run')
    assert save.map_id == 'verdant_village' and not save.tracked_quest
    assert lead.xp == before + 920 and lead.mp == mp and other.xp == second
    assert save.adventure['challenge:root_guardian'] == 19
    assert save.money == money + 800 and save.inventory.has('insight_tonic')
    assert world._interact() and save.money == money + 800
    assert not {'spring','tidevault','starwell'}.intersection(navigation.routes('vale', save))


def test_lantern_prerequisites_hidden_doors_and_new_fixture_spawn_safety():
    from game import atlas, navigation
    save = _lantern_save()
    save.flags.remove(adventure.ROOT_GUARDIAN)
    save.tracked_quest = 'main'
    world = _world_at(save, 'verdant_village', 20, 10, 'right')
    assert 'lantern_run' not in navigation.missions(save)
    assert world._interact() and not save.has_flag(fieldwork.VINECALL)
    _dismiss_world_dialogue(world)
    save.set_flag(adventure.ROOT_GUARDIAN)
    assert world._interact() and save.tracked_quest == 'main'
    assert save.has_flag(fieldwork.VINECALL)
    for area, tile, target, ability in [('hushwater',(2,4),'wickroot',fieldwork.VINECALL),
                                        ('grove',(8,1),'coilworks',fieldwork.VOLT_CHARGE)]:
        save.flags.discard(ability)
        x, y = tile
        world = _world_at(save, area, x, y+1, 'up')
        assert world._blocked(*tile) and atlas._hidden(save, target)
        assert not world._nearby_exit() or M.MAP_DEFS[target]['name'] not in world._nearby_exit()
        assert world._interact() and not world._fade_warp
        _dismiss_world_dialogue(world)
        save.set_flag(ability)
        for a in save.party.members:
            a.hp = 0
        assert world._interact() and world._blocked(*tile)
        _dismiss_world_dialogue(world)
        save.party.heal_all()
        assert world._interact() and not world._blocked(*tile)
        _dismiss_world_dialogue(world)
        assert not atlas._hidden(save, target) and world._front_interaction()[0] == 'door'
        assert world._interact()
        world._do_warp()
        assert world.map.id == target and not world._blocked(world.px, world.py)
        _cut_walk(world, next(iter(world.map.warps)), warp=True)
        assert world.map.id == area
    for mid, tile in [('whisper',(5,8)), ('breakwater',(17,3)), ('frostmere',(13,5)),
                      ('frostmere',(22,4)), ('whisper',(10,3)), ('hushwater',(2,4))]:
        world = _world_at(GameData(), mid, *tile, 'up')
        assert (world.px, world.py) == (world.save.px, world.save.py) != tile
        assert not world._blocked(world.px, world.py) and (world.px, world.py) not in world.map.warps


def test_wickroot_order_lighting_saves_and_one_time_treasure():
    from tempfile import TemporaryDirectory
    from game import navigation, world_art
    from game.save_slots import load_slot, backup_path
    save = _lantern_save()
    save.flags.update((fieldwork.CELLAR, fieldwork.VINECALL))
    Q.start(save, 'lantern_run')
    world = _world_at(save, 'wickroot', 8, 12, 'up')
    assert not navigation.guidance(world, navigation.Pin('wickroot', (8,3), 'Brazier'))[1]
    xp = save.party.lead.xp
    for tile in ((3,8), (6,11), (13,8)):
        _cut_walk(world, tile)
        assert world._interact()
        _dismiss_world_dialogue(world)
        assert not save.has_flag(fieldwork.EAST) and save.party.lead.xp == xp
    assert save.has_flag(fieldwork.EMBERLIGHT) and world._blocked(8,6)
    _cut_walk(world, (3,8))
    assert world._interact()
    _dismiss_world_dialogue(world)
    assert world._interact() and save.party.lead.xp == xp + 90
    _dismiss_world_dialogue(world)
    with TemporaryDirectory() as tmp:
        path = os.path.join(tmp, C.SAVE_FILE)
        save.save_to_file(path)
        save = load_slot(path)
        world = _world_at(save, save.map_id, save.px, save.py, save.facing)
        assert save.has_flag(fieldwork.WEST) and not save.has_flag(fieldwork.EAST)
        _cut_walk(world, (13,8))
        assert world._interact() and not world._blocked(8,6)
        _dismiss_world_dialogue(world)
        save.save_to_file(path)
        assert load_slot(path).has_flag(fieldwork.EAST) and not load_slot(backup_path(path)).has_flag(fieldwork.EAST)
    for chest in world.map.chests:
        _cut_walk(world, (chest['x'], chest['y']))
        assert world._interact()
        _dismiss_world_dialogue(world)
        assert not world._interact() and save.inventory.count(chest['item']) == chest['qty']
    shade = pygame.Surface((400,288), pygame.SRCALPHA)
    screen = pygame.Surface(shade.get_size())
    world_art.cave_light(screen, shade, (100,144), False, [])
    dark = shade.get_at((200,144)).a
    world_art.cave_light(screen, shade, (100,144), True, [(350,144)])
    assert shade.get_at((200,144)).a < dark and shade.get_at((350,144)).a == 0


def test_coilworks_every_push_can_reach_reset_and_exit_and_stone_persists():
    from game import navigation as nav
    save = _lantern_save()
    save.flags.update((fieldwork.LIFT, fieldwork.VOLT_CHARGE))
    world = _world_at(save, 'coilworks', 9, 13, 'up')
    puzzle = world.map.block_puzzle
    assert not nav.guidance(world, nav.Pin('coilworks', (9,3), 'Pump'))[1]
    start_xp = save.party.lead.xp
    for x in range(5,14):
        for y in range(8,12):
            if not world.map.tile_walkable(x,y) or (x,y) == puzzle['plate']:
                continue
            save.blocks['coilworks'] = (x,y)
            assert world._block_tile() == (x,y)
            for goal in (nav.Pin('coilworks',(6,12),'Reset'), nav.Pin('coilworks',(9,14),'Exit',True)):
                assert nav.guidance(world, goal)[1]
    _cut_walk(world, (6,12))
    assert world._interact() and world._block_tile() == puzzle['start']
    _dismiss_world_dialogue(world)
    assert save.party.lead.xp == start_xp
    world = _world_at(save, 'coilworks', 5, 10, 'right')
    assert world._interact() and world._block_tile() == (7,10)
    loaded = GameData.from_dict(save.serialize())
    world = _world_at(loaded, 'coilworks', 9, 13, 'up')
    assert world._block_tile() == (7,10)
    for bad in (None, ['a', 9], [8,9], [9,14], [11,8], [999,0], [6]):
        broken = GameData.from_dict(dict(save.serialize(), blocks={'coilworks': bad}))
        assert fieldwork.stone_position(broken, world.map) == puzzle['start']
    loaded.set_flag(fieldwork.PLATE)
    assert world._block_tile() == puzzle['plate'] and not world._blocked(*puzzle['gate'])
    _cut_walk(world, (6,12))
    assert world._interact() and world._block_tile() == puzzle['plate']
    _dismiss_world_dialogue(world)
    for target in ((2,3), (16,3), (9,3), (9,3)):
        _cut_walk(world, target)
        assert world._interact()
        _dismiss_world_dialogue(world)
    assert loaded.party.lead.xp == start_xp + 200 and loaded.has_flag(fieldwork.PUMP)
    assert loaded.inventory.count('aether_crystal') == 2 and loaded.inventory.has('keen_charm')


def test_field_exp_preserves_move_choices_evolution_and_fainted_lead():
    from game.menus import ChoiceState
    save = _save_with([('driblet', 8), ('ashdrift', 23)])
    first, partner = save.party.members
    first.hp = 0
    old_xp, old_moves = first.xp, list(partner.moves)
    partner.xp = xp_for_level(24)-1
    save.flags.update((adventure.MILL_RESTORED, fieldwork.VINECALL))
    world = _world_at(save, 'whisper', 10, 4, 'up')
    assert not world._visible_chest(10,3) and world._interact()
    assert first.xp == old_xp and partner.species_id == 'scaldron' and 'scaldron' in save.dex_bonded
    choice = _dismiss_world_dialogue(world)
    assert isinstance(choice, ChoiceState) and partner.moves == old_moves
    choice.update(_menu_input(action='cancel'), 0)
    choice = world.app.stack[-1]
    assert isinstance(choice, ChoiceState) and partner.moves == old_moves
    choice.update(_menu_input(direction='down'), 0)
    choice.update(_menu_input(action='confirm'), 0)
    assert _dismiss_world_dialogue(world) is world and partner.moves == ['mist', *old_moves[1:]]
    assert world._front_interaction()[0] == 'chest' and world._interact()
    assert save.inventory.has('bond_charm') and not world._blocked(10,3)
    save.set_flag(fieldwork.EMBERLIGHT)
    world = _world_at(save, 'frostmere', 22, 5, 'up')
    assert not world._visible_chest(23,4) and world._interact()
    _dismiss_world_dialogue(world)
    xp = partner.xp
    assert world._interact() and partner.xp == xp
    _dismiss_world_dialogue(world)
    _cut_walk(world, (23,4))
    assert world._interact() and save.inventory.count('max_revive') == 2


def test_existing_field_puzzles_pay_once_but_not_on_legacy_revisits():
    world = _cut_start()
    lead = world.save.party.lead
    xp = lead.xp
    for x in (4,12,12):
        _cut_walk(world, (x,6))
        assert world._interact()
        _dismiss_world_dialogue(world)
    assert lead.xp == xp + fieldwork.PUZZLE_XP['echo_link']
    save = _save_with([('breezel', 15)])
    save.set_flag(adventure.BOND_THREAD)
    world = _world_at(save, 'hushwater', 11, 11, 'left')
    xp = save.party.lead.xp
    assert world._interact() and save.party.lead.xp == xp
    _dismiss_world_dialogue(world)
    adventure.toggle_thread(save, 'hushwater', (3,11))
    assert world._interact() and save.party.lead.xp == xp + 80
    old = GameData.from_dict(save.serialize())
    assert _world_at(old, 'hushwater', 11, 11, 'left')._interact() and old.party.lead.xp == xp + 80
    save.set_flag('coast_lantern_walk')
    world = _world_at(save, 'breakwater', 28, 10, 'right')
    for _ in range(2):
        assert world._interact() and save.party.lead.xp == xp + 180
        _dismiss_world_dialogue(world)


def test_field_guide_browses_all_tools_without_unlocking_or_spending_anything():
    from game.menus import PauseMenuState
    from game import world_art
    save = _lantern_save()
    world = _world_at(save, 'verdant_village', 20, 10, 'right')
    pause = PauseMenuState(world.app)
    before = save.serialize()
    for _ in range(2):
        pause.update(_menu_input(direction='up'), .01)
    assert pause.menu.selected() == 'abilities'
    pause.update(_menu_input(action='confirm'), .01)
    screen = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    assert pause.mode == 'abilities' and len(pause.menu.items) == 6
    for flag, (_, art, source, usage) in fieldwork.ABILITIES.items():
        assert pause.menu.selected() == flag and source and usage
        assert world_art.prop(art).get_bounding_rect().width > 8
        pause.draw(screen)
        pause.update(_menu_input(direction='down'), .01)
    pause.update(_menu_input(action='cancel'), .01)
    assert pause.mode == 'main' and pause.menu.selected() == 'abilities' and save.serialize() == before


def test_regional_practice_signs_offer_two_difficulties_rest_and_safe_losses():
    for mid, x, y, levels in [('whisper',5,9,(4,7)), ('breakwater',17,4,(10,14)), ('frostmere',13,6,(17,20))]:
        save = _save_with([('pyrachs',32),('tidewyrm',32)])
        world = _world_at(save, mid, x, y, 'up')
        old_money, flags = save.money, set(save.flags)
        for index, level in enumerate(levels):
            assert world._interact()
            choice = world.app.stack[-1]
            choice.menu.index = index
            choice.update(_menu_input(action='confirm'), 0)
            battle = world.app.stack[-1]
            assert not battle.can_catch and [a.level for a in battle.enemies] == [level,level]
            if index:
                for a in save.party.members:
                    a.hp = 0
                battle.outcome = 'lose'
                battle._finish()
                assert _dismiss_world_dialogue(world) is world and save.map_id == mid
            else:
                xp = save.party.lead.xp
                assert _autoplay(battle) == 'win' and save.party.lead.xp > xp
            assert save.money == old_money and save.flags == flags
        assert all(a.hp == a.max_hp for a in save.party.members)
        save.party.lead.hp = 1
        assert world._interact()
        choice = world.app.stack[-1]
        choice.menu.index = 2
        choice.update(_menu_input(action='confirm'), 0)
        assert save.party.lead.hp == save.party.lead.max_hp


def test_packaged_audio_check_handles_full_width_chime_names_and_missing_files():
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from game import audio
    from tools.smoke_exe import check_audio
    with TemporaryDirectory() as tmp, patch.object(audio, '_enabled', True):
        path = Path(tmp) / 'audio_status.txt'
        audio.write_status_log(path)
        log = path.read_text(encoding='utf-8')
    check_audio(log)
    for broken, reason in ((log.replace('echo_heart.wav', 'other.wav'), 'echo_heart'),
                           (log.replace('mixer enabled: True', 'mixer enabled: False'), 'mixer')):
        try:
            check_audio(broken)
        except RuntimeError as error:
            assert reason in str(error)
        else:
            raise AssertionError(f'Audio check missed {reason}')


# Living Aetheria
# ---------------------------------------------------------------------------
def _pick_field_option(world, prefix):
    from game.menus import ChoiceState
    choice = world.app.stack[-1]
    assert isinstance(choice, ChoiceState), type(choice)
    for _ in choice.menu.items:
        if choice.menu.items[choice.menu.index].label.startswith(prefix):
            choice.update(_menu_input(action='confirm'), 0)
            return world.app.stack[-1]
        choice.update(_menu_input('down'), 0)
    raise AssertionError((prefix, [i.label for i in choice.menu.items]))


def test_chasing_skies_full_walk_wait_reload_and_permanent_unlock():
    from unittest.mock import patch
    from game import navigation
    save = _save_with([('cindle', 10)])
    save.started = True
    save.show_follower = False
    save.tracked_quest = 'main'
    save.quests['pell_salves'] = Q.DONE
    world = _world_at(save, 'vale', 17, 8, 'up')
    assert 'chasing_skies' in navigation.missions(save)
    assert world._interact() and Q.is_active(save, 'chasing_skies')
    assert save.tracked_quest == 'main' and _dismiss_world_dialogue(world) is world
    save.tracked_quest = 'chasing_skies'
    money, mp = save.money, save.party.lead.mp
    with patch.object(C, 'ENCOUNTER_CHANCE', 0), patch('game.audio.sfx') as sfx:
        for step, (target, sky, chime) in enumerate([((14,5),'Rain','echo_west'),
                                                    ((8,7),'Harsh Sun','echo_heart'),
                                                    ((15,4),'Gale Storm','echo_east')], 1):
            assert _follow_objective(world, sky) == target
            assert Q.step_index(save, 'chasing_skies') == step
            assert any(call.args == (chime,) for call in sfx.call_args_list)
            assert world._interact()
            _pick_field_option(world, 'Listen')
            assert _dismiss_world_dialogue(world) is world
            assert sum(call.args == (chime,) for call in sfx.call_args_list) == 1
            assert save.party.lead.friendship == 5*step + save.party.lead.steps//32 * (2 if save.party.lead.personality == 'Loyal' else 1)
            save = GameData.from_dict(save.serialize())
            world = _world_at(save, save.map_id, save.px, save.py, save.facing)
        assert save.party.lead.mp == mp and save.money == money and save.night
        _follow_objective(world)
    assert Q.is_done(save, 'chasing_skies') and save.tracked_quest is None
    assert save.money == money+450 and save.inventory.count('prime_crystal') == 3
    assert save.inventory.count('trail_treat') == 2 and world._interact()
    assert save.money == money+450 and 'Glimmer' in world.app.stack[-1].lines[0]
    grove = _world_at(save, 'grove', 18, 6, 'up')
    glimmer = next(n for n in grove.map.npcs if n.get('creature') == 'glimmer')
    assert grove._npc_visible(glimmer)
    save.world_clock = 0
    grove._refresh_conditions()
    assert not grove._npc_visible(glimmer)


def test_vanes_reject_early_wrong_order_weather_and_exhaustion():
    from game import forecast, navigation
    save = GameData()
    world = _world_at(save, 'vale', 14, 5, 'down')
    assert not world._blocked(world.px, world.py) and (world.px, world.py) != (14,5)
    assert 'chasing_skies' not in navigation.missions(save)
    world.facing = AI.facing_toward(world.px, world.py, 14, 5)
    assert world._interact()
    assert 'Pell' in _pick_field_option(world, 'Listen').lines[0]
    _dismiss_world_dialogue(world)
    save.party.add(Aether('voltkit', 8))
    Q.start(save, 'chasing_skies')
    assert world._interact() and 'Rain' in _pick_field_option(world, 'Listen').lines[0]
    _dismiss_world_dialogue(world)
    assert world._interact()
    world.app.stack[-1].update(_menu_input(action='cancel'), 0)
    assert save.world_clock == 0 and world._interact()
    _pick_field_option(world, 'Wait for Rain')
    assert world.sky == 'rain' and save.world_clock == 100
    save.party.lead.hp = 0
    assert world._interact() and 'rested' in _pick_field_option(world, 'Listen').lines[0]
    save.party.heal_all()
    other = _world_at(save, 'whisper', 8, 8, 'up')
    assert other._interact() and 'order' in _pick_field_option(other, 'Listen').lines[0]
    assert not save.has_flag('vane_petal') and not save.has_flag('vane_reed')
    assert forecast.next_phase('breakwater', 145, 'rain') == 180
    assert forecast.next_phase('vale', 230, 'rain') == 100
    assert forecast.next_phase('whisper', 70, 'sun') == 55


def test_roaming_routes_and_scheduled_residents_leave_roads_open():
    from game import living, routines, navigation
    for mid in living.VISITORS:
        m = M.get_map(mid)
        stops = set()
        for npc in m.npcs:
            path = npc.get('trail') or routines.ROUTES.get(npc['name'], ((),))[0]
            if not path:
                continue
            assert path[0] == (npc['x'], npc['y']) and len(path) == len(set(path))
            assert not stops.intersection(path) and not set(path).intersection(_arrival_tiles(mid))
            stops.update(path)
            for a,b in zip(path,path[1:]):
                assert abs(a[0]-b[0])+abs(a[1]-b[1]) == 1
            for p in path:
                assert m.tile_walkable(*p) and p not in m.warps and p not in m.fixtures
                assert m.npc_at(*p) in (None,npc) and m.chest_at(*p) is None
        save = _lantern_save()
        save.flags.update(('bellreign_calmed','hollow_pump','echo_link','echo_entry','coast_lantern_sea'))
        save.quests['chasing_skies'] = Q.DONE
        for tick in (0, 55, 100, 140, 180, 220):
            save.world_clock = tick
            world = _world_at(save, mid, *_arrival_tiles(mid)[0], 'down')
            for p in m.warps:
                if navigation.unlocked(save, m.warps[p]):
                    assert navigation._shortest_walk(world, {p}), (mid, tick, p)
            for r in world.residents.values():
                if world._npc_visible(r['npc']):
                    pin = navigation.Pin(mid, (r['x'], r['y']), 'Talk')
                    assert navigation.guidance(world, pin)[1], (mid, tick, r)


def test_roamers_match_species_levels_retry_and_persist_only_on_bond():
    from unittest.mock import patch
    from game import living
    keys = set()
    for mid, visitors in living.VISITORS.items():
        for npc in visitors:
            if not npc.get('wild'):
                continue
            save = _save_with([('pyrachs',24)], bond_crystal=1)
            save.char_level = 24
            save.world_clock = 144 if npc.get('night') or npc.get('sky') == 'storm' else 108
            save.quests['chasing_skies'] = Q.DONE
            save.set_flag('hollow_pump')
            key = adventure.visible_key(npc)
            assert key not in keys and npc['creature'] in D.bondable_species()
            keys.add(key)
            world = _world_at(save, mid, *_arrival_tiles(mid)[0], 'down')
            r = world.residents[id(npc)]
            assert world._npc_visible(npc) and world._blocked(r['x'],r['y'])
            for outcome in ('ran', 'win', 'caught'):
                assert world._talk(npc)
                battle = world.app.stack[-1]
                assert battle.kind == 'wild' and len(battle.enemy_team) == 1
                assert battle.enemy.species_id == npc['creature'] and battle.enemy.moves
                assert npc['levels'][0] <= battle.enemy.level <= npc['levels'][1]
                if outcome == 'caught':
                    _drain(battle)
                    with patch.object(battle,'_attempt_catch',return_value=(True,4)):
                        assert battle.take_item('bond_crystal')
                    _drain(battle)
                else:
                    battle.outcome = outcome
                    battle._finish()
                assert save.has_flag(key) == (outcome == 'caught')
            assert not world._blocked(r['x'],r['y']) and not world._talk(npc)
            save = GameData.from_dict(save.serialize())
            assert npc['creature'] in save.dex_bonded and not save.has_flag('visible:mill_reedpip')
            assert not _world_at(save, mid, save.px, save.py, 'up')._npc_visible(npc)
    assert len(keys) == 12


def test_roamers_approach_flee_and_reserve_targets_without_forcing_battles():
    from game import routines, living
    save = _save_with([('driblet', 7)])
    world = _world_at(save, 'whisper', 6, 8, 'up')
    bee = next(r for r in world.residents.values() if r['npc']['name'] == 'Breezel')
    routines.advance(world, 0)
    assert bee['target'] == (4,7) and world._blocked(4,7) and world._blocked(3,7)
    for _ in range(7):
        routines.advance(world, routines.STEP)
    assert (bee['x'],bee['y']) == (6,7) and not world._blocked(3,7)
    assert world.app.stack == [world] and not save.dex_seen
    assert 'Lv 4-6' in world._front_interaction()[2]
    save.world_clock = 144
    storm = _world_at(save, 'breakwater', 18, 4, 'right')
    shy = next(r for r in storm.residents.values() if r['npc']['name'] == 'Coilume')
    routines.advance(storm, .1)
    assert not shy['target']
    routines.advance(storm, .1, running=True)
    assert shy['target'] == (20,4) and storm._blocked(20,4)
    save.world_clock = 180
    storm._refresh_conditions()
    assert not shy['target'] and not storm._blocked(20,4) and not storm._blocked(19,4)
    save.world_clock = 144
    storm._refresh_conditions()
    living.play(save)
    routines.advance(storm, .1, running=True)
    assert not shy['target'] and 'Rare' in storm._front_interaction()[2]


def test_weather_arrivals_do_not_land_on_player_follower_or_move_target():
    from game import routines
    save = _save_with([('finnow',10)])
    save.world_clock = 139
    world = _world_at(save, 'vale', 7, 10, 'right')
    world._begin_move(8,10,True)
    assert world.companion_tile == (6,10)
    save.world_clock = 140
    world._refresh_conditions()
    trader = next(r for r in world.residents.values() if r['npc'].get('shop'))
    assert not world._npc_visible(trader['npc']) and not world._blocked(8,10)
    world.moving = False
    world._on_arrive(None)
    routines.advance(world, 0)
    assert world._npc_visible(trader['npc']) and (trader['x'],trader['y']) == (6,10)
    assert world._blocked(6,10) and not world._blocked(7,10) and not world._blocked(8,10)
    save.world_clock = 0
    world._refresh_conditions()
    assert not world._blocked(6,10)


def test_companion_scout_and_play_are_non_destructive_and_step_limited():
    from game import living
    save = _save_with([('driblet',8), ('cindle',8)])
    world = _world_at(save, 'whisper', 3, 9, 'right')
    world.facing = 'left'
    assert world._interact()
    lines = _pick_field_option(world, 'Scout').lines
    assert len(lines) == 1 and 'Breezel' in lines[0] and not save.dex_seen
    _dismiss_world_dialogue(world)
    assert world._interact()
    _pick_field_option(world, 'Play together')
    before = save.party.lead.friendship
    assert before in (1,2) and living.calm_steps(save) == 32
    living.play(save)
    assert save.party.lead.friendship == before
    save = GameData.from_dict(save.serialize())
    save.party.members.reverse()
    world = _world_at(save, 'vale', 8, 8, 'right')
    assert living.calm_steps(save) == 32
    for i in range(32):
        world._begin_move(9-i%2,8,True)
        world.moving = False
        world._on_arrive(None)
        assert living.calm_steps(save) == 31-i
    save.adventure['play_wait'] = 'bad'
    assert not living.calm_steps(save)
    living.play(save)
    assert living.calm_steps(save) == 32


def test_traders_rotate_stock_by_region_and_respect_shop_prices():
    from game import living, ui
    from game.menus import ShopState
    save = _save_with([('cindle',7)])
    save.money = 2000
    save.charisma = 5
    for tick, expected in [(0, {'grove','saltwind'}), (140, {'vale','verdant_village'})]:
        save.world_clock = tick
        visited = set()
        for mid, group in living.VISITORS.items():
            for trader in group:
                if not trader.get('shop'):
                    continue
                world = _world_at(save, mid, *_arrival_tiles(mid)[0], 'right')
                if not world._npc_visible(trader):
                    assert mid not in expected
                    continue
                visited.add(mid)
                assert world._talk(trader)
                shop = _dismiss_world_dialogue(world)
                assert isinstance(shop, ShopState) and shop.stock == trader['shop'] and shop.title == trader['name']
                item = shop.menu.selected()
                coin, count = save.money, save.inventory.count(item)
                shop.update(_menu_input(action='confirm'),0)
                assert save.money == coin-round(ITEMS[item]['price']*.85) and save.inventory.count(item) == count+1
                for face in ('up','down','left','right'):
                    frames = [ui._char_png_for(ui._slug(trader['name']),face,p) for p in range(3)]
                    assert len({pygame.image.tobytes(f,'RGBA') for f in frames}) == 3
        assert visited == expected


def test_optional_rematches_first_wins_losses_and_repeat_exp_preserve_story():
    from game import living
    from game.menus import ChoiceState
    from unittest.mock import patch
    for name, bouts in living.REMATCHES.items():
        mid, npc = next((m, n) for m in M.ALL_MAP_IDS for n in M.get_map(m).npcs if n['name'] == name)
        for label, level, slots, team, prize in bouts:
            save = _save_with([('pyrachs',42), ('tidewyrm',42)])
            save.char_level = 43
            save.flags.update((npc['defeat_flag'], 'bonded_wild_aether'))  # two owned partners, as on reload
            save.quests.update(echo_trail=Q.DONE, kade_starter_lesson=Q.DONE)
            save.adventure['challenge:root_guardian'] = 19
            money, flags = save.money, set(save.flags)
            for outcome in ('cancel','lose','win','win'):
                world = _world_at(save, mid, *_arrival_tiles(mid)[0], 'up')
                assert world._talk(npc)
                choice = _dismiss_world_dialogue(world)
                assert isinstance(choice, ChoiceState)
                if outcome == 'cancel':
                    choice.update(_menu_input(action='cancel'),0)
                    assert world.app.stack == [world] and save.flags == flags
                    continue
                battle = _pick_field_option(world, f'Lv {level} ')
                assert not battle.can_run and not battle.can_catch and not battle.reward
                assert len(battle.enemies) == slots and tuple(a.species_id for a in battle.enemy_team) == team
                if outcome == 'lose':
                    for member in save.party.members:
                        member.hp = 0
                    battle.outcome = 'lose'
                    battle._finish()
                    assert all(m.hp == m.max_hp for m in save.party.members) and save.flags == flags
                else:
                    xp = save.party.lead.xp
                    with patch('game.battle.random.random', return_value=.25):
                        assert _autoplay(battle) == 'win'
                    assert save.party.lead.xp > xp and save.inventory.count(prize) == 1
                    assert save.flags == flags | {living.clear_key(label)}
                assert _dismiss_world_dialogue(world) is world and save.money == money and save.map_id == mid
                assert save.adventure == {'challenge:root_guardian':19}
                save = GameData.from_dict(save.serialize())


def test_new_fishing_spots_first_bond_only_and_no_pier_stamps():
    from game.activities import FishingState
    from unittest.mock import patch
    save = _save_with([('cindle',20)], bond_crystal=8)
    save.char_level = 21
    pool = _world_at(save,'verdant_village',22,8,'up')
    assert pool._front_interaction() is None
    save.flags.update(('hollow_pump','tidewalk'))
    assert not pool._blocked(22,7) and pool._interact()
    assert 'Tavi' in pool.app.stack[-1].lines[0]
    save.quests['tavi_shoalfin'] = Q.ACTIVE
    for mid,x,y,tick,sid,prize,num in [('breakwater',15,12,0,'saltoad','prime_crystal',2),
                                      ('breakwater',15,12,85,'kelpup','prime_crystal',2),
                                      ('breakwater',15,12,142,'coilume','prime_crystal',2),
                                      ('verdant_village',22,8,145,'mosaikoi','bond_charm',1)]:
        save.world_clock = tick
        for outcome in ('ran','win','caught','caught'):
            world = _world_at(save,mid,x,y,'up')
            assert world._interact()
            fish = world.app.stack[-1]
            assert isinstance(fish,FishingState) and not fish.derby
            with patch('game.maps.random.uniform',return_value=1):
                fish.update(_menu_input(action='confirm'),fish.bite+.05)
            battle = world.app.stack[-1]
            assert battle.enemy.species_id == sid
            before = save.inventory.count(prize)
            if outcome == 'caught':
                _drain(battle)
                with patch.object(battle, '_attempt_catch', return_value=(True,4)):
                    assert battle.take_item('bond_crystal')
                _drain(battle)
                assert save.inventory.count(prize) == num
            else:
                battle.outcome = outcome
                battle._finish()
                assert save.inventory.count(prize) == before
            assert not save.derby_count and _dismiss_world_dialogue(world) is world
            save = GameData.from_dict(save.serialize())


def test_roaming_atlas_only_previews_available_visitors_without_dex_credit():
    from game.atlas import AtlasState
    from unittest.mock import patch
    save = _lantern_save()
    save.world_clock = 144
    world = _world_at(save,'breakwater',19,5,'up')
    screen = pygame.Surface((800,576))
    for captured, expected in [(False,['saltoad','coilume']), (True,['saltoad'])]:
        if captured:
            save.set_flag('visible:trail_coilume')
        atlas = AtlasState(world.app)
        atlas.local, atlas.page = True, 3
        before = save.serialize()
        with patch('game.atlas.draw_creature') as draw, patch('game.atlas._badge') as badge:
            atlas.draw(screen)
            assert [c.args[1] for c in draw.call_args_list] == expected
            assert any(c.args[-1] == 'W' for c in badge.call_args_list) == (not captured)
        assert before == save.serialize() and not save.dex_seen


def test_living_dialogue_changes_with_lilies_and_follows_moving_child():
    from game import routines
    save = _lantern_save()
    save.world_clock = 45
    world = _world_at(save,'verdant_village',8,10,'down')
    assert routines.destination('Canopy Child',45) == (8,11)
    assert world._interact() and 'Tuftlet' not in world.app.stack[-1].lines[0]
    _dismiss_world_dialogue(world)
    save.set_flag('hollow_pump')
    assert world._interact() and 'Herbalist Fen' in world.app.stack[-1].lines[0]
    _dismiss_world_dialogue(world)
    save.quests['lantern_run'] = Q.DONE
    assert world._interact() and 'Tuftlet' in world.app.stack[-1].lines[0]


# Direct runner
# ---------------------------------------------------------------------------
def _run_all():
    funcs = [v for k, v in sorted(globals().items())
             if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in funcs:
        fn()
        passed += 1
        print(f"  PASS  {fn.__name__}")
    print(f"\n{passed}/{len(funcs)} tests passed.")
    return passed == len(funcs)


if __name__ == "__main__":
    ok = _run_all()
    sys.exit(0 if ok else 1)
