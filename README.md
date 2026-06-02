# Emberfall Chronicles

A Python-based retro fantasy RPG fork with a realtime terminal mode: arrow-key movement, ANSI/curses colour, large scrolling labyrinth dungeons, definitive box-drawing walls, full player HUD, compass, inventory management, start/menu screens, character creation options, monster ASCII portraits, generated WAV chiptune music/SFX, lightweight animations, stalking monsters, treasure, shrines, save/load, and deterministic simulation for tests and CI.

## Quick start

```bash
# Only create the venv if it does not already exist.
[ -d .venv ] || uv venv
uv pip install -e . pytest ruff
uv run emberfall play --new --seed 42
# or keep using command mode:
uv run emberfall new --seed 42
uv run emberfall status
uv run emberfall show --fog
uv run emberfall show --color
uv run emberfall score
uv run emberfall inventory
uv run emberfall look
uv run emberfall objectives
uv run emberfall threats
uv run emberfall log --limit 5
uv run emberfall legend
uv run emberfall bestiary
uv run emberfall combat
uv run emberfall choices
uv run emberfall hint
uv run emberfall route --goal treasure
uv run emberfall route --goal monster
uv run emberfall move east
uv run emberfall simulate --seed 7 --steps 120
```

If `uv venv` says `.venv` already exists, that is not a project failure. Skip venv creation and continue with `uv pip install -e . pytest ruff`.

No mandatory runtime dependencies: the game engine is standard-library Python.

## Realtime play

Run this to move immediately with arrow keys in a colour terminal:

```bash
uv run emberfall play --new --seed 42
uv run emberfall play --new --seed 42 --hero-name Mira --class ranger
uv run emberfall play --new --seed 42 --hero-name Sera --class mystic
```

Controls:

- arrow keys / WASD / vim keys: move
- `m` / Tab: cycle menu panels
- `i`: inventory management
- `c`: compass / hero stats panel
- `?`: help panel
- `x` / `d` in inventory: drop selected item
- `u` / Enter in inventory: use selected item when possible
- `r` or space: rest
- `q` or Esc: save and quit
- add `--fog` for torchlight-only visibility
- generated WAV chiptune theme and sound effects play through `paplay`, `aplay`, or `ffplay` when available
- add `--mute` to disable real audio

## Gameplay

You are **Kalidor**, a blade-bearing wanderer trapped under Emberfall Keep. Explore the maze, fight monsters, find relics, heal at shrines, and reach the ember gate (`>`). Monsters now sense nearby footsteps and stalk toward you through open corridors, so lingering in one place is dangerous. Relics are more than trophies: each treasure grants a small deterministic stat boon such as sharper attacks, sturdier defense, or restored health. The `show --fog` option renders only Kalidor's torchlit surroundings for a more suspenseful retro view, `--color` adds ANSI tinting for walls, monsters, treasure, shrines, exits, and Kalidor, while plain `show` reveals the full saved map. The `inventory` command lists carried gear, gold, and the boon text for each known relic. The `score` command turns gold, XP, relics, defeated monsters, level, and fate into a deterministic score card for comparing delves. The `look` command scouts the four adjacent spaces without advancing the turn, helping you spot monsters, treasure, shrines, and the ember gate before moving. The `objectives` command gives a non-mutating quest readout with remaining treasures, shrines, monsters, and shortest-route hints. The `route` command prints a concrete shortest safe path toward any objective, the exit, treasure, a shrine, or the nearest monster without spending a turn. The `hint` command combines health, nearby fights, treasure, shrine, and exit routes into a single recommended next action. The `choices` command lists every immediate move with its consequence, including walls, open corridors, treasure, shrines, exits, and adjacent combat odds. The `threats` command ranks nearby monsters and calls out whether resting is currently safe. The `bestiary` command groups living monster types with HP, attack, defense, XP, gold, and nearest-distance warnings for combat planning. The `combat` command estimates adjacent fight odds, showing damage both ways, swings to defeat an enemy, and the survival margin before committing to an attack. The `log` command replays recent turn messages as a numbered journal, which is useful after automated or multi-command delves. The `legend` command explains every ASCII map glyph alongside current monster, treasure, shrine, and hero counts for quick orientation. When the corridors are quiet, the `rest` command lets Kalidor spend a turn recovering a little HP, but nearby monsters interrupt the action and still take their turn.

Legend:

| Glyph | Meaning |
| --- | --- |
| `@` | Kalidor |
| `╔ ═ ║ ╬ ╚` | definitive stone labyrinth walls |
| `.` | floor |
| `M` | monster |
| `$` | treasure |
| `+` | shrine |
| `>` | exit |

## Commands

```bash
emberfall play saves/run.json --new --seed 123
emberfall play saves/run.json --fog
emberfall play saves/run.json --mute
emberfall new --seed 123 --save saves/run.json
emberfall show saves/run.json
emberfall show saves/run.json --fog
emberfall show saves/run.json --color
emberfall status saves/run.json
emberfall score saves/run.json
emberfall inventory saves/run.json
emberfall look saves/run.json
emberfall objectives saves/run.json
emberfall threats saves/run.json
emberfall log saves/run.json --limit 5
emberfall legend saves/run.json
emberfall bestiary saves/run.json
emberfall combat saves/run.json
emberfall choices saves/run.json
emberfall hint saves/run.json
emberfall route saves/run.json --goal exit
emberfall route saves/run.json --goal monster
emberfall move north saves/run.json
emberfall move south saves/run.json
emberfall move east saves/run.json
emberfall move west saves/run.json
emberfall rest saves/run.json
emberfall simulate --seed 123 --steps 80
```

## Development roadmap

This repo is intentionally built to be iterated by agents overnight. Near-term ideas:

- patrol routes and ranged monster behavior
- item effects rather than collectible names only
- multi-floor campaign mode
- curses or Textual UI
- procedural town / quest generator
- atmospheric sound/event log flavor

## Test

```bash
uv run pytest
uv run ruff check src tests
```
