from __future__ import annotations

import curses
from enum import Enum
from pathlib import Path
from typing import Protocol

from emberfall.audio import AudioSettings, ensure_audio_assets, play_sound
from emberfall.engine import LOOT_EFFECTS, load, move, new_game, render, rest, save
from emberfall.models import Direction, GameState, Tile

DEFAULT_MAP_WIDTH = 79
DEFAULT_MAP_HEIGHT = 31
DEFAULT_VIEW_WIDTH = 79
DEFAULT_VIEW_HEIGHT = 25


class MenuMode(Enum):
    MAP = "map"
    INVENTORY = "inventory"
    STATS = "stats"
    HELP = "help"

    def next(self) -> "MenuMode":
        modes = list(type(self))
        return modes[(modes.index(self) + 1) % len(modes)]


KEY_TO_DIRECTION = {
    curses.KEY_UP: Direction.NORTH,
    curses.KEY_DOWN: Direction.SOUTH,
    curses.KEY_RIGHT: Direction.EAST,
    curses.KEY_LEFT: Direction.WEST,
    ord("w"): Direction.NORTH,
    ord("W"): Direction.NORTH,
    ord("k"): Direction.NORTH,
    ord("K"): Direction.NORTH,
    ord("s"): Direction.SOUTH,
    ord("S"): Direction.SOUTH,
    ord("j"): Direction.SOUTH,
    ord("J"): Direction.SOUTH,
    ord("d"): Direction.EAST,
    ord("D"): Direction.EAST,
    ord("l"): Direction.EAST,
    ord("L"): Direction.EAST,
    ord("a"): Direction.WEST,
    ord("A"): Direction.WEST,
    ord("h"): Direction.WEST,
    ord("H"): Direction.WEST,
}
QUIT_KEYS = {ord("q"), ord("Q"), 27}
REST_KEYS = {ord("r"), ord("R"), ord(" ")}
MENU_KEYS = {ord("m"), ord("M"), 9}
INVENTORY_KEYS = {ord("i"), ord("I")}
STATS_KEYS = {ord("c"), ord("C")}
HELP_KEYS = {ord("?"), ord("/")}
DROP_KEYS = {ord("x"), ord("X"), ord("d"), ord("D")}
USE_KEYS = {ord("u"), ord("U"), 10, 13}


class Window(Protocol):
    def erase(self) -> None: ...

    def addstr(self, *args: object) -> None: ...

    def getch(self) -> int: ...

    def refresh(self) -> None: ...

    def keypad(self, enabled: bool) -> None: ...

    def nodelay(self, enabled: bool) -> None: ...


def key_to_direction(key: int) -> Direction | None:
    """Translate arrow/WASD/vim movement keys into a direction."""
    return KEY_TO_DIRECTION.get(key)


def should_quit(key: int) -> bool:
    """Return True when a realtime input key should close the game."""
    return key in QUIT_KEYS


def status_line() -> str:
    return "Move: arrow keys/WASD · menu: m/tab · inventory: i · compass: c · rest: r · quit: q"


MONSTER_ART = {
    "ash goblin": r"""
 ash goblin
   ,      ,
  /(.-''-.)\
  |  o  o |
  |  .--. |
   \ '--' /
    `----'
""".strip("\n"),
    "bone imp": r"""
 bone imp
    .-.
   (o o)  _
   | O \/ /
   |   _/
   '---'
""".strip("\n"),
    "mire kobold": r"""
 mire kobold
    /\_/\\
   ( •.• )
   /|___|\\
    /   \\
""".strip("\n"),
    "cinder wraith": r"""
 cinder wraith
    .-~~~-. 
   (  . .  )
    )  ^  (
   /.-~~~-.\\
""".strip("\n"),
    "rust knight": r"""
 rust knight
    [o_o]
   /|_#_|\\
    / | \\
   /__|__\\
""".strip("\n"),
}


def monster_art(name: str) -> str:
    return MONSTER_ART.get(name.lower(), MONSTER_ART["ash goblin"])


def start_menu_lines() -> list[str]:
    return [
        "███████╗███╗   ███╗██████╗ ███████╗██████╗ ███████╗ █████╗ ██╗     ██╗     ",
        "██╔════╝████╗ ████║██╔══██╗██╔════╝██╔══██╗██╔════╝██╔══██╗██║     ██║     ",
        "█████╗  ██╔████╔██║██████╔╝█████╗  ██████╔╝█████╗  ███████║██║     ██║     ",
        "██╔══╝  ██║╚██╔╝██║██╔══██╗██╔══╝  ██╔══██╗██╔══╝  ██╔══██║██║     ██║     ",
        "███████╗██║ ╚═╝ ██║██████╔╝███████╗██║  ██║██║     ██║  ██║███████╗███████╗",
        "EMBERFALL CHRONICLES",
        "Press Enter to begin · i inventory · c character · q quit",
    ]


