from emberfall.models import Direction
from emberfall.realtime import key_to_direction, should_quit, status_line


def test_arrow_keys_map_to_cardinal_directions():
    assert key_to_direction(259) == Direction.NORTH  # curses.KEY_UP
    assert key_to_direction(258) == Direction.SOUTH  # curses.KEY_DOWN
    assert key_to_direction(261) == Direction.EAST  # curses.KEY_RIGHT
    assert key_to_direction(260) == Direction.WEST  # curses.KEY_LEFT


def test_wasd_and_vim_keys_also_work_for_terminals():
    assert key_to_direction(ord("w")) == Direction.NORTH
    assert key_to_direction(ord("s")) == Direction.SOUTH
    assert key_to_direction(ord("d")) == Direction.EAST
    assert key_to_direction(ord("a")) == Direction.WEST
    assert key_to_direction(ord("k")) == Direction.NORTH
    assert key_to_direction(ord("j")) == Direction.SOUTH
    assert key_to_direction(ord("l")) == Direction.EAST
    assert key_to_direction(ord("h")) == Direction.WEST


def test_non_movement_keys_are_ignored_or_quit():
    assert key_to_direction(ord("x")) is None
    assert should_quit(ord("q"))
    assert should_quit(27)  # escape
    assert not should_quit(ord("w"))


def test_status_line_explains_realtime_controls():
    line = status_line()
    assert "arrow keys" in line
    assert "q" in line
    assert "r" in line
