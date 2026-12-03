# Roblox Trophy Detection Architecture

This document describes the local multi-signal trophy detection system for Roblox on PS5 via Hydroid.

## Why Local Detection?

Unlike Minecraft Bedrock, Roblox on Android does **not** use Xbox Live achievements. Trophyconf is purely local metadata — there is no live event API to poll. Instead, this tracker observes observable signals from the running app and persistent JSON state.

## Trophy Registry

All trophies are defined in `sce_sys/trophy/trophy00.trp` (parsed at runtime by `roblox_tracker.py`):

| ID | Tier | Name | How It Unlocks |
|---|---|---|---|
| `ROBLOX_GOLD_001` | Gold | Scout | First active session detected |
| `ROBLOX_GOLD_002` | Gold | Explorer | Enter 5 distinct games |
| `ROBLOX_SILVER_001` | Silver | Trailblazer | Enter 15 distinct games |
| `ROBLOX_SILVER_002` | Silver | Pollster | Rate 5 games *(manual trigger)* |
| `ROBLOX_BRONZE_001` | Bronze | Marathon | Accumulate 3600s (1 hour) playtime |
| `ROBLOX_BRONZE_002` | Bronze | One Name, Many Faces | Change avatar look *(manual trigger)* |
| `ROBLOX_BRONZE_003` | Bronze | Strength in Numbers | Follow a connection into a game *(manual trigger)* |
| `ROBLOX_BRONZE_004` | Bronze | Four's Company | Play with 3+ connections *(manual trigger)* |
| `ROBLOX_PLAT_001` | Platinum | Roblox Legend | Derived — auto-unlocks when all 8 base trophies are earned |

## State Files

All tracking data lives in `data/games/Roblox/`:

| File | Purpose |
|---|---|
| `roblox_stats.json` | Current tracking state (playtime, visited places, manual flags) |
| `unlocked_trophies.json` | Set of already-unlocked trophy IDs — prevents double-firing |
| `trophy_poller.pid` | PID of the running tracker process |
| `.notify_trigger.json` | Trigger payload written when a trophy unlocks |
| `.trophy_overlay.json` | Full overlay payload for the C renderer |

## Signal Types

### Automatic Signals

- **Session start/end**: The launcher (`roblox_launcher.py`) polls while the game process is alive. `signal_session_start()` and `signal_session_end()` manage playtime accumulation.
- **Game entry**: Call `signal_game_entered(place_id)` whenever a new Roblox experience is joined. Falls back to counting session transitions if place IDs are unavailable.

### Manual Signals (CLI)

Some trophies depend on internal UI states not exposed to Android logs. These can be triggered manually:

```bash
# From SSH/access on the PS5, or via hydroid shell:
python3 /data/homebrew/PPSA26384/roblox_tracker.py --unlock ROBLOX_BRONZE_002
python3 /data/homebrew/PPSA26384/roblox_tracker.py --unlock ROBLOX_BRONZE_003
python3 /data/homebrew/PPSA26384/roblox_tracker.py --unlock ROBLOX_BRONZE_004
python3 /data/homebrew/PPSA26384/roblox_tracker.py --unlock ROBLOX_SILVER_002
```

### Diagnostic Commands

```bash
# Show full tracker status
python3 roblox_tracker.py --status

# Force-check for pending unlocks (useful after manual state changes)
python3 roblox_tracker.py --check

# Register a new game visit
python3 roblox_tracker.py --enter-game "place_id_here"
```

## Integration with trophy_popup.py Pattern

The tracker writes `.notify_trigger.json` using the same format as the Minecraft poller, so the existing `trophy_popup.py` rendering pipeline consumes it without modification. Each unlock triggers:

1. Write `.trophy_overlay.json` with trophy metadata + icon path
2. Write `.notify_trigger.json` with notification params
3. Add trophy ID to `unlocked_trophies.json`
4. C-layer reads the files and displays the PS5 native popup

## Extending the System

To add a new auto-detected trophy:

1. Add the `<trophy>` node to `sce_sys/trophy/trophy00.trp`
2. Add its icon PNG to `sce_sys/trophy/icons/`
3. Add the trigger condition in `_check_trigger()` in `roblox_tracker.py`
4. Add any state fields needed in `_default_state()`
