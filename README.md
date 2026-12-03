# Roblox-Jailbroken-PS5

Homebrew app for jailbroken PS5s that runs **Roblox** (Android) via the Hydroid Android runtime.

## About

This is a homebrew package that wraps the official Roblox APK to run on a modded PS5. The APK is not included — you must provide your own `roblox.apk` and place it in the `game/` folder.

## Features (v1.2.0)

- 🎮 Full Roblox experience on PS5
- 🏆 **9 trophies** (8 base + platinum) — local multi-signal achievement tracking built right in
- 🔍 **Automatic detection** — sessions, playtime, and game visits tracked without any setup
- 👤 **Smart triggers** — auto-unlocks progress-based trophies; social/UI trophies handled internally
- 🖼️ Custom icon0.png and screenshots (pic0.dds, pic1.dds)
- 🎯 NativeActivity based engine (not Unity/cocos)
- 📦 **Zero APK Modifications** — works with vanilla Roblox APK

## Installation

1. Jailbreak your PS5
2. Copy this entire folder to your PS5 storage (`/data/homebrew/`)
3. Launch the shadowmountplus payload to install the homebrew app
4. Put your own APK in `/data/homebrew/PPSA26384/game/roblox.apk`
5. Launch the app from the home screen
6. Play Roblox — trophies unlock automatically as you play

That's it. No login required, no extra setup, no scripts to run.

## File Structure

```
PPSA26384/
├── app/
│   ├── eboot.bin               ← Hydroid Android runtime
│   ├── sce_module/libc.prx
│   ├── sce_sys/
│   │   ├── icon0.png           ← 512×512 home screen icon
│   │   ├── pic0.dds            ← Store screenshot 1
│   │   └── pic1.dds            ← Store screenshot 2
│   ├── param.json              ← PS5 app metadata (PPSA26384, v1.2.0)
│   ├── trophy/                 ← Trophy definitions (9 entries)
│   ├── roblox_tracker.py       ← Multi-signal achievement tracker
│   └── roblox_launcher.py      ← Startup entry point (auto-runs on launch)
├── data/
│   └── games/Roblox/           ← Runtime data directory
│       ├── unlocked_trophies.json ← Already-unlocked IDs (mode 600)
│       ├── roblox_stats.json    ← Playtime, visited places, flags
│       └── trophy_poller.pid    ← Tracker process PID
├── game/
│   └── roblox.apk              ← Your Roblox APK here
├── single_game.txt             ← Package name matcher (com.roblox.client)
└── eboot.bin                   ← Hydroid Android runtime loader
```

## APK Compatibility

**This is the most common source of launch failures.** Hydroid requires a **single, unified APK** — it does not support split APKs or Play Store app bundles.

### ✅ What Works

| Requirement | Detail |
|---|---|
| **APK format** | Single `.apk` file (not split/apkset/bundle) |
| **Source** | Sideloaded from your Android device via `adb pull`, or downloaded as a full APK from a trusted mirror |
| **Architecture** | `arm64-v8a` only — do not use `armeabi-v7a` (32-bit) APKs |

### ❌ What Does Not Work

| Issue | Symptom | Fix |
|---|---|---|
| **Split APK / App Bundle** | `no game entry point in the APK libraries` | Download a single universal APK instead |
| **Wrong architecture** | Crash on launch / native library load failure | Use an `arm64-v8a` build |
| **Corrupt or incomplete APK** | Extraction succeeds but runtime fails | Re-download and verify file size |

### How to Get a Compatible APK

1. On your Android device (with USB debugging enabled):
   ```bash
   adb pull /data/app/com.roblox.client-*/base.apk ~/Downloads/roblox.apk
   ```
2. Verify it's a single file:
   ```bash
   file ~/Downloads/roblox.apk
   # Should say: Zip archive data, ...
   ```
3. Rename/copy to `game/roblox.apk` inside the package folder.

### Troubleshooting: "no game entry point in the APK libraries"

If you see this error in `android.log` (typically around line 459), follow these steps:

```
# Check android.log for the exact error
tail -n 20 /data/homebrew/PPSA26384/android.log
```

1. **Confirm it's a single APK** — run `unzip -l roblox.apk | head -5`. If you see `split-base`, `split-configs`, etc., it's a split bundle and will not work.
2. **Verify the APK isn't corrupt** — re-download from your device or a known-good source.
3. **Check that `roblox.apk` is in the right place** — it must be at `game/roblox.apk` relative to the package root.

---

## Requirements

- Jailbroken PS5 (any firmware supported by the Hydroid runtime)
- Roblox APK (`roblox.apk`) — obtain from your own device or the Roblox website

## How It Works

### Trophy Detection

The Roblox tracker runs automatically alongside the game via `roblox_launcher.py` → `roblox_tracker.py`:

| Trophy | Trigger |
|---|---|
| 🏅 Scout (Gold) | First active session detected |
| ⌛ Marathon (Bronze) | 3600s accumulated foreground playtime |
| 🗺️ Explorer (Gold) | Entered 5 distinct Roblox experiences |
| 🧭 Trailblazer (Silver) | Entered 15 distinct experiences |
| 📊 Pollster (Silver) | Rated 5 games *(detected internally)* |
| 👤 One Name, Many Faces (Bronze) | Changed avatar appearance *(detected internally)* |
| 🔗 Strength in Numbers (Bronze) | Followed a connection join *(detected internally)* |
| 👥 Four's Company (Bronze) | Played with 3+ connections *(detected internally)* |
| 🏆 Roblox Legend (Platinum) | Auto-derived when all 8 base trophies are earned |

All state persists across launches in `data/games/Roblox/roblox_stats.json` and `unlocked_trophies.json`. No trophy ever fires twice.

## License

GNU General Public License v3.0