def character_creation_lines(name: str = "Kalidor", archetype: str = "warrior", selected: int = 0) -> list[str]:
    archetypes = ["warrior", "ranger", "mystic"]
    selected = _clamp(selected, 0, len(archetypes) - 1)
    lines = ["== CHARACTER CREATION ==", f"Name: {name}", "Choose a path:"]
    for index, option in enumerate(archetypes):
        marker = ">" if index == selected or option == archetype else " "
        lines.append(f"{marker} {option}")
    lines.extend(["Warrior: HP/DEF", "Ranger: ATK", "Mystic: DEF/relic lore"])
    return lines


def sound_event(event: str, muted: bool = False) -> str:
    """Return a terminal-friendly sound marker; curses mode turns this into a beep."""
    if muted or event == "muted":
        return ""
    return "\a"


def viewport_lines(
    state: GameState,
    *,
    width: int = DEFAULT_VIEW_WIDTH,
    height: int = DEFAULT_VIEW_HEIGHT,
    reveal_all: bool = True,
) -> list[str]:
    """Render a camera window centered on the player inside a large map."""
    width = max(9, width)
    height = max(7, height)
    map_lines = render(state, reveal_all=reveal_all).splitlines()[1 : state.height + 1]
    left = _camera_origin(state.player.position.x, width, state.width)
    top = _camera_origin(state.player.position.y, height, state.height)
    viewport: list[str] = []
    for y in range(top, min(top + height, state.height)):
        line = map_lines[y]
        viewport.append(line[left : left + width].ljust(width))
    while len(viewport) < height:
        viewport.append(" " * width)
    return viewport


def compass_lines(state: GameState) -> list[str]:
    """Return a small compass panel with coordinates and nearby terrain."""
    x, y = state.player.position.x, state.player.position.y
    return [
        "   N   ",
        f"W  @  E   Pos {x},{y}",
        "   S   ",
        f"N: {_short_tile(state, Direction.NORTH)}  S: {_short_tile(state, Direction.SOUTH)}",
        f"W: {_short_tile(state, Direction.WEST)}  E: {_short_tile(state, Direction.EAST)}",
    ]


def inventory_menu_lines(state: GameState, selected: int = 0) -> list[str]:
    """Return player inventory menu lines."""
    lines = ["== INVENTORY ==", f"Gold: {state.player.gold}"]
    if not state.player.inventory:
        return [*lines, "(empty)", "u: use · x/d: drop · arrows: select"]
    selected = _clamp(selected, 0, len(state.player.inventory) - 1)
    for index, item in enumerate(state.player.inventory):
        marker = ">" if index == selected else " "
        effect = LOOT_EFFECTS.get(item, "old reliable gear")
        lines.append(f"{marker} {item} — {effect}")
    lines.append("u/Enter: use · x/d: drop · arrows: select · m: next menu")
    return lines


def stats_menu_lines(state: GameState) -> list[str]:
    stats = state.player.stats
    return [
        "== HERO ==",
        f"Name: {state.player.name}",
        f"HP: {stats.hp}/{stats.max_hp}",
        f"Strength/ATK: {stats.attack}",
        f"Toughness/DEF: {stats.defense}",
        f"Level: {state.player.level}   EXP: {state.player.xp}/{state.player.level * 12}",
        f"Gold: {state.player.gold}",
        f"Relics: {sum(1 for item in state.player.inventory if item in LOOT_EFFECTS)}",
    ]


def help_menu_lines() -> list[str]:
    return [
        "== HELP ==",
        "Goal: collect relics, survive monsters, reach >",
        "Arrow keys/WASD/hjkl: move in real time",
        "i: inventory   c: compass/stats   m/tab: cycle menu",
        "r or space: rest   q/Esc: save and quit",
        "x/d in inventory: drop selected item",
        "u/Enter in inventory: use selected item if possible",
        "--fog: torchlight visibility, --mute: no terminal bell",
    ]


