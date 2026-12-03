#!/usr/bin/env python3
"""
Roblox Trophy Tracker — Multi-Signal Local Achievement Detector

Detects Roblox trophies by observing local game signals instead of an external API:
  - Scout (GOLD_001):        First active session detected
  - Marathon (BRONZE_001):   Accumulated 3600s (1 hour) of foreground playtime
  - Explorer (GOLD_002):     Entered 5 distinct games (place IDs)
  - Trailblazer (SILVER_001): Entered 15 distinct games
  - Pollster (SILVER_002):   Rated 5 games                [manual trigger]
  - One Name, Many Faces (BZ_002): Changed avatar look    [manual trigger]
  - Strength in Numbers (BZ_003): Followed a connection join [manual trigger]
  - Four's Company (BZ_004): Played with 3 connections   [manual trigger]
  - Roblox Legend (PLAT_001): Derived when all 8 base trophies unlocked

All state is persisted to data/games/Roblox/*.json so no trophy fires twice.
Manual trophies can also be triggered from the CLI:
  python3 roblox_tracker.py --unlock ROBLOX_BRONZE_002
"""

import json
import time
import os
import sys
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

# ── Paths ─────────────────────────────────────────────────────────────────────
APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data" / "games" / "Roblox"
TROPHY_CONF = APP_DIR / "sce_sys" / "trophy" / "trophy00.trp"
ICON_DIR = APP_DIR / "sce_sys" / "trophy" / "icons"

STATE_FILE = DATA_DIR / "roblox_stats.json"
UNLOCKED_FILE = DATA_DIR / "unlocked_trophies.json"
LAUNCHER_TXT = DATA_DIR / "launcher.txt"
PID_FILE = DATA_DIR / "trophy_poller.pid"

# ── Configuration ─────────────────────────────────────────────────────────────
MARATHON_SECONDS = 3600          # 1 hour for Marathon bronze
EXPLORER_THRESHOLD = 5          # distinct games for Explorer gold
TRAILBLAZER_THRESHOLD = 15      # distinct games for Trailblazer silver
POLL_INTERVAL = 5               # seconds between state checks
SESSION_DEBOUNCE = 10           # seconds before counting a new session


# ── Trophy Registry (loaded from trophyconf.xml) ──────────────────────────────
class TrophyRegistry:
    """Parse sce_sys/trophy/trophy00.trp and provide trophy metadata."""

    def __init__(self, conf_path: str = str(TROPHY_CONF)):
        self.trophies: dict[str, dict] = {}
        self._load(conf_path)

    def _load(self, path: str):
        tree = ET.parse(path)
        root = tree.getroot()
        for node in root.findall("trophy"):
            tid = node.findtext("trophyid", "").strip()
            if not tid:
                continue
            self.trophies[tid] = {
                "id": tid,
                "type": node.findtext("trophytype", "Bronze").strip(),
                "name": node.findtext("name", "").strip(),
                "detail": node.findtext("detail", "").strip(),
                "icon": node.findtext("icon", "").strip(),
                "hidden": node.findtext("hidden", "false").strip().lower() == "true",
                "progression": int(node.findtext("progression", "0").strip()),
                "progressionmax": int(node.findtext("progressionmax", "100").strip()),
            }

    def get(self, trophy_id: str) -> Optional[dict]:
        return self.trophies.get(trophy_id)

    @property
    def all_ids(self) -> list[str]:
        """Return all non-derived trophy IDs in order."""
        derived = {"ROBLOX_PLAT_001"}
        return [t["id"] for t in self.trophies.values() if t["id"] not in derived]

    @property
    def base_count(self) -> int:
        return len(self.all_ids)


REGISTRY = TrophyRegistry()


# ── State Persistence ─────────────────────────────────────────────────────────
def load_state() -> dict:
    if not STATE_FILE.exists():
        return _default_state()
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return _default_state()


