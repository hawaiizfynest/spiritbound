"""Exploration tools and persistent field puzzles for Spiritbound v2.0.

The adventure layer belongs to the journey rather than to a particular Aether or
combat move.  It deliberately stores only small, JSON-friendly state in
``GameData.adventure`` so older saves remain valid and puzzle progress survives
reloads.

Written by LJ "HawaiizFynest" Eblacas
"""

from . import quests

STONEBREAK = "ranger1_beaten"
BOND_THREAD = "bond_thread"
TIDEWALK = "tidewalk"
MILL_ENTRY = "mill_entry"
MILL_BRIDGE = "mill_bridge"
MILL_RESTORED = "mill_restored"
VERDANT_ENTRY = "verdant_entry"
ROOT_BRIDGE = "root_bridge"
ROOT_GUARDIAN = "root_guardian"


def guardian_team(save, npc):
    """Set the challenge once on arrival. Training after that can outlevel it."""
    team = npc['battle']
    if 'challenge' not in npc or not save.party.members or save.has_flag(npc['defeat_flag']):
        return team
    floor, edge = npc['challenge']
    ceiling = max(level for _, level in team)
    key = 'challenge:' + npc['defeat_flag']
    peak = save.adventure.get(key)
    if type(peak) is not int or not floor <= peak <= ceiling:
        # Fainting, party order and a low-level passenger don't lower the target.
        # A single much higher catch shouldn't drag the whole team up either.
        best = sorted((a.level for a in save.party.members), reverse=True)[:3]
        if len(best) > 1:
            best[0] = min(best[0], best[1] + 3)
        reference = (sum(best) + len(best) - 1) // len(best)
        peak = min(ceiling, max(floor, reference + edge))
        save.adventure[key] = peak
    return [(sid, peak - (ceiling - level)) for sid, level in team]


def passage(area, x, y, face, flag=None):
    """Create an authored warp whose opening is controlled by a saved flag."""
    return {'to': area, 'tx': x, 'ty': y, 'face': face,
            **({'need_flag': flag, 'locked': 'The way is still sealed.'} if flag else {})}


def gate(x, y, name, flag, art="seal", *, block=True):
    """Make a permanent barrier or an interactable field-tool fixture."""
    return {"x": x, "y": y, "name": name, "art": art, "barrier": flag,
            "flag": flag, "block": block}


def cracked(x, y, flag, destination="Hushwater Mill"):
    return {"x": x, "y": y, "name": "Gold-veined rubble", "art": "cracked",
            "barrier": flag, "flag": flag, "stonebreak": True,
            "ability": "stonebreak", "destination": destination}


def thread_anchor(x, y, name="Bond ring", *, need_flag=None):
    fixture = {"x": x, "y": y, "name": name, "art": "ring",
               "thread_anchor": True, "block": False}
    if need_flag:
        fixture["need_flag"] = need_flag
    return fixture


def thread_target(x, y, flag, name="Resonance bell", *, need_flag=None):
    fixture = {"x": x, "y": y, "name": name, "art": "bell",
               "thread_target": True, "flag": flag, "block": False}
    if need_flag:
        fixture["need_flag"] = need_flag
    return fixture


def tool(save, ability):
    return save.has_flag(ability)


def breakrock(save, rock):
    """Open a Stonebreak gate and notify any active objective once."""
    if not rock.get("barrier") or not sealed(save, rock):
        return []
    if not save.has_flag(STONEBREAK):
        return ["The rubble has a gold seam. Ranger Sela can teach you Stonebreak in Hollow Grove."]
    if not save.party.lead:
        return ['Bring a rested partner to use Stonebreak. Any Aether can help.']
    flag = rock["flag"]
    save.set_flag(flag)
    lines = ["Your partner split the gold-veined rubble!", f"The way to {rock.get('destination', 'the old trail')} is open."]
    return lines + quests.notify(save, "flag", flag=flag)


def sealed(save, fixture):
    return "barrier" in fixture and not save.has_flag(fixture["barrier"])


def _anchor(save):
    state = getattr(save, "adventure", {}).get("thread_anchor")
    if not state:
        return None
    return state.get("map"), (state.get("x"), state.get("y"))


def anchored(save, map_id):
    state = _anchor(save)
    return state and state[0] == map_id


def anchor_position(save, map_id):
    state = _anchor(save)
    return state[1] if state and state[0] == map_id else None


def toggle_thread(save, map_id, position):
    """Anchor or release the bond thread at a ring.

    The position is kept in the save so a player can save halfway through a
    room without silently resetting the companion puzzle.
    """
    current = _anchor(save)
    if current == (map_id, position):
        save.adventure.pop("thread_anchor", None)
        return ["The bond thread folds back into your partner."]
    save.adventure["thread_anchor"] = {"map": map_id, "x": position[0], "y": position[1]}
    return ["Your partner holds the ring. A pale thread stretches between you.",
            "Walk until the thread passes through a resonance bell."]


def thread_passes(anchor, player, target):
    """True when target lies strictly between anchor and player on a line."""
    if not anchor or not player or not target:
        return False
    ax, ay = anchor
    px, py = player
    tx, ty = target
    vx, vy = px - ax, py - ay
    ux, uy = tx - ax, ty - ay
    dot = vx * ux + vy * uy
    return (vx * uy == vy * ux and 0 < dot < vx * vx + vy * vy)


def use_target(save, map_id, player, fixture):
    """Ring a target when the anchored partner and player line up with it."""
    if fixture.get("need_flag") and not save.has_flag(fixture["need_flag"]):
        return ["The bell's clapper is caught behind a root. Open the first passage first."]
    flag = fixture['flag']
    if save.has_flag(flag):
        return ['The bell is already humming.']
    anchor = anchor_position(save, map_id)
    if not anchor:
        return ["The bell is silent. Anchor your partner at a bond ring first."]
    if not thread_passes(anchor, player, (fixture["x"], fixture["y"])):
        return ["The thread misses the bell. Walk around and try a straighter line."]
    save.set_flag(flag)
    save.adventure.pop("thread_anchor", None)
    lines = ["The bond thread passes through the bell. It answers with a clear note."]
    if flag == MILL_BRIDGE:
        lines.append("Water drains from the first channel. A timber bridge rises in the works.")
        lines.append("The east bond ring is in the upper-right yard, above the millrace. Anchor there to reach the mill heart.")
    elif flag == MILL_RESTORED:
        lines.append("The mill wheel turns! Follow the trail to the arch in the upper-right corner. It leads to Verdant Hollow.")
    return lines + quests.notify(save, "flag", flag=flag)


def learn_tool(save, flag, name):
    if save.has_flag(flag):
        return [f"You already know {name}."]
    save.set_flag(flag)
    return [f"You learned {name}!", "Field tools use your journey's bond, not a combat move slot.",
            *quests.notify(save, 'flag', flag=flag)]


def guardian_ready(save):
    return save.has_flag(ROOT_GUARDIAN)


def visible_key(wild):
    return f"visible:{wild.get('id', wild.get('species', 'wild'))}"
