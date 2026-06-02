from __future__ import annotations

import curses
from pathlib import Path
from typing import Protocol

from emberfall.engine import load, move, new_game, render, rest, save
from emberfall.models import Direction, GameState, Tile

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
    return "Move: arrow keys/WASD · rest: r or space · quit: q or Esc"


def play(
    save_path: str | Path = Path("saves/emberfall.json"),
    *,
    seed: int | None = None,
    new: bool = False,
    reveal_all: bool = True,
) -> None:
    """Launch the interactive realtime terminal UI."""
    path = Path(save_path)
    if new or not path.exists():
        state = new_game(seed=seed)
        save(state, path)
    else:
        state = load(path)
    curses.wrapper(_run_loop, state, path, reveal_all)


def _run_loop(window: Window, state: GameState, save_path: Path, reveal_all: bool) -> None:
    _configure_terminal(window)
    while True:
        _draw(window, state, reveal_all)
        key = window.getch()
        if should_quit(key):
            save(state, save_path)
            return
        if key in REST_KEYS:
            rest(state)
            save(state, save_path)
            continue
        direction = key_to_direction(key)
        if direction is not None:
            move(state, direction)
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


def _draw(window: Window, state: GameState, reveal_all: bool) -> None:
    window.erase()
    for y, line in enumerate(render(state, reveal_all=reveal_all).splitlines()):
        _add_colored_line(window, y, 0, line)
    footer_y = state.height + 3
    _safe_addstr(window, footer_y, 0, status_line(), _color_pair(8))
    if state.won:
        _safe_addstr(window, footer_y + 1, 0, "Victory! Press q to leave the dungeon.", _color_pair(7))
    elif not state.player.alive:
        _safe_addstr(window, footer_y + 1, 0, "Kalidor has fallen. Press q to leave the dungeon.", _color_pair(4))
    window.refresh()


def _add_colored_line(window: Window, y: int, x: int, line: str) -> None:
    for offset, char in enumerate(line):
        _safe_addstr(window, y, x + offset, char, _glyph_attr(char))


def _glyph_attr(char: str) -> int:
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