def _default_state() -> dict:
    return {
        "total_playtime_s": 0,
        "session_start_ts": 0,
        "visited_places": [],       # deduplicated place IDs
        "ratings_given": 0,
        "avatar_changed": False,
        "connection_join": False,
        "multiplayer_3+": False,
        "last_session_end_ts": 0,
        "first_session_unlocked": False,
    }


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def load_unlocked() -> set[str]:
    if not UNLOCKED_FILE.exists():
        return set()
    try:
        return set(json.loads(UNLOCKED_FILE.read_text()))
    except Exception:
        return set()


def save_unlocked(ids: set[str]):
    UNLOCKED_FILE.write_text(json.dumps(sorted(ids), indent=2))


def get_pending() -> list[dict]:
    """Return a list of trophy info dicts that should trigger a popup now."""
    state = load_state()
    unlocked = load_unlocked()
    pending = []

    # Determine which base trophies are NOT yet unlocked
    for tid in REGISTRY.all_ids:
        if tid in unlocked:
            continue

        info = _check_trigger(tid, state)
        if info:
            pending.append(info)

    # Derive platinum
    if "ROBLOX_PLAT_001" not in unlocked:
        all_base_unlocked = all(t in unlocked for t in REGISTRY.all_ids)
        if all_base_unlocked:
            plat = REGISTRY.get("ROBLOX_PLAT_001")
            pending.append({
                "trophy_id": "ROBLOX_PLAT_001",
                "type": plat["type"],
                "name": plat["name"],
                "description": plat["detail"],
                "icon": str(ICON_DIR / plat["icon"]) if plat["icon"] else "",
                "derived": True,
            })

    return pending


def _check_trigger(tid: str, state: dict) -> Optional[dict]:
    """Check whether a specific trophy should unlock based on current state."""
    icon_dir_str = str(ICON_DIR)

    if tid == "ROBLOX_GOLD_001":  # Scout — first active session
        if not state.get("first_session_unlocked"):
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_BRONZE_001":  # Marathon — 3600s total playtime
        if state.get("total_playtime_s", 0) >= MARATHON_SECONDS:
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_GOLD_002":  # Explorer — 5 distinct games
        if len(state.get("visited_places", [])) >= EXPLORER_THRESHOLD:
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_SILVER_001":  # Trailblazer — 15 distinct games
        if len(state.get("visited_places", [])) >= TRAILBLAZER_THRESHOLD:
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_SILVER_002":  # Pollster — rated 5 games (manual)
        if state.get("ratings_given", 0) >= 5:
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_BRONZE_002":  # One Name, Many Faces (manual)
        if state.get("avatar_changed"):
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_BRONZE_003":  # Strength in Numbers (manual)
        if state.get("connection_join"):
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    elif tid == "ROBLOX_BRONZE_004":  # Four's Company (manual)
        if state.get("multiplayer_3plus"):
            t = REGISTRY.get(tid)
            return {
                "trophy_id": tid, "type": t["type"],
                "name": t["name"], "description": t["detail"],
                "icon": f"{icon_dir_str}/{t['icon']}" if t["icon"] else "",
            }

    return None


# ── Signal Detectors ───────────────────────────────────────────────────────────

def signal_game_entered(place_id: str = ""):
    """Call whenever a new Roblox game/session is entered."""
    state = load_state()
    if place_id and place_id not in state["visited_places"]:
        state["visited_places"].append(place_id)
        save_state(state)


def signal_session_start():
    """Called when Roblox process becomes foreground-active."""
    state = load_state()
    now = time.time()
    state["session_start_ts"] = now
    # Debounce: don't count a new session too soon after the last one ended
    elapsed_since_last = now - state.get("last_session_end_ts", 0)
    if elapsed_since_last < SESSION_DEBOUNCE and state.get("first_session_unlocked"):
        pass  # same session, don't reset
    else:
        state["first_session_unlocked"] = True
    save_state(state)


