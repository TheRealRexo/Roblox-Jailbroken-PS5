# Roblox - Jailbroken PS5

Homebrew app for jailbroken PS5s that runs **Roblox** (Android) via the Hydroid Android runtime.

## About

This is a homebrew package that wraps the official Roblox APK to run on a modded PS5. The APK is not included — you must provide your own `roblox.apk` and place it in the `game/` folder.

## Requirements

- Jailbroken PS5 (any firmware supported by the Hydroid runtime)
- Roblox APK (`roblox.apk`) — obtain from your own device or the Roblox website

## Installation

1. Copy the entire folder to your PS5's storage (via USB or web flash)
2. Ensure `game/roblox.apk` is present
3. Launch the app from the home screen

## Features

- 🎮 Full Roblox experience on PS5
- 🖼️ Custom icon and screenshots

## File Structure

```
PPSA26384/
├── game/
│   └── roblox.apk         ← Your Roblox APK here
├── sce_sys/
│   ├── param.json         ← App metadata
│   ├── icon0.png          ← Home screen icon
│   └── trophy/            ← Trophy definitions (placeholder)
├── single_game.txt        ← Package name matcher (com.roblox.client)
└── eboot.bin              ← Hydroid Android runtime loader
```

## License

MIT