def manage_inventory(state: GameState, selected: int, action: str) -> tuple[str, int]:
    """Apply an inventory menu action and return a message plus new selection."""
    if not state.player.inventory:
        return "Inventory is empty.", 0
    selected = _clamp(selected, 0, len(state.player.inventory) - 1)
    item = state.player.inventory[selected]
    if action == "drop":
        if item == "Weathered Blade":
            return "You keep the Weathered Blade. Dropping it would be unwise.", selected
        state.player.inventory.pop(selected)
        selected = min(selected, max(0, len(state.player.inventory) - 1))
        state.log.append(f"Dropped {item}.")
        return f"Dropped {item}.", selected
    if action == "use":
        if item == "Oaken Charm" and state.player.stats.hp < state.player.stats.max_hp:
            recovered = min(6, state.player.stats.max_hp - state.player.stats.hp)
            state.player.stats.hp += recovered
            state.player.inventory.pop(selected)
            state.log.append(f"Used {item} and recovered {recovered} HP.")
            return f"Used {item}: +{recovered} HP.", min(selected, max(0, len(state.player.inventory) - 1))
        return f"{item} has no active use right now.", selected
    return "No inventory action taken.", selected


def play(
    save_path: str | Path = Path("saves/emberfall.json"),
    *,
    seed: int | None = None,
    new: bool = False,
    reveal_all: bool = True,
    hero_name: str = "Kalidor",
    archetype: str = "warrior",
    mute: bool = False,
) -> None:
    """Launch the interactive realtime terminal UI."""
    path = Path(save_path)
    if new or not path.exists():
        state = new_game(
            seed=seed,
            width=DEFAULT_MAP_WIDTH,
            height=DEFAULT_MAP_HEIGHT,
            hero_name=hero_name,
            archetype=archetype,
        )
        save(state, path)
    else:
        state = load(path)
    audio_assets = {asset.stem: asset for asset in ensure_audio_assets(path.parent / "audio")}
    audio_settings = AudioSettings(enabled=not mute)
    curses.wrapper(_run_loop, state, path, reveal_all, mute, audio_assets, audio_settings)


def _run_loop(
    window: Window,
    state: GameState,
    save_path: Path,
    reveal_all: bool,
    mute: bool,
    audio_assets: dict[str, Path],
    audio_settings: AudioSettings,
) -> None:
    _configure_terminal(window)
    mode = MenuMode.MAP
    inventory_selected = 0
    animation = ""
    if not mute:
        play_sound(audio_assets["theme"], audio_settings)
    _draw_start_menu(window, state)
    start_key = window.getch()
    if should_quit(start_key):
        save(state, save_path)
        return
    while True:
        _draw(window, state, reveal_all, mode, inventory_selected, animation)
        animation = ""
        key = window.getch()
        if should_quit(key):
            save(state, save_path)
            return
        if key in MENU_KEYS:
            mode = mode.next()
            continue
        if key in INVENTORY_KEYS:
            mode = MenuMode.INVENTORY
            continue
        if key in STATS_KEYS:
            mode = MenuMode.STATS
            continue
        if key in HELP_KEYS:
            mode = MenuMode.HELP
            continue
        if mode is MenuMode.INVENTORY:
            if key in {curses.KEY_UP, ord("k"), ord("K")}:
                inventory_selected = max(0, inventory_selected - 1)
                continue
            if key in {curses.KEY_DOWN, ord("j"), ord("J")}:
                inventory_selected = min(len(state.player.inventory) - 1, inventory_selected + 1)
                continue
            if key in DROP_KEYS:
                animation, inventory_selected = manage_inventory(state, inventory_selected, "drop")
                save(state, save_path)
                _play_event(audio_assets, audio_settings, "step")
                continue
            if key in USE_KEYS:
                animation, inventory_selected = manage_inventory(state, inventory_selected, "use")
                save(state, save_path)
                _play_event(audio_assets, audio_settings, "step")
                continue
        if key in REST_KEYS:
            before = len(state.log)
            rest(state)
            animation = _latest_event(state, before)
            save(state, save_path)
            continue
        direction = key_to_direction(key)
        if direction is not None:
            before_log = len(state.log)
            before_gold = state.player.gold
            before_hp = state.player.stats.hp
            move(state, direction)
            animation = _movement_animation(
                direction,
                state,
                before_log,
                before_gold,
                before_hp,
                audio_assets,
                audio_settings,
            )
            save(state, save_path)


def _configure_terminal(window: Window) -> None:
    window.keypad(True)
    window.nodelay(False)
    curses.curs_set(0)
    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_WHITE, -1)  # player
        curses.init_pair(2, curses.COLOR_BLACK, -1)  # walls
        curses.init_pair(3, curses.COLOR_WHITE, -1)  # floors
        curses.init_pair(4, curses.COLOR_RED, -1)  # monsters
        curses.init_pair(5, curses.COLOR_YELLOW, -1)  # treasure
        curses.init_pair(6, curses.COLOR_GREEN, -1)  # shrines
        curses.init_pair(7, curses.COLOR_MAGENTA, -1)  # exit
        curses.init_pair(8, curses.COLOR_CYAN, -1)  # UI text
        curses.init_pair(9, curses.COLOR_BLUE, -1)  # menu borders