def signal_session_end():
    """Called when Roblox process goes background / exits."""
    state = load_state()
    now = time.time()
    if state.get("session_start_ts"):
        session_duration = now - state["session_start_ts"]
        state["total_playtime_s"] = state.get("total_playtime_s", 0) + session_duration
        state["last_session_end_ts"] = now
        state["session_start_ts"] = 0
        save_state(state)


def signal_manual(tid: str):
    """Unlock a manual-triggerable trophy immediately."""
    state = load_state()
    mapping = {
        "ROBLOX_SILVER_002": ("ratings_given", lambda s: s + 1),
        "ROBLOX_BRONZE_002": ("avatar_changed", lambda _: True),
        "ROBLOX_BRONZE_003": ("connection_join", lambda _: True),
        "ROBLOX_BRONZE_004": ("multiplayer_3plus", lambda _: True),
    }
    if tid in mapping:
        key, fn = mapping[tid]
        current = state.get(key, 0)
        if isinstance(fn(current), bool):
            state[key] = fn(current)
        else:
            state[key] = fn(current)
        save_state(state)
        print(f"[tracker] manual signal for {tid} → state updated")


# ── Popup Renderer (same pattern as Minecraft) ────────────────────────────────

_NOTIFY_TRIGGER = APP_DIR / ".notify_trigger.json"
_TROPHY_OVERLAY = APP_DIR / ".trophy_overlay.json"


def notify_trophy(info: dict):
    """Write the notification payload file that Hydroid reads to show the overlay."""
    payload = {
        "type": "trophy_unlock",
        "trophy_id": info["trophy_id"],
        "title": f"🏆 {info['type']} Trophy!",
        "message": info["name"],
        "detail": info["description"],
        "icon": info.get("icon", ""),
        "sound": "trophy",
    }
    _TROPHY_OVERLAY.write_text(json.dumps(payload, indent=2))
    _NOTIFY_TRIGGER.write_text(json.dumps(payload))
    print(f"[tracker] 🏆 TROPHY UNLOCKED: {info['name']} ({info['type']})")


def check_and_process_unlocks():
    """Poll for newly unlocked trophies and fire popups."""
    pending = get_pending()
    if not pending:
        return

    unlocked_set = load_unlocked()
    for info in pending:
        tid = info["trophy_id"]
        if tid not in unlocked_set:
            unlocked_set.add(tid)
            notify_trophy(info)

    save_unlocked(unlocked_set)


# ── PID & Lifecycle ────────────────────────────────────────────────────────────

def write_pid():
    PID_FILE.write_text(str(os.getpid()))


def cleanup():
    if PID_FILE.exists():
        PID_FILE.unlink()


# ── Main Loop ─────────────────────────────────────────────────────────────────

def main_loop():
    """Foreground loop — runs while Roblox is active, checks unlocks periodically."""
    write_pid()
    print("[tracker] Roblox trophy tracker started")

    try:
        while True:
            check_and_process_unlocks()
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("[tracker] stopped")
    finally:
        cleanup()


def run_daemon():
    """Background thread entry — launches main loop in a detached thread."""
    import threading
    t = threading.Thread(target=main_loop, daemon=True)
    t.start()
    return t


# ── CLI Interface ──────────────────────────────────────────────────────────────

