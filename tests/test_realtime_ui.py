from emberfall.engine import new_game
from emberfall.models import Position
from emberfall.realtime import (
    DEFAULT_MAP_HEIGHT,
    DEFAULT_MAP_WIDTH,
    MenuMode,
    compass_lines,
    inventory_menu_lines,
    manage_inventory,
    sound_event,
    viewport_lines,
)


def test_realtime_default_map_is_large_like_a_full_roguelike_level():
    state = new_game(seed=101)
    assert state.width >= DEFAULT_MAP_WIDTH
    assert state.height >= DEFAULT_MAP_HEIGHT
    assert len(state.monsters) >= 20
    assert len(state.treasures) >= 10
    assert len(state.shrines) >= 4


def test_viewport_tracks_player_inside_large_map():
    state = new_game(seed=102, width=79, height=31)
    state.player.position = Position(70, 25)
    lines = viewport_lines(state, width=21, height=9, reveal_all=True)
    assert len(lines) == 9
    assert all(len(line) == 21 for line in lines)
    assert any("@" in line for line in lines)


def test_compass_lines_show_cardinal_context_and_coordinates():
    state = new_game(seed=103, width=79, height=31)
    state.player.position = Position(12, 9)
    lines = compass_lines(state)
    text = "\n".join(lines)
    assert "N" in text and "S" in text and "E" in text and "W" in text
    assert "12,9" in text


def test_inventory_menu_lists_selection_controls_and_gold():
    state = new_game(seed=104)
    state.player.inventory.extend(["Ember Ring", "Oaken Charm"])
    lines = inventory_menu_lines(state, selected=1)
    text = "\n".join(lines)
    assert "INVENTORY" in text
    assert "> Ember Ring" in text
    assert "drop" in text
    assert "Gold" in text


def test_manage_inventory_can_drop_selected_non_starting_item():
    state = new_game(seed=105)
    state.player.inventory.extend(["Ember Ring", "Oaken Charm"])
    message, selected = manage_inventory(state, selected=1, action="drop")
    assert "Dropped Ember Ring" in message
    assert "Ember Ring" not in state.player.inventory
    assert selected == 1


def test_sound_events_are_terminal_friendly_escape_sequences():
    assert sound_event("treasure") == "\a"
    assert sound_event("muted") == ""


def test_menu_mode_cycles_between_player_panels():
    assert MenuMode.MAP.next() is MenuMode.INVENTORY
    assert MenuMode.INVENTORY.next() is MenuMode.STATS
    assert MenuMode.STATS.next() is MenuMode.HELP
    assert MenuMode.HELP.next() is MenuMode.MAP