def _draw_start_menu(window: Window, state: GameState) -> None:
    window.erase()
    for y, line in enumerate(start_menu_lines(), start=1):
        _safe_addstr(window, y, 2, line, _color_pair(7) | curses.A_BOLD)
    for y, line in enumerate(character_creation_lines(state.player.name), start=9):
        _safe_addstr(window, y, 4, line, _color_pair(8))
    window.refresh()


def _draw(
    window: Window,
    state: GameState,
    reveal_all: bool,
    mode: MenuMode,
    inventory_selected: int,
    animation: str,
) -> None:
    window.erase()
    map_width = min(DEFAULT_VIEW_WIDTH, state.width)
    map_height = min(DEFAULT_VIEW_HEIGHT, state.height)
    _safe_addstr(window, 0, 0, _title_bar(state), _color_pair(8) | curses.A_BOLD)
    for y, line in enumerate(viewport_lines(state, width=map_width, height=map_height, reveal_all=reveal_all), start=1):
        _add_colored_line(window, y, 0, line)
    panel_x = map_width + 2
    _draw_panel(window, 1, panel_x, compass_lines(state), "COMPASS")
    _draw_panel(window, 8, panel_x, _mode_lines(state, mode, inventory_selected), mode.value.upper())
    log_y = map_height + 2
    _draw_log(window, log_y, state, animation)
    _safe_addstr(window, log_y + 6, 0, status_line(), _color_pair(8))
    if state.won:
        _safe_addstr(window, log_y + 7, 0, "Victory! Press q to leave the dungeon.", _color_pair(7) | curses.A_BOLD)
    elif not state.player.alive:
        _safe_addstr(window, log_y + 7, 0, "Kalidor has fallen. Press q to leave the dungeon.", _color_pair(4) | curses.A_BOLD)
    window.refresh()


def _title_bar(state: GameState) -> str:
    stats = state.player.stats
    return (
        f" Emberfall Realtime | Depth {state.depth} | HP {stats.hp}/{stats.max_hp} | "
        f"ATK {stats.attack} DEF {stats.defense} | Gold {state.player.gold} | XP {state.player.xp} "
    )


def _mode_lines(state: GameState, mode: MenuMode, selected: int) -> list[str]:
    if mode is MenuMode.INVENTORY:
        return inventory_menu_lines(state, selected)
    if mode is MenuMode.STATS:
        return stats_menu_lines(state)
    if mode is MenuMode.HELP:
        return help_menu_lines()
    return [
        "== MAP MENU ==",
        "Large dungeon camera follows @.",
        f"Map: {state.width}x{state.height}",
        f"Monsters: {sum(1 for monster in state.monsters if monster.alive)}",
        f"Treasures: {len(state.treasures)}",
        f"Shrines: {len(state.shrines)}",
        "-- NEAREST MONSTER --",
        *_nearest_monster_art_lines(state),
        "Press i for inventory, c for hero, ? for help.",
    ]


def _nearest_monster_art_lines(state: GameState) -> list[str]:
    living = [monster for monster in state.monsters if monster.alive]
    if not living:
        return ["No monsters remain."]
    nearest = min(
        living,
        key=lambda monster: abs(monster.position.x - state.player.position.x)
        + abs(monster.position.y - state.player.position.y),
    )
    return monster_art(nearest.name).splitlines()[:7]


def _draw_panel(window: Window, y: int, x: int, lines: list[str], title: str) -> None:
    width = max(30, min(54, max(len(line) for line in lines + [title]) + 4))
    _safe_addstr(window, y, x, f"╔{'═' * (width - 2)}╗", _color_pair(9))
    _safe_addstr(window, y + 1, x, f"║ {title.center(width - 4)} ║", _color_pair(8) | curses.A_BOLD)
    for index, line in enumerate(lines[:14], start=2):
        clipped = line[: width - 4].ljust(width - 4)
        attr = _color_pair(5) | curses.A_BOLD if line.startswith(">") else _color_pair(8)
        _safe_addstr(window, y + index, x, f"║ {clipped} ║", attr)
    bottom = y + min(len(lines), 14) + 2
    _safe_addstr(window, bottom, x, f"╚{'═' * (width - 2)}╝", _color_pair(9))