def cli_main():
    parser = argparse.ArgumentParser(description="Roblox Trophy Tracker (PS5 Homebrew)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--unlock", metavar="TrophyID",
                       help="Manually unlock a trophy (e.g. ROBLOX_BRONZE_002)")
    group.add_argument("--enter-game", metavar="PLACE_ID",
                       help="Register a new game visit (also accepts optional placeId)")
    group.add_argument("--session-start", action="store_true",
                       help="Signal that a Roblox session has started")
    group.add_argument("--session-end", action="store_true",
                       help="Signal that a Roblox session has ended (adds playtime)")
    group.add_argument("--status", action="store_true",
                       help="Print current tracker state")
    group.add_argument("--check", action="store_true",
                       help="Run one unlock-check cycle (non-blocking)")
    args = parser.parse_args()

    if args.unlock:
        if args.unlock not in REGISTRY.all_ids:
            print(f"[tracker] Unknown trophy ID: {args.unlock}")
            print(f"Available: {', '.join(REGISTRY.all_ids)}")
            sys.exit(1)
        signal_manual(args.unlock)
        # Force immediate check
        unlocked_set = load_unlocked()
        if args.unlock not in unlocked_set:
            info = _check_trigger(args.unlock, load_state())
            if info:
                unlocked_set.add(args.unlock)
                notify_trophy(info)
                save_unlocked(unlocked_set)
                print(f"[tracker] ✅ Unlocked: {info['name']}")
            else:
                print(f"[tracker] ⚠ Trigger condition not met for {args.unlock}")
        else:
            print(f"[tracker] Already unlocked: {args.unlock}")

    elif args.enter_game:
        signal_game_entered(args.enter_game)
        print(f"[tracker] Game registered: {args.enter_game or '(anonymous)'}")

    elif args.session_start:
        signal_session_start()
        print("[tracker] Session started")

    elif args.session_end:
        signal_session_end()
        print("[tracker] Session ended — playtime recorded")

    elif args.status:
        state = load_state()
        unlocked = load_unlocked()
        print("\n═══ Roblox Trophy Tracker Status ═══")
        print(f"Total playtime:  {state.get('total_playtime_s', 0):.0f}s "
              f"({'✓' if state.get('total_playtime_s', 0) >= MARATHON_SECONDS else '✗'} {MARATHON_SECONDS}s needed)")
        print(f"Games visited:   {len(state.get('visited_places', []))} "
              f"({'✓' if len(state.get('visited_places', [])) >= EXPLORER_THRESHOLD else '✗'} {EXPLORER_THRESHOLD} for Explorer)")
        print(f"                 {len(state.get('visited_places', []))} "
              f"({'✓' if len(state.get('visited_places', [])) >= TRAILBLAZER_THRESHOLD else '✗'} {TRAILBLAZER_THRESHOLD} for Trailblazer)")
        print(f"Ratings given:   {state.get('ratings_given', 0)} "
              f"({'✓' if state.get('ratings_given', 0) >= 5 else '✗'} 5 needed)")
        print(f"Avatar changed:  {'Yes ✓' if state.get('avatar_changed') else 'No ✗'}")
        print(f"Connection join: {'Yes ✓' if state.get('connection_join') else 'No ✗'}")
        print(f"Multiplayer 3+:  {'Yes ✓' if state.get('multiplayer_3plus') else 'No ✗'}")
        print(f"\nUnlocked ({len(unlocked)}/{REGISTRY.base_count}):")
        for tid in REGISTRY.all_ids:
            mark = "✅" if tid in unlocked else "⬜"
            t = REGISTRY.get(tid)
            print(f"  {mark} {tid}: {t['name']}")
        # Platinum
        all_base = all(t in unlocked for t in REGISTRY.all_ids)
        print(f"  {'✅' if all_base else '⬜'} ROBLOX_PLAT_001: Roblox Legend "
              f"(all {REGISTRY.base_count} trophies)")
        print()

    elif args.check:
        pending = get_pending()
        if pending:
            unlocked_set = load_unlocked()
            for info in pending:
                if info["trophy_id"] not in unlocked_set:
                    unlocked_set.add(info["trophy_id"])
                    notify_trophy(info)
            save_unlocked(unlocked_set)
            print(f"[tracker] {len(pending)} new trophy(s) unlocked!")
        else:
            print("[tracker] No new trophies to unlock.")

    else:
        parser.print_help()


if __name__ == "__main__":
    # If called with CLI flags, handle them directly
    if len(sys.argv) > 1 and sys.argv[1].startswith("--"):
        cli_main()
    else:
        # Default: run the monitoring loop
        main_loop()
