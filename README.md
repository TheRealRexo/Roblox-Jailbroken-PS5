# Roblox-Jailbroken-PS5

Homebrew app for jailbroken PS5s that runs **Roblox** (Android) via the Hydroid Android runtime.

## About

This is a homebrew package that wraps the official Roblox APK to run on a modded PS5. The APK is not included — you must provide your own `roblox.apk` and place it in the `game/` folder.

## Features

- 🎮 Full Roblox experience on PS5
- 🖼️ Custom icon0.png and screenshots (pic0.dds, pic1.dds)
- 🎯 NativeActivity based engine (not Unity/cocos)

## Installation

1. Jailbreak your PS5 (firmware supported by the Hydroid runtime)
2. Copy this entire folder to your PS5 storage (via USB or web flash method)
3. Ensure `game/roblox.apk` is present
4. Launch the app from the home screen

## File Structure

```
PPSA26384/
├── app/
│   ├── eboot.bin          ← Hydroid Android runtime
│   ├── sce_module/libc.prx
│   ├── sce_sys/
│   │   ├── icon0.png      ← 512×512 home screen icon
│   │   ├── pic0.dds       ← Store screenshot 1
│   │   └── pic1.dds       ← Store screenshot 2
│   ├── param.json         ← PS5 app metadata (PPSA26384)
│   └── trophy/            ← Trophy definitions (placeholder)
├── game/
│   └── roblox.apk         ← Your Roblox APK here
├── single_game.txt        ← Package name matcher (com.roblox.client)
└── eboot.bin              ← Hydroid Android runtime loader
```

## Requirements

- Jailbroken PS5 (any firmware supported by the Hydroid runtime)
- Roblox APK (`roblox.apk`) — obtain from your own device or the Roblox website

## License

MIT License
