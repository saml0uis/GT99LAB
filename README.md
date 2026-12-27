# GT99LAB

GT99LAB is a set of tools for creating custom content in Grand Tour #99 (GT99).
It includes a patcher for the .exe to expose car details for the AI tuning overhaul, as well as string injection for cleaner display of race conditions - as defined in the editor.

## Features

### Event Studio
- Create and share custom event packs.
- Set race rules, rewards and progression.
- Build AI grids with custom power, weight, tyre and tuning restrictions.
- Choose up to 16 cars on the grid.

### Hybrid Workshop (Experimental)
- Compare vehicle parts across GT1–GT4.
- Build hybrid cars using supported engine and component swaps.
- Import supported hybrid setups into a copy of your save.

## Installation

### Just playing event packs

- Download the GT99LAB-Player ZIP and extract it outside GT99.
- Close GT99 and back up your saves. Run GT99LAB Player.exe and select game.exe.
- Click Install once. This backs up the original executable and creates EVENTS beside it.
- Drop exported event pack JSON files into EVENTS.
- Start game.exe as usual. Open GT Mode → Leagues → Custom Events.

Add or remove JSON files between launches. GT99 checks them automatically when it starts. Skipped packs are listed in EVENTS/GT99LAB/status.txt. Restore puts the original game.exe back. If upgrading from RC6, use RC6 Restore first and re-export your editable packs.

### Making events or hybrids

- Extract the full GT99LAB ZIP outside GT99. It includes the same Player.
- Close GT99, back up your saves and run 1 - Setup GT99LAB.cmd. Select your GT99 folder once.
- After the catalogue is ready, press Enter or Y to install the included Player. Setup backs up game.exe and creates EVENTS. Choose N for authoring only.
- If RC7 Player is installed, Setup keeps it. Use RC6 Restore first for older RC6 installs.
- Launch Event Studio or Hybrid Workshop using their respective CMD files.
- In Event Studio, use Export pack JSON. Drop it into EVENTS next to game.exe and start GT99. The same file works for playing and editing. Import older editable JSON and export it again to include playback data.
- Prepare a playtest for a separate test career. This does not install the pack.

Python 3.14.4 comes bundled for the web apps. Player needs no Python or tuning cache.

## Requirements

- Windows 64-bit.
- A compatible GT99 0.9.3 installation.
- Player requires .NET Framework 4.8, a writable install, GT2 career content and matching pack sources.
- Allow 200 MiB free for installation and staging. Authoring and isolated playtests need extra space.

GT99LAB is an unofficial, experimental community tool. Keep backups of your saves. Game files are not included.