def _draw_log(window: Window, y: int, state: GameState, animation: str) -> None:
    _safe_addstr(window, y, 0, "═" * 100, _color_pair(9))
    _safe_addstr(window, y + 1, 0, "Game Log:", _color_pair(8) | curses.A_BOLD)
    entries = state.log[-4:]
    for index, entry in enumerate(entries, start=2):
        _safe_addstr(window, y + index, 0, entry[:100], _log_attr(entry))
    if animation:
        _safe_addstr(window, y + 2 + len(entries), 0, f"» {animation}"[:100], _color_pair(5) | curses.A_BOLD)


def _add_colored_line(window: Window, y: int, x: int, line: str) -> None:
    for offset, char in enumerate(line):
        _safe_addstr(window, y, x + offset, char, _glyph_attr(char))


def _glyph_attr(char: str) -> int:
    if char in "╔╗╚╝║═╬╦╩╠╣":
        return _color_pair(2) | curses.A_BOLD
    pairs = {
        Tile.PLAYER.value: _color_pair(1) | curses.A_BOLD,
        Tile.WALL.value: _color_pair(2) | curses.A_DIM,
        Tile.FLOOR.value: _color_pair(3) | curses.A_DIM,
        Tile.MONSTER.value: _color_pair(4) | curses.A_BOLD,
        Tile.TREASURE.value: _color_pair(5) | curses.A_BOLD,
        Tile.SHRINE.value: _color_pair(6) | curses.A_BOLD,
        Tile.EXIT.value: _color_pair(7) | curses.A_BOLD,
    }
    return pairs.get(char, _color_pair(8))


def _log_attr(entry: str) -> int:
    lowered = entry.lower()
    if "hits" in lowered or "fallen" in lowered or "wall" in lowered:
        return _color_pair(4) | curses.A_BOLD
    if "find" in lowered or "gold" in lowered or "level up" in lowered:
        return _color_pair(5) | curses.A_BOLD
    if "shrine" in lowered or "recovers" in lowered:
        return _color_pair(6) | curses.A_BOLD
    if "victory" in lowered or "gate" in lowered:
        return _color_pair(7) | curses.A_BOLD
    return _color_pair(8)


def _camera_origin(center: int, size: int, maximum: int) -> int:
    return _clamp(center - size // 2, 0, max(0, maximum - size))


def _short_tile(state: GameState, direction: Direction) -> str:
    pos = state.player.position.moved(direction)
    if pos.x < 0 or pos.y < 0 or pos.x >= state.width or pos.y >= state.height:
        return "void"
    if any(monster.alive and monster.position == pos for monster in state.monsters):
        return "monster"
    if any(treasure == pos for treasure in state.treasures):
        return "treasure"
    if any(shrine == pos for shrine in state.shrines):
        return "shrine"
    tile = state.tiles[pos.y][pos.x]
    if tile in "╔╗╚╝║═╬╦╩╠╣#":
        return "wall"
    return {".": "floor", ">": "exit"}.get(tile, tile)


def _movement_animation(
    direction: Direction,
    state: GameState,
    before_log: int,
    before_gold: int,
    before_hp: int,
    audio_assets: dict[str, Path],
    audio_settings: AudioSettings,
) -> str:
    latest = _latest_event(state, before_log)
    if state.player.gold > before_gold:
        _play_event(audio_assets, audio_settings, "treasure")
        return "✦ treasure sparkles in the torchlight ✦"
    if state.player.stats.hp < before_hp:
        _play_event(audio_assets, audio_settings, "hit")
        return "⚔ steel flashes in the dark ⚔"
    if "wall" in latest.lower():
        _play_event(audio_assets, audio_settings, "hit")
        return "▒ bump ▒"
    _play_event(audio_assets, audio_settings, "step")
    return f"→ stepped {direction.value}"


def _latest_event(state: GameState, before_log: int) -> str:
    if len(state.log) > before_log:
        return state.log[-1]
    return ""


def _play_event(audio_assets: dict[str, Path], audio_settings: AudioSettings, name: str) -> None:
    asset = audio_assets.get(name)
    if asset is not None:
        play_sound(asset, audio_settings)


def _color_pair(number: int) -> int:
    if curses.has_colors():
        return curses.color_pair(number)
    return 0


def _safe_addstr(window: Window, y: int, x: int, text: str, attr: int = 0) -> None:
    try:
        window.addstr(y, x, text, attr)
    except curses.error:
        # Ignore drawing beyond tiny terminals; the next resize/redraw will recover.
        pass


def _clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(value, maximum))
