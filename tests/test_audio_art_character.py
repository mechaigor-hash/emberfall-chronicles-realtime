from pathlib import Path

from emberfall.audio import AudioSettings, chiptune_theme, ensure_audio_assets, sound_command
from emberfall.engine import new_game
from emberfall.models import Tile
from emberfall.realtime import character_creation_lines, monster_art, start_menu_lines


def test_audio_assets_are_real_wav_files(tmp_path):
    assets = ensure_audio_assets(tmp_path)
    assert {path.name for path in assets} >= {"theme.wav", "treasure.wav", "hit.wav", "step.wav"}
    for path in assets:
        assert path.read_bytes()[:4] == b"RIFF"
        assert path.suffix == ".wav"
        assert path.stat().st_size > 1000


def test_chiptune_theme_contains_pcm_audio_bytes():
    data = chiptune_theme(duration=0.15)
    assert data[:4] == b"RIFF"
    assert b"WAVE" in data[:16]
    assert len(data) > 1000


def test_sound_command_prefers_available_players():
    assert sound_command(Path("theme.wav"), AudioSettings(player="paplay")) == ["paplay", "theme.wav"]
    assert sound_command(Path("theme.wav"), AudioSettings(player="none")) == []


def test_monster_ascii_art_is_available_for_known_monsters():
    art = monster_art("ash goblin")
    assert "ash goblin" in art.lower()
    assert len(art.splitlines()) >= 4


def test_start_menu_and_character_creation_lines_show_options():
    assert "EMBERFALL" in "\n".join(start_menu_lines()).upper()
    creation = "\n".join(character_creation_lines("Mira", "ranger", selected=1))
    assert "Mira" in creation
    assert "> ranger" in creation
    assert "warrior" in creation


def test_character_archetypes_affect_hero_stats_and_name():
    warrior = new_game(seed=201, hero_name="Borin", archetype="warrior")
    ranger = new_game(seed=201, hero_name="Mira", archetype="ranger")
    mystic = new_game(seed=201, hero_name="Sera", archetype="mystic")
    assert warrior.player.name == "Borin"
    assert warrior.player.stats.max_hp > ranger.player.stats.max_hp
    assert ranger.player.stats.attack >= warrior.player.stats.attack
    assert mystic.player.stats.defense >= ranger.player.stats.defense


def test_new_labyrinth_uses_definitive_box_walls():
    state = new_game(seed=202, width=41, height=21)
    joined = "\n".join(state.tiles)
    assert Tile.WALL.value not in joined
    assert any(ch in joined for ch in "╬╦╩╠╣═║")
    assert state.tiles[0].startswith("╔")
    assert state.tiles[-1].endswith("╝")


def test_labyrinth_keeps_meaningful_wall_density():
    state = new_game(seed=203, width=41, height=21)
    joined = "".join(state.tiles)
    wall_count = sum(ch in "╔╗╚╝║═╬╦╩╠╣" for ch in joined)
    floor_count = joined.count(Tile.FLOOR.value)
    assert wall_count > floor_count * 0.35
