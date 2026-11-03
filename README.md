# Elden Ring to MapGenie (FMG) Sync Tool 🗡️🗺️

[![Release](https://img.shields.io/badge/Release-v2.0.0-gold.svg)](https://github.com/lphthuan/elden-ring-mapgenie-sync/releases)
[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A standalone, zero-dependency Python tool to parse PC Elden Ring save files (`ER0000.sl2`), automatically extract completed world progress, and generate standard JSON files ready for direct 1-click import into the **Free Map Genie (FMG)** Chrome extension.

---

## 🚀 What's New in v2.0.0

- 🎯 **Affine Spatial Coordinate Transformation ($R^2 > 0.999$)**:
  High-precision mathematical conversion between Elden Ring in-game world coordinates $(X, Z)$ and MapGenie $(\text{Lat}, \text{Lng})$ projection with sub-tile (~15m) accuracy.
- 💎 **Sector-Level ItemLot Resolution Engine**:
  Decodes active binary open-world pickup event flags (`10XXYYZZZZ`) across each $256\text{m} \times 256\text{m}$ sector tile. Accurately identifies every single field pickup, corpse loot, Golden Rune, Smithing Stone, and treasure chest in The Lands Between.
- 👋 **Gestures & Emotes Tracking**:
  Direct decoding of the 64-slot gesture array at `storageInventory + 8` to automatically mark all acquired gestures and emotes.
- 🗡️ **Equipped Gear & Infused Ashes of War**:
  Resolves currently equipped armaments, armor, talismans, and weapon-infused Ashes of War (`chr_asm2` & `gem_gaitem_handle` mapped through `SwordArtsParam.txt`).
- 🛒 **Merchant Locations & Purchased Stock**:
  Auto-detects active nomadic merchants and matches purchased recipes, cookbooks, pots, and keys.
- 📊 **Inverted Save-First Merge Breakdown**:
  Clear transparent reporting taking current save scan as the primary truth + explicit `+X từ file cũ` delta added per category.
- 🪲 **Teardrop Scarabs Tracking**:
  Full detection and marking of Crimson, Cerulean, Ash of War, and Somber/Smithing Stone scarabs.
- 🔍 **Composite Title & Multiplier Normalizer**:
  Intelligently handles stack prefixes/suffixes (`3x`, `x4`, `5 x`), equipment reinforcement tiers (`+8`, `+5`), and compound names (`/`, `&`, `,`), achieving instant match on 117+ previously skipped items.
- 📈 **Massive Location Detection Leap**:
  Auto-detected locations jump from ~1,020 to **2,530+ points** on The Lands Between (Map 413) and **342+ points** on Realm of Shadow DLC (Map 638).
- ⚡ **Ultra-Fast In-Memory Engine**:
  Precomputed BST event block hash sets parse over 50,000 flags in under 100ms.

---

## 🌟 Core Features

1. **Automatic Save Detection**:
   - Auto-locates your Steam save at `%APPDATA%/EldenRing/<SteamID>/ER0000.sl2`.
   - Supports manual drag-and-drop or custom save paths.
2. **Full 10 Character Slots**:
   - Inspect character names, levels, playtimes, and death counters.
3. **High-Accuracy Progress Tracking**:
   - **Sites of Grace**: 100% exact activation event flags (The Lands Between & DLC).
   - **Bosses & Invasions**: Overworld, night roaming, dungeon bosses, and NPC invaders tracked via defeat flags and unique drop correlation.
   - **Equipment & Spells**: Weapons, Armor sets, Talismans, Sorceries, Incantations, Cookbooks, and Ashes of War.
   - **Materials & Consumables**: Granular toggles for finite materials (Smithing stones, Grave gloveworts) and field pickups (Golden Runes, ammunition).
   - **Spatial Overworld Mapping**: Links dungeon entrances, Evergaols, and Imp Seal statues to interior clears.
4. **Smart Merge & Override Modes**:
   - **Additive Mode (Default)**: Preserves 100% of your previous manual exploration notes (custom pins, landmarks, farming spots) while unioning all newly discovered save points.
   - **Strict Override Mode**: Keeps manual exploration notes, but strictly reconciles unique points (Graces & Bosses) with your actual save state to purge false positives.
   - **Diff Log**: Live breakdown and comparison showing exactly what your save added and what was reconciled.
5. **Both Maps Supported**:
   - **The Lands Between** (Base Game - Map ID `413`)
   - **Realm of Shadow** (Shadow of the Erdtree DLC - Map ID `638`)

---

## 🚀 Quick Start

### Option 1: Web Interface (Recommended)
Double-click `Chay_Tool_Sync.bat` (or run `python elden_ring_fmg_sync.py --web`).  
Your browser will automatically open `http://127.0.0.1:8088`.

1. Click **Load Detected Save** (or drag-and-drop your `ER0000.sl2`).
2. Select your character profile and target map.
3. *(Optional)* Drag-and-drop your existing FMG backup JSON to merge manual marks.
4. Toggle desired categories (Graces, Bosses, ItemLots, Scarabs, Materials, etc.).
5. Click **Start Sync & Generate FMG File** ➔ Download the output JSON.

---

### Option 2: Command Line Interface (CLI)
```bash
# Sync character slot 0 for The Lands Between (Map 413):
python elden_ring_fmg_sync.py --slot 0 --map 413 --output fmg_sync_map413.json

# Sync character slot 0 for Shadow of the Erdtree DLC (Map 638):
python elden_ring_fmg_sync.py --slot 0 --map 638 --output fmg_sync_dlc.json

# Merge with existing FMG JSON export (Additive union):
python elden_ring_fmg_sync.py --slot 0 --map 413 --merge "old_fmg_backup.json" --merge-mode additive --output fmg_merged.json

# Merge with strict override for 100% verified unique items (Graces & Bosses):
python elden_ring_fmg_sync.py --slot 0 --map 413 --merge "old_fmg_backup.json" --merge-mode override --output fmg_override.json

# CLI options:
#   --no-itemlots       Disable Affine Transform sector-level ItemLot resolution
#   --no-scarabs        Disable Teardrop Scarab tracking
#   --no-materials      Disable crafting materials scanning
#   --no-consumables    Disable field consumables & golden runes scanning
#   --no-spatial        Disable spatial dungeon/evergaol proximity mapping
```

---

## 📥 How to Import into MapGenie

1. Open Google Chrome with the **Free Map Genie (FMG)** extension installed.
2. Click the **FMG extension icon** in your browser toolbar ➔ Open **Data Manager**.
3. Switch to the **Import** tab.
4. Drag-and-drop the generated JSON file into the Import area and confirm.
5. Reload the [MapGenie Elden Ring Map](https://mapgenie.io/elden-ring/maps/the-lands-between) — all your completed locations will now be marked on the map!

---

## ⚙️ Architecture & Technical Details

```
ER0000.sl2
   │
   ├──> EldenRingSave Parser
   │       ├── Profile Header & Slot Inventory (0x10 common + 0x10 key pools)
   │       └── Binary Search Tree (BST) Event Flag Decoder (~50k flags in 96ms)
   │
   └──> MapGenieSyncEngine (v2.0.0)
           ├── Affine Spatial Transform: (Lat, Lng) <---> Game Sector (tx, ty)
           ├── Sector ItemLot Engine: 10XXYYZZZZ flag resolution
           ├── Strict Unique & Composite Title Normalizer
           └── Additive / Override Merge Pipeline with Diff Diagnostics
```

---

## 📜 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
