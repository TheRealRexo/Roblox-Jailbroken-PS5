#!/usr/bin/env python3
"""
Roblox Trophy Tracker — PS5 Homebrew Entry Point

When launched by Hydroid alongside Roblox, this module:
  1. Starts the multi-signal trophy tracker in the foreground loop
  2. Detects session start/end via launcher.txt signals
  3. Periodically checks for newly unlocked trophies and fires popups

No external API is required — all detection is local.
"""

import os
import sys
import time
import json
from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data" / "games" / "Roblox"
STARTUP_LOG = DATA_DIR / "trophy_startup.log"

# ── Imports ───────────────────────────────────────────────────────────────────
sys.path.insert(0, str(APP_DIR))

try:
    from roblox_tracker import (
        main_loop, run_daemon, REGISTRY, load_state, load_unlocked,
        signal_session_start, signal_session_end,
    )
except ImportError as e:
    log_file = APP_DIR / "trophy_error.log"
    log_file.write_text(f"[{time.time()}] Import error: {e}\n")
    sys.exit(0)


def log(msg: str):
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    line = f"[{ts}] {msg}\n"
    print(line, end="", flush=True)
    try:
        STARTUP_LOG.write_text(line, mode="a")
    except Exception:
        pass


def write_pid():
    pid_file = DATA_DIR / "trophy_poller.pid"
    pid_file.write_text(str(os.getpid()))


def cleanup():
    pid_file = DATA_DIR / "trophy_poller.pid"
    if pid_file.exists():
        pid_file.unlink()


def run_tracker_daemon():
    """Foreground monitoring loop."""
    log("Roblox trophy tracker started")

    try:
        while True:
            # Every cycle: check for unlocks + update state
            from roblox_tracker import check_and_process_unlocks
            check_and_process_unlocks()
            time.sleep(5)
    except KeyboardInterrupt:
        log("Tracker stopped by user")
    finally:
        cleanup()


def main():
    log("=" * 50)
    log("Roblox Trophy Tracker v1.2.0 starting...")
    log(f"Registered trophies: {len(REGISTRY.all_ids)} base + 1 derived")

    write_pid()

    # Check existing state
    state = load_state()
    unlocked = load_unlocked()
    log(f"Playtime so far: {state.get('total_playtime_s', 0):.0f}s")
    log(f"Games visited:   {len(state.get('visited_places', []))}")
    log(f"Trophies unlocked: {len(unlocked)}/{len(REGISTRY.all_ids)}")

    run_tracker_daemon()


if __name__ == "__main__":
    main()
