# Sokoban AI — Single-Agent & 2-Agent Competitive

An object-oriented Python implementation of **Sokoban** featuring:
- **Single-Agent Search**: Uniform Cost Search (UCS) and A\* Search with an admissible **Push-Distance** heuristic (`PushHeuristic`).
- **2-Agent Competitive Mode**: Simultaneous turn-based competitive Sokoban where two independent agents (`agent1.py`, `agent2.py`) compete to push boxes onto targets within a 1000 ms per-turn time budget.

Tested target environment: **macOS 13.7.8 (Ventura), Intel Core i5, Python 3.11**, `pygame==2.6.1`.

## Project Structure

All runnable code lives under `source/task1/`:

```text
source/task1/
├── main.py                  # GUI entrypoint
├── experiment.py            # Benchmark & heuristic verification entrypoint
├── requirements.txt         # Pinned dependencies (pygame==2.6.1, matplotlib==3.10.7)
├── maps/                    # Sokoban map files (.txt)
│   ├── example_map.txt
│   ├── easy_map.txt
│   ├── heuristic_map.txt
│   └── competitive_map.txt
├── sokoban/                 # Core single-agent search package
│   ├── directions.py        # Shared MOVES and COMPETITIVE_MOVES
│   ├── state.py             # Immutable State class
│   ├── game_map.py          # GameMap loader & character validator
│   ├── problem.py           # SokobanProblem & get_successors
│   ├── heuristic.py         # PushHeuristic (reverse BFS + bipartite assignment)
│   └── search.py            # Unified UCS and A* search
├── competitive/             # 2-agent competitive mode package
│   ├── rules.py             # CompetitiveMap, resolve_turn, score_boxes, winner
│   ├── game.py              # CompetitiveMatch controller & timing
│   └── agents/              # Swappable competitive agents
│       ├── base.py          # Shared BaseCompetitiveAgent, deadlock & distance helpers
│       ├── agent1.py        # Agent 1
│       └── agent2.py        # Agent 2
├── gui/                     # Multi-screen pygame GUI package (resizable)
│   ├── app.py               # SokobanApp main loop & window resize handling
│   ├── screen_manager.py    # Stack-based ScreenManager (supports modal overlays)
│   ├── widgets.py           # Button & keyboard-navigable ButtonGroup
│   ├── renderer.py          # Auto-scaling procedural renderer (walls, boxes, facing)
│   ├── theme.py             # Grayscale-friendly light theme & font cache
│   └── screens/
│       ├── main_menu.py     # Main Menu (Play, Versus, How to play, Quit)
│       ├── level_select.py  # Auto-scanned maps/, preview, UCS/A*/Manual selection
│       ├── how_to_play.py   # Controls & board legend
│       ├── single_player.py # AI playback, Manual Play, Solving/Solved overlays
│       ├── pause_menu.py    # Modal Pause overlay
│       └── competitive.py   # 2-agent competitive match screen
└── experiments/
    └── benchmark.py         # Benchmark, deadlock pruning comparison, admissibility checks
```

## Setup

Create and activate a Python 3.11 virtual environment, then install the pinned dependencies from `source/task1/`:

### macOS / Linux

```bash
cd source/task1
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Windows (PowerShell)

```powershell
cd source\task1
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Game

Run from `source/task1/`:

```bash
python main.py
```

## Running Experiments

Run from `source/task1/`:

```bash
python experiment.py
```

This runs:
1. **Search Benchmark** (`UCS` vs `A*` across `easy_map.txt`, `heuristic_map.txt`, and `example_map.txt`) and writes `benchmark_results.csv`.
2. **Deadlock Pruning Comparison** (`A*` with vs. without deadlock pruning) and writes `deadlock_comparison.csv`.
3. **Heuristic Admissibility & Consistency Check** on `heuristic_map.txt`.

## Keybindings

| Key | Screen / Mode | Action |
| :--- | :--- | :--- |
| `Up` / `Down`, `Enter` | Menus | Navigate buttons and select |
| `1` / `2` or `Left` / `Right` | Level Select | Select **UCS** or **A\*** |
| `Enter` / `M` | Level Select | Start **AI Solver** / Start **Manual Play** |
| `Space` | Play (AI) | Pause / Resume autoplay |
| `Right` / `Left` | Play (AI) | Step forward / backward 1 action |
| `Up` / `Down` | Play (AI) | Increase / decrease playback speed |
| `Arrow Keys` / `WASD` | Play (Manual) | Move agent and push boxes |
| `Z` | Play (Manual) | Undo last move |
| `R` | Play / Competitive | Restart / Reset level |
| `M` | Play | Toggle between AI Solver and Manual Play |
| `Esc` / `P` | Play / Competitive | Open **Pause Menu** (or cancel solving) |
| `Right` | Competitive | Advance 1 competitive turn |
| `0`–`9`, `Enter` | Competitive | Set max steps `n` (at step 0) and apply |
