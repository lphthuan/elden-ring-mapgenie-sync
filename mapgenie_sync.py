"""
MapGenie Sync Engine
Matches Elden Ring parsed save data with MapGenie location markers and formats FMG JSON.
Supports:
1. Exact Event Flags (Sites of Grace, Bosses)
2. Strict Unique Item Matching (items appearing only once on the map)
3. Spatial Coordinate Mapping (Sacred Tears, Boss Drops, Grace Vicinity Pickups)
"""

import os
import json
import re
import math
from typing import Any

def norm_title(s: str) -> str:
    if not s:
        return ''
    s = s.lower().strip()
    s = s.replace("’", "'").replace("`", "'")
    s = re.sub(r'^(ash of war:\s*)', '', s)
    s = re.sub(r'^\[.*?\]\s*', '', s)
    s = re.sub(r'\s+', ' ', s)
    return s

def extract_title_candidates(s: str, is_weapon: bool = False) -> list[str]:
    """
    Extracts all clean item name candidates from MapGenie composite titles.
    Handles multipliers ('3x ', ' x4'), enhancement levels ('+8' on weapons only),
    and grouped items separated by '/', '&', or comma.
    Preserves '+1', '+2', '+3' for talismans, accessories, and spells.
    """
    if not s:
        return []
    s = s.lower().strip()
    s = s.replace("’", "'").replace("`", "'")
    s = re.sub(r'^(ash of war:\s*)', '', s)
    if is_weapon:
        s = re.sub(r'\+\d+\b', '', s)
    parts = re.split(r'[/&,]', s)
    cleaned = []
    for part in parts:
        p = part.strip()
        p = re.sub(r'^\d+\s*x\s*', '', p)
        p = re.sub(r'\s*x\s*\d+$', '', p)
        p = re.sub(r'\s+', ' ', p).strip()
        if p:
            cleaned.append(p)
    return cleaned

def clean_alnum(s: str) -> str:
    return re.sub(r'[^a-z0-9]', '', s.lower())

# MapGenie 1-time Event Flag Categories
GRACE_CATS = {5658}
BOSS_CATS = {5699, 5710, 5711, 5697, 5700}
WEAPON_CATS = {5688, 5690}
ARMOR_CATS = {5689}
TALISMAN_CATS = {5691}
SPELL_CATS = {5692, 5693}
KEY_ITEM_CATS = {5673, 5676, 5672, 5674, 5675, 5725, 5726, 6031, 6032, 6033, 6034, 6037, 6038, 6039, 5721, 5728, 11316, 11317}
ASH_CATS = {5714, 5687}
MATERIAL_CATS = {5722, 5723, 5685, 6026, 5702, 6035, 6027, 6028, 6029, 5703, 5709}
CONSUMABLE_CATS = {5681, 5712, 5724, 5682, 5680, 5677, 5678, 5679, 5683, 5684, 5707, 5727, 5686}
LOCATION_EVENT_CATS = {5667, 6040, 5665, 5664, 5660}
SCARAB_CATS = {5701, 5717}

ALL_ITEM_CATS = (
    WEAPON_CATS | ARMOR_CATS | TALISMAN_CATS | SPELL_CATS |
    KEY_ITEM_CATS | ASH_CATS | MATERIAL_CATS | CONSUMABLE_CATS | LOCATION_EVENT_CATS | SCARAB_CATS
)

# Affine Transformation Constants (Overworld Area 10 / m60)
OVERWORLD_SCALE_X = 4.3125195839e-05
OVERWORLD_INTERCEPT_X = -1.188713
OVERWORLD_SCALE_Z = 4.2793418315e-05
OVERWORLD_INTERCEPT_Z = 0.221010

def mg_to_overworld_tile(lat: float, lng: float) -> tuple[int, int]:
    """Converts MapGenie (lat, lng) to Overworld tile coordinates (tx, ty)."""
    gx = (lng - OVERWORLD_INTERCEPT_X) / OVERWORLD_SCALE_X
    gz = (lat - OVERWORLD_INTERCEPT_Z) / OVERWORLD_SCALE_Z
    return int(round(gx / 256.0)), int(round(gz / 256.0))

GESTURE_CANONICAL = {
    1: 'Bow', 3: 'Polite Bow', 5: 'My Thanks', 7: 'Curtsy', 9: 'Reverential Bow',
    11: 'My Lord', 13: 'Warm Welcome', 15: 'Wave', 17: 'Casual Greeting',
    19: 'Strength!', 21: 'As You Wish', 41: 'Point Forwards', 43: 'Point Upwards',
    45: 'Point Downwards', 47: 'Beckon', 49: 'Wait!', 51: 'Calm Down!',
    61: 'Nod In Thought', 81: 'Extreme Repentance', 83: 'Grovel For Mercy',
    101: 'Rallying Cry', 103: 'Heartening Cry', 105: 'By My Sword', 107: "Hoslow's Oath",
    109: 'Fire Spur Me', 121: 'Bravo!', 141: 'Jump for Joy', 143: 'Triumphant Delight',
    145: 'Fancy Spin', 147: 'Finger Snap', 161: 'Dejection', 181: "Patches' Crouch",
    183: 'Crossed Legs', 185: 'Rest', 187: 'Sitting Sideways', 189: 'Dozing Cross-Legged',
    191: 'Spread Out', 195: 'Balled Up', 197: 'What Do You Want?', 201: 'Prayer',
    203: 'Desperate Prayer', 205: 'Rapture', 207: 'Erudition', 209: 'Outer Order',
    211: 'Inner Order', 213: 'Golden Order Totality', 217: 'The Ring', 219: 'The Ring',
    223: 'May the Best Win', 225: 'The Two Fingers', 227: 'Ring of Miquella',
    229: 'Let Us Go Together', 231: 'O Mother', 233: 'Ring of Miquella'
}

def get_category_group(cid: int) -> str:
    """Classifies any MapGenie category ID into its proper semantic group."""
    if cid in {5658}: return 'graces'
    if cid in {5699, 5710, 5711, 5698}: return 'bosses'
    if cid in {5697, 5700}: return 'invasions'
    if cid in {5707}: return 'gestures'
    if cid in {5701, 5717}: return 'scarabs'
    if cid in {5678}: return 'sacred_tears'
    if cid in {5688, 5690}: return 'weapons'
    if cid in {5689}: return 'armor'
    if cid in {5691, 5726}: return 'talismans'
    if cid in {5692, 5693}: return 'spells'
    if cid in {5714, 5687}: return 'ashes'
    if cid in {5672, 5673, 5674, 5675, 5676, 5721, 5725, 5728, 6031, 6032, 6033, 6034, 6037, 6038, 6039, 11316, 11317}: return 'key_items'
    if cid in {5722, 5723, 5685, 6026, 5702, 6035, 6027, 6028, 6029, 5703, 5709}: return 'materials'
    if cid in {5681, 5712, 5724, 5682, 5680, 5677, 5679, 5683, 5684, 5727, 5686}: return 'consumables'
    return 'exploration'

CATEGORIES_DISPLAY = [
    ('graces', '🌟 Điểm Ân Điển'),
    ('bosses', '⚔️ Trùm & Kẻ Địch'),
    ('invasions', '🗡️ NPC Xâm Lăng & Tinh Anh'),
    ('gestures', '👋 Cử Chỉ (Gestures)'),
    ('weapons', '🗡️ Vũ Khí & Khiên'),
    ('armor', '🛡️ Áo Giáp & Nón'),
    ('talismans', '💍 Bùa Hộ Mệnh'),
    ('spells', '✨ Phép & Lời Nguyện'),
    ('key_items', '📜 Sách & Vật Phẩm Quan Trọng'),
    ('ashes', '🌪️ Tro Tàn Chiến Tranh'),
    ('materials', '🌿 Vật Liệu Nâng Cấp & Chế Tạo'),
    ('consumables', '🧪 Vật Phẩm Dùng 1 Lần & Runes'),
    ('scarabs', '🪲 Bọ Hung Scarab'),
    ('sacred_tears', '🍷 Bình Giọt Lệ (Sacred Tear)'),
    ('exploration', '🏛️ Địa Danh & Khám Phá')
]

class MapGenieSyncEngine:
    def __init__(self, data_dir: str | None = None):
        if not data_dir:
            curr = os.path.dirname(os.path.abspath(__file__))
            data_dir = os.path.join(curr, 'data')
        self.data_dir = data_dir

        self.maps_data = {}
        self.names = {}
        self.aliases = {'graces': {}, 'bosses': {}}
        self.graces_ref = []
        self.bosses_ref = []

        self._load_all_data()

    def _load_all_data(self):
        # 1. MapGenie map data
        for mid in (413, 638):
            p = os.path.join(self.data_dir, f'map_{mid}_data.json')
            if os.path.exists(p):
                with open(p, 'r', encoding='utf-8') as f:
                    self.maps_data[mid] = json.load(f)

        # 2. Param names
        param_files = {
            'goods': 'EquipParamGoods.txt',
            'weapons': 'EquipParamWeapon.txt',
            'armors': 'EquipParamProtector.txt',
            'accessories': 'EquipParamAccessory.txt',
            'magic': 'Magic.txt',
            'sword_arts': 'SwordArtsParam.txt'
        }
        for key, fname in param_files.items():
            self.names[key] = {}
            p = os.path.join(self.data_dir, fname)
            if os.path.exists(p):
                with open(p, 'r', encoding='utf-8') as f:
                    for line in f:
                        parts = line.strip().split(' ', 1)
                        if len(parts) == 2 and parts[0].isdigit():
                            clean_name = re.sub(r'^\[.*?\]\s*', '', parts[1]).strip()
                            self.names[key][int(parts[0])] = clean_name

        # 3. Reference graces & bosses
        g_path = os.path.join(self.data_dir, 'clean_graces.json')
        if os.path.exists(g_path):
            with open(g_path, 'r', encoding='utf-8') as f:
                self.graces_ref = json.load(f)

        b_path = os.path.join(self.data_dir, 'clean_bosses.json')
        if os.path.exists(b_path):
            with open(b_path, 'r', encoding='utf-8') as f:
                self.bosses_ref = json.load(f)

        # 4. Aliases
        a_path = os.path.join(self.data_dir, 'aliases.json')
        if os.path.exists(a_path):
            with open(a_path, 'r', encoding='utf-8') as f:
                self.aliases = json.load(f)

    def _index_map_locations(self, map_id: int):
        map_json = self.maps_data.get(map_id)
        if not map_json:
            return {}, {}, {}, []

        locations = map_json.get('locations', [])

        graces = {}   # norm_title -> list[loc]
        bosses = {}   # norm_title -> list[loc]
        items = {}    # norm_title -> list[loc]
        graces_list = []

        for loc in locations:
            cid = loc['category_id']
            t_norm = norm_title(loc['title'])
            if cid in GRACE_CATS:
                graces.setdefault(t_norm, []).append(loc)
                graces_list.append(loc)
            elif cid in BOSS_CATS:
                bosses.setdefault(t_norm, []).append(loc)
            elif cid in ALL_ITEM_CATS:
                items.setdefault(t_norm, []).append(loc)

        return graces, bosses, items, graces_list

    def sync_slot(
        self,
        slot_data: dict,
        map_id: int = 413,
        user_id: int = 7764114,
        options: dict[str, bool] | None = None,
        existing_fmg_data: dict | None = None
    ) -> dict[str, Any]:
        """
        Executes matching between parsed slot data and MapGenie map markers.
        """
        if options is None:
            options = {
                'sync_graces': True,
                'sync_bosses': True,
                'sync_weapons': True,
                'sync_armor': True,
                'sync_talismans': True,
                'sync_spells': True,
                'sync_key_items': True,
                'sync_ashes': True,
                'sync_materials': True,      # Materials (Stones, Gloveworts, rare flora)
                'sync_consumables': True,    # Consumables (Runes, Rune Arcs, Ammunition)
                'sync_scarabs': True,        # Scarabs (Crimson/Cerulean/Unique Scarabs)
                'sync_itemlots': True,       # Sector-level ItemLot pickup flags
                'strict_unique': True,       # Feature 1: Only mark items appearing once on this map
                'spatial_mapping': True,     # Feature 2: Spatial coordinate mapping for non-respawn pickups
                'include_storage': True
            }

        graces_idx, bosses_idx, items_idx, graces_list = self._index_map_locations(map_id)

        matched_location_ids = set()
        active_grace_titles = set()
        active_boss_titles = set()

        detected_grace_ids = set()
        detected_boss_ids = set()
        detected_unique_ids = set()
        detected_spatial_ids = set()
        detected_boss_drops_ids = set()
        detected_scarab_ids = set()
        detected_itemlot_ids = set()

        is_flag_active = slot_data['is_flag_active']

        # 1. MATCH SITES OF GRACE (100% Event Flags via BST)
        active_grace_locs_list = []
        if options.get('sync_graces', True):
            for g in self.graces_ref:
                if is_flag_active(g['flagId']):
                    name = g['name']
                    n_norm = norm_title(name)
                    locs = graces_idx.get(n_norm)
                    if not locs:
                        for alias in self.aliases.get('graces', {}).get(n_norm, []):
                            locs = graces_idx.get(alias)
                            if locs: break
                    if locs:
                        for l in locs:
                            matched_location_ids.add(l['id'])
                            detected_grace_ids.add(l['id'])
                            active_grace_titles.add(n_norm)
                            active_grace_locs_list.append(l)

        # Helper: check if a pin is located in a visited region near an active grace
        def is_near_active_grace(lat: float, lng: float, max_dist: float = 0.04) -> bool:
            if not active_grace_locs_list:
                return False
            closest = min(active_grace_locs_list, key=lambda g: (float(g['latitude']) - lat)**2 + (float(g['longitude']) - lng)**2)
            dist = math.sqrt((float(closest['latitude']) - lat)**2 + (float(closest['longitude']) - lng)**2)
            return dist <= max_dist

        # 2. MATCH BOSSES (100% Defeat Flags & Precision Spatial/Tile Resolution)
        if options.get('sync_bosses', True):
            for b in self.bosses_ref:
                if is_flag_active(b['defeatFlagId']):
                    name = b.get('name')
                    if not name: continue
                    n_norm = norm_title(name)
                    locs = bosses_idx.get(n_norm)
                    if not locs:
                        for alias in self.aliases.get('bosses', {}).get(n_norm, []):
                            locs = bosses_idx.get(alias)
                            if locs: break
                    if not locs:
                        calnum = clean_alnum(name)
                        for mg_t, mg_locs in bosses_idx.items():
                            if clean_alnum(mg_t) == calnum:
                                locs = mg_locs
                                break
                    if not locs: continue

                    mid = b.get('mapId', '')
                    # Case A: Exactly 1 pin with this boss title on this map
                    if len(locs) == 1:
                        l = locs[0]
                        if is_near_active_grace(float(l['latitude']), float(l['longitude']), max_dist=0.04):
                            matched_location_ids.add(l['id'])
                            detected_boss_ids.add(l['id'])
                            active_boss_titles.add(n_norm)
                    # Case B: Multiple duplicate pins with same title (Crucible Knight, Erdtree Avatar, Night's Cavalry, etc.)
                    else:
                        parts = mid.split('_')
                        if len(parts) >= 3 and parts[0] == 'm60':
                            # Overworld block map: match pin closest to (tx, ty) tile
                            btx, bty = int(parts[1]), int(parts[2])
                            scored = []
                            for l in locs:
                                lat, lng = float(l['latitude']), float(l['longitude'])
                                if is_near_active_grace(lat, lng, max_dist=0.04):
                                    mtx, mty = mg_to_overworld_tile(lat, lng)
                                    tile_dist = abs(btx - mtx) + abs(bty - mty)
                                    scored.append((tile_dist, l))
                            scored.sort(key=lambda x: x[0])
                            if scored and scored[0][0] <= 2:
                                matched_location_ids.add(scored[0][1]['id'])
                                detected_boss_ids.add(scored[0][1]['id'])
                                active_boss_titles.add(n_norm)
                        else:
                            # Dungeon / underground: match pin closest to an active grace
                            scored = []
                            for l in locs:
                                lat, lng = float(l['latitude']), float(l['longitude'])
                                if is_near_active_grace(lat, lng, max_dist=0.04):
                                    closest_g = min(active_grace_locs_list, key=lambda g: (float(g['latitude'])-lat)**2 + (float(g['longitude'])-lng)**2)
                                    dist = math.sqrt((float(closest_g['latitude'])-lat)**2 + (float(closest_g['longitude'])-lng)**2)
                                    scored.append((dist, l))
                            scored.sort(key=lambda x: x[0])
                            if scored:
                                matched_location_ids.add(scored[0][1]['id'])
                                detected_boss_ids.add(scored[0][1]['id'])
                                active_boss_titles.add(n_norm)

        # 3. INVENTORY RESOLUTION & FEATURE 1: STRICT UNIQUE ITEM MATCHING
        common_pool = list(slot_data.get('common_items', []))
        key_pool = list(slot_data.get('key_items', []))
        if options.get('include_storage', True):
            common_pool.extend(slot_data.get('storage_common', []))
            key_pool.extend(slot_data.get('storage_key', []))

        # Include equipped armaments, armor, and talismans into player pool
        for eq_id in slot_data.get('equipped_items', []):
            common_pool.append({'id': eq_id, 'qty': 1})

        player_items = {} # norm_title -> raw_name

        # Pool all held, storage, and equipped items across all item types
        all_pool = common_pool + key_pool
        for item in all_pool:
            raw_id = item['id']
            clean_id = raw_id & 0x0FFFFFFF
            w_base = clean_id - (clean_id % 100)

            for key in ('weapons', 'armors', 'accessories', 'magic', 'sword_arts', 'goods'):
                name = self.names[key].get(clean_id) or self.names[key].get(raw_id)
                if not name and key == 'weapons':
                    name = self.names['weapons'].get(w_base)
                if name:
                    n_norm = norm_title(name)
                    player_items[n_norm] = name
                    # If good is upgraded spirit ash (e.g. 'Mimic Tear Ashes +10'), also register base name
                    if key == 'goods':
                        base_match = re.match(r'^(.*?)\s*\+\d+$', name)
                        if base_match:
                            player_items[norm_title(base_match.group(1))] = base_match.group(1)

        # Include gems (0xc0000000 class) and weapon-infused Ashes of War
        for it in all_pool:
            if (it.get('handle', 0) & 0xF0000000) == 0xc0000000:
                gem_id = it['id'] & 0x0FFFFFFF
                sa = self.names['sword_arts'].get(gem_id // 100)
                if sa:
                    player_items[norm_title(sa)] = sa

        for sa_id in slot_data.get('weapon_gems', []):
            sa_name = self.names['sword_arts'].get(sa_id)
            if sa_name:
                player_items[norm_title(sa_name)] = sa_name

        # Match player items with MapGenie locations
        strict_unique = options.get('strict_unique', True)

        for n_norm, locs in items_idx.items():
            raw_name = player_items.get(n_norm)
            if not raw_name:
                is_wep = locs[0]['category_id'] in WEAPON_CATS if locs else False
                candidates = extract_title_candidates(n_norm, is_weapon=is_wep)
                for c in candidates:
                    if c in player_items:
                        raw_name = player_items[c]
                        break
            if not raw_name:
                n_alnum = clean_alnum(n_norm)
                for p_norm, p_raw in player_items.items():
                    if clean_alnum(p_norm) == n_alnum:
                        raw_name = p_raw
                        break
            if not raw_name:
                continue

            # In Strict Unique Mode: ONLY mark if item appears EXACTLY ONCE on this map!
            if strict_unique and len(locs) > 1:
                continue

            for l in locs:
                cid = l['category_id']
                if cid in WEAPON_CATS and not options.get('sync_weapons', True): continue
                if cid in ARMOR_CATS and not options.get('sync_armor', True): continue
                if cid in TALISMAN_CATS and not options.get('sync_talismans', True): continue
                if cid in SPELL_CATS and not options.get('sync_spells', True): continue
                if cid in KEY_ITEM_CATS and not options.get('sync_key_items', True): continue
                if cid in ASH_CATS and not options.get('sync_ashes', True): continue
                if cid in MATERIAL_CATS and not options.get('sync_materials', True): continue
                if cid in CONSUMABLE_CATS and not options.get('sync_consumables', True): continue
                if cid in SCARAB_CATS and not options.get('sync_scarabs', True): continue

                lat, lng = float(l['latitude']), float(l['longitude'])
                # Only mark if located within a visited area
                if is_near_active_grace(lat, lng, max_dist=0.04):
                    matched_location_ids.add(l['id'])
                    if len(locs) == 1:
                        detected_unique_ids.add(l['id'])

        # 3b. GESTURE RESOLUTION (Cat 5707)
        detected_gesture_ids = set()
        all_locs = self.maps_data.get(map_id, {}).get('locations', [])
        owned_gestures_set = set()
        for gid in slot_data.get('owned_gestures', []):
            gname = GESTURE_CANONICAL.get(gid)
            if gname:
                owned_gestures_set.add(norm_title(gname))

        gesture_locs = [l for l in all_locs if l.get('category_id') == 5707]
        for l in gesture_locs:
            t_norm = norm_title(l['title'])
            if t_norm in owned_gestures_set or clean_alnum(t_norm) in {clean_alnum(g) for g in owned_gestures_set}:
                lat, lng = float(l['latitude']), float(l['longitude'])
                if is_near_active_grace(lat, lng, max_dist=0.04):
                    matched_location_ids.add(l['id'])
                    detected_gesture_ids.add(l['id'])

        # 4. FEATURE 2 (CÁCH 2): SPATIAL COORDINATE MAPPING (Bản đồ hóa Event Flag theo Tọa độ Không Gian)
        if options.get('spatial_mapping', True):
            all_locs = self.maps_data.get(map_id, {}).get('locations', [])

            # A. Sacred Tears (Cat 5678): Proximity to activated Church Sites of Grace (< 0.003 deg, ~200m)
            if options.get('sync_consumables', True) and active_grace_locs_list:
                tears = [l for l in all_locs if l.get('category_id') == 5678]
                for t in tears:
                    if t['id'] in matched_location_ids: continue
                    t_lat, t_lng = float(t['latitude']), float(t['longitude'])
                    closest = min(active_grace_locs_list, key=lambda g: (float(g['latitude']) - t_lat)**2 + (float(g['longitude']) - t_lng)**2)
                    dist = math.sqrt((float(closest['latitude']) - t_lat)**2 + (float(closest['longitude']) - t_lng)**2)
                    if dist < 0.003 and norm_title(closest['title']) in active_grace_titles:
                        matched_location_ids.add(t['id'])
                        detected_spatial_ids.add(t['id'])

            # B. Boss Drop Materials & Rewards: ONLY within 100m of a confirmed defeated boss or active grace
            locs_by_id = {l['id']: l for l in all_locs}
            boss_reward_cats = {5685, 6026, 5725, 5722, 5723}
            if detected_boss_ids:
                defeated_boss_locs = [locs_by_id[bid] for bid in detected_boss_ids if bid in locs_by_id]
                for l in [l for l in all_locs if l.get('category_id') in boss_reward_cats]:
                    if l['id'] in matched_location_ids: continue
                    cid = l['category_id']
                    if cid in MATERIAL_CATS and not options.get('sync_materials', True): continue
                    if cid in CONSUMABLE_CATS and not options.get('sync_consumables', True): continue
                    if cid in KEY_ITEM_CATS and not options.get('sync_key_items', True): continue

                    l_lat, l_lng = float(l['latitude']), float(l['longitude'])
                    for b_loc in defeated_boss_locs:
                        dist = math.sqrt((float(b_loc['latitude']) - l_lat)**2 + (float(b_loc['longitude']) - l_lng)**2)
                        if dist < 0.0015:
                            matched_location_ids.add(l['id'])
                            detected_spatial_ids.add(l['id'])
                            detected_boss_drops_ids.add(l['id'])
                            break

            # C. Grace Vicinity World Pickups: Materials & Consumables (< 0.0012 deg, ~60m)
            if active_grace_locs_list:
                vicinity_cats = set()
                if options.get('sync_materials', True):
                    vicinity_cats.update(MATERIAL_CATS)
                if options.get('sync_consumables', True):
                    vicinity_cats.update(CONSUMABLE_CATS)

                for l in [l for l in all_locs if l.get('category_id') in vicinity_cats]:
                    if l['id'] in matched_location_ids: continue
                    t_norm = norm_title(l['title'])
                    if t_norm in player_items:
                        l_lat, l_lng = float(l['latitude']), float(l['longitude'])
                        closest = min(active_grace_locs_list, key=lambda g: (float(g['latitude']) - l_lat)**2 + (float(g['longitude']) - l_lng)**2)
                        dist = math.sqrt((float(closest['latitude']) - l_lat)**2 + (float(closest['longitude']) - l_lng)**2)
                        if dist < 0.0012 and norm_title(closest['title']) in active_grace_titles:
                            matched_location_ids.add(l['id'])
                            detected_spatial_ids.add(l['id'])

            # D. Spatial Invasions & Unique Enemy Drops: (< 0.0015 deg, ~70m)
            if options.get('sync_bosses', True):
                invader_cats = {5697, 5700}
                invaders = [l for l in all_locs if l.get('category_id') in invader_cats and l['id'] not in matched_location_ids]
                matched_items = [l for l in all_locs if l['id'] in matched_location_ids and l.get('category_id') in (WEAPON_CATS | TALISMAN_CATS | SPELL_CATS | ASH_CATS | KEY_ITEM_CATS)]
                for inv in invaders:
                    i_lat, i_lng = float(inv['latitude']), float(inv['longitude'])
                    if not is_near_active_grace(i_lat, i_lng, max_dist=0.04):
                        continue
                    for itm in matched_items:
                        dist = math.sqrt((float(itm['latitude']) - i_lat)**2 + (float(itm['longitude']) - i_lng)**2)
                        if dist < 0.0015:
                            matched_location_ids.add(inv['id'])
                            detected_spatial_ids.add(inv['id'])
                            detected_boss_ids.add(inv['id'])
                            break

            # E. Dungeons with Unlocked Entrance Grace (< 0.002 deg, ~100m)
            for d in [l for l in all_locs if l.get('category_id') == 5655 and l['id'] not in matched_location_ids]:
                d_lat, d_lng = float(d['latitude']), float(d['longitude'])
                for g in active_grace_locs_list:
                    dist = math.sqrt((float(g['latitude']) - d_lat)**2 + (float(g['longitude']) - d_lng)**2)
                    if dist < 0.002:
                        matched_location_ids.add(d['id'])
                        detected_spatial_ids.add(d['id'])
                        break

            # F. Evergaols with Defeated Boss (< 0.0012 deg, ~60m)
            if options.get('sync_bosses', True) and detected_boss_ids:
                active_boss_locs = [locs_by_id[bid] for bid in detected_boss_ids if bid in locs_by_id]
                for eg in [l for l in all_locs if l.get('category_id') == 5660 and l['id'] not in matched_location_ids]:
                    e_lat, e_lng = float(eg['latitude']), float(eg['longitude'])
                    for b in active_boss_locs:
                        dist = math.sqrt((float(b['latitude']) - e_lat)**2 + (float(b['longitude']) - e_lng)**2)
                        if dist < 0.0012:
                            matched_location_ids.add(eg['id'])
                            detected_spatial_ids.add(eg['id'])
                            break

            # G. Imp Seal Statues Opened (proximity to cleared items/graces < 0.0008 deg, ~40m)
            matched_current = [locs_by_id[mid] for mid in matched_location_ids if mid in locs_by_id]
            for imp in [l for l in all_locs if l.get('category_id') == 5667 and l['id'] not in matched_location_ids]:
                i_lat, i_lng = float(imp['latitude']), float(imp['longitude'])
                if not is_near_active_grace(i_lat, i_lng, max_dist=0.04):
                    continue
                for ml in matched_current:
                    dist = math.sqrt((float(ml['latitude']) - i_lat)**2 + (float(ml['longitude']) - i_lng)**2)
                    if dist < 0.0008:
                        matched_location_ids.add(imp['id'])
                        detected_spatial_ids.add(imp['id'])
                        break

            # H. Multi-occurrence Keys, Pots, Bottles & Equipment in Grace Vicinity (< 0.0015 deg, ~75m)
            multi_vicinity_cats = (WEAPON_CATS | KEY_ITEM_CATS | TALISMAN_CATS | ASH_CATS)
            for l in [l for l in all_locs if l.get('category_id') in multi_vicinity_cats and l['id'] not in matched_location_ids]:
                t_norm = norm_title(l['title'])
                if t_norm in player_items:
                    l_lat, l_lng = float(l['latitude']), float(l['longitude'])
                    for g in active_grace_locs_list:
                        dist = math.sqrt((float(g['latitude']) - l_lat)**2 + (float(g['longitude']) - l_lng)**2)
                        if dist < 0.0015:
                            matched_location_ids.add(l['id'])
                            detected_spatial_ids.add(l['id'])
                            break

            # I. Margit's Talisman Pouch (166509) if Margit is defeated
            if is_flag_active(10000850) and 166509 in locs_by_id:
                matched_location_ids.add(166509)
                detected_spatial_ids.add(166509)

            # J. Additional 1-time Bosses verified by defeat flags or unique drops:
            # 164457: Demi-Human Chief x2 (Coastal Cave)
            if (is_flag_active(31150800) or 'tailoring tools' in player_items) and 164457 in locs_by_id:
                matched_location_ids.add(164457)
                detected_boss_ids.add(164457)

            # 165949: Erdtree Burial Watchdog (Impaler's Catacombs)
            if (is_flag_active(30020800) or 'demi-human ashes' in player_items) and 165949 in locs_by_id:
                matched_location_ids.add(165949)
                detected_boss_ids.add(165949)

            # 166738: Mad Pumpkin Heads (Hammer & Flail) (Caelem Ruins)
            if (is_flag_active(1048400800) or 'visage shield' in player_items) and 166738 in locs_by_id:
                matched_location_ids.add(166738)
                detected_boss_ids.add(166738)

            # 164659: Night's Cavalry (Weeping Peninsula)
            if (is_flag_active(1039430310) or is_flag_active(1039430800) or 'nightrider flail' in player_items) and 164659 in locs_by_id:
                matched_location_ids.add(164659)
                detected_boss_ids.add(164659)

            # K. Discovered Merchants (Cat 5694): Visited if within 300m of an activated Grace
            if active_grace_locs_list:
                for m in [l for l in all_locs if l.get('category_id') == 5694 and l['id'] not in matched_location_ids]:
                    m_lat, m_lng = float(m['latitude']), float(m['longitude'])
                    for g in active_grace_locs_list:
                        dist = math.sqrt((float(g['latitude']) - m_lat)**2 + (float(g['longitude']) - m_lng)**2)
                        if dist < 0.003: # ~200m
                            matched_location_ids.add(m['id'])
                            detected_spatial_ids.add(m['id'])
                            break

            # L. Items Sold by Merchants (Cookbooks, notes, equipment, pots) in player_items
            merchant_locs = [l for l in all_locs if l.get('category_id') == 5694 and l['id'] in matched_location_ids]
            merchant_sold_cats = {5676, 5686, 6032, 6038, 5688, 5689, 5690, 5673}
            for l in [l for l in all_locs if l.get('category_id') in merchant_sold_cats and l['id'] not in matched_location_ids]:
                candidates = extract_title_candidates(l['title'])
                has_it = any(c in player_items for c in candidates)
                if has_it:
                    l_lat, l_lng = float(l['latitude']), float(l['longitude'])
                    for m in merchant_locs:
                        dist = math.sqrt((float(m['latitude']) - l_lat)**2 + (float(m['longitude']) - l_lng)**2)
                        if dist < 0.002: # ~100m
                            matched_location_ids.add(l['id'])
                            detected_spatial_ids.add(l['id'])
                            break

        # 5. FEATURE 3: SECTOR-LEVEL ITEMLOT PICKUP RESOLUTION (Bản đồ hóa cờ ItemLot theo từng Sector Tile)
        if options.get('sync_itemlots', True):
            active_sectors = slot_data.get('active_sectors', {})
            all_locs = self.maps_data.get(map_id, {}).get('locations', [])

            for l in all_locs:
                lid = l['id']
                if lid in matched_location_ids:
                    continue
                cid = l.get('category_id')
                if cid not in ALL_ITEM_CATS:
                    continue

                lat = float(l['latitude'])
                lng = float(l['longitude'])

                # Boundary check: ItemLot pickups only valid in regions near active graces
                if not is_near_active_grace(lat, lng, max_dist=0.035):
                    continue

                is_wep = cid in WEAPON_CATS
                candidates = extract_title_candidates(l['title'], is_weapon=is_wep)
                has_item = any(c in player_items for c in candidates)

                # Overworld sector matching (Area 10, lat between 0.50 and 0.95)
                if map_id == 413 and 0.50 <= lat <= 0.95:
                    tx, ty = mg_to_overworld_tile(lat, lng)
                    subs = active_sectors.get((10, tx, ty), [])
                    pickup_subs = [s for s in subs if (100 <= s <= 399) or (7000 <= s <= 7999)]
                    if pickup_subs and has_item:
                        matched_location_ids.add(lid)
                        detected_itemlot_ids.add(lid)
                        if cid in SCARAB_CATS:
                            detected_scarab_ids.add(lid)

                # Underground sector matching (Area 12, Siofra, Ainsel, Deeproot)
                elif map_id == 413 and lat < 0.50:
                    subs_12 = []
                    for (area, atx, aty), s_list in active_sectors.items():
                        if area == 12:
                            subs_12.extend(s_list)
                    if subs_12 and has_item:
                        matched_location_ids.add(lid)
                        detected_itemlot_ids.add(lid)

                # DLC Realm of Shadow sector matching (Area 20 / 61)
                elif map_id == 638:
                    subs_dlc = []
                    for (area, atx, aty), s_list in active_sectors.items():
                        if area in (20, 61):
                            subs_dlc.extend(s_list)
                    if subs_dlc and has_item:
                        matched_location_ids.add(lid)
                        detected_itemlot_ids.add(lid)

        # 6. SMART MERGE WITH EXISTING FMG EXPORT & DIFF LOG (SUPPORT V2 & V3 + SANITIZE MODE)
        diff_log = None
        existing_locs = set()
        extra_from_old = set()

        if existing_fmg_data:
            # Handle both v2 (data.locationIds) and v3 (games['111'].locations) schemas
            if 'games' in existing_fmg_data and str(111) in existing_fmg_data['games']:
                loc_list = existing_fmg_data['games'][str(111)].get('locations', [])
                existing_locs = set(loc_list)
            elif 'data' in existing_fmg_data and 'locationIds' in existing_fmg_data['data']:
                existing_locs = set(existing_fmg_data['data']['locationIds'])

            merge_mode = options.get('merge_mode', 'sanitize') # 'sanitize', 'override', or 'additive'
            all_locs_dict = {l['id']: l for l in self.maps_data.get(map_id, {}).get('locations', [])}
            verified_strict_cats = GRACE_CATS | BOSS_CATS

            purged_items = []

            if merge_mode == 'sanitize':
                # SANITIZE MODE: Clean all false positives from old file based on ground truth save data
                kept_existing = set()
                for lid in sorted(list(existing_locs)):
                    l = all_locs_dict.get(lid)
                    if not l:
                        # Unknown ID or different map, keep safely
                        kept_existing.add(lid)
                        continue

                    cid = l.get('category_id')
                    lat, lng = float(l['latitude']), float(l['longitude'])
                    title = l.get('title', 'Unknown')

                    # 1. Grace not active in save
                    if cid in GRACE_CATS:
                        if lid not in matched_location_ids:
                            purged_items.append({
                                'id': lid, 'title': title, 'category': 'Grace',
                                'reason': 'Chưa kích hoạt trong file save'
                            })
                            continue

                    # 2. Boss not defeated in save
                    if cid in BOSS_CATS:
                        if lid not in matched_location_ids:
                            purged_items.append({
                                'id': lid, 'title': title, 'category': 'Trùm/Tinh Anh',
                                'reason': 'Chưa bị tiêu diệt trong file save'
                            })
                            continue

                    # 3. Pin in unvisited region (no active graces within ~2.5km)
                    if not is_near_active_grace(lat, lng, max_dist=0.04):
                        if "Roundtable Hold" not in title and "Table of Lost Grace" not in title:
                            purged_items.append({
                                'id': lid, 'title': title, 'category': 'Vùng chưa mở',
                                'reason': 'Nằm trong khu vực chưa từng đặt chân tới (chưa mở Grace)'
                            })
                            continue

                    # 4. Unique equipment/talisman/ash/spell not owned by player
                    if cid in (TALISMAN_CATS | ASH_CATS | SPELL_CATS):
                        n_norm = norm_title(title)
                        if n_norm not in player_items and clean_alnum(n_norm) not in {clean_alnum(k) for k in player_items}:
                            purged_items.append({
                                'id': lid, 'title': title, 'category': 'Vật phẩm độc nhất',
                                'reason': 'Chưa sở hữu trong túi đồ hoặc file save'
                            })
                            continue

                    kept_existing.add(lid)

                final_location_ids = kept_existing | matched_location_ids

            elif merge_mode == 'override':
                # STRICT OVERRIDE: Overwrite graces & bosses with current save reality
                kept_existing = set()
                for lid in sorted(list(existing_locs)):
                    l = all_locs_dict.get(lid)
                    if l and l.get('category_id') in verified_strict_cats:
                        if lid in matched_location_ids:
                            kept_existing.add(lid)
                        else:
                            cat_label = 'Grace' if l.get('category_id') in GRACE_CATS else 'Trùm/Tinh Anh'
                            purged_items.append({
                                'id': lid, 'title': l.get('title', 'Unknown'), 'category': cat_label,
                                'reason': 'Chưa kích hoạt trong save' if cat_label == 'Grace' else 'Chưa bị tiêu diệt trong save'
                            })
                    else:
                        kept_existing.add(lid)
                final_location_ids = kept_existing | matched_location_ids

            else:
                # ADDITIVE: Preserve all old manual markings + add newly detected locations
                for lid in sorted(list(existing_locs)):
                    l = all_locs_dict.get(lid)
                    if l and l.get('category_id') in verified_strict_cats:
                        if lid not in matched_location_ids:
                            cat_label = 'Grace' if l.get('category_id') in GRACE_CATS else 'Trùm/Tinh Anh'
                            purged_items.append({
                                'id': lid, 'title': l.get('title', 'Unknown'), 'category': cat_label,
                                'reason': 'Chưa hoàn thành trong save (vẫn giữ do chọn Additive)'
                            })
                final_location_ids = existing_locs | matched_location_ids

            # Distinct points contributed by old file (not present in new save scan):
            extra_from_old = final_location_ids - matched_location_ids
            extra_samples = [all_locs_dict[lid]['title'] for lid in list(extra_from_old)[:12] if lid in all_locs_dict]

            diff_log = {
                'mode': merge_mode,
                'save_count': len(matched_location_ids),
                'old_file_total': len(existing_locs),
                'extra_from_old_count': len(extra_from_old),
                'final_count': len(final_location_ids),
                'overridden_count': len(purged_items),
                'overridden_items': purged_items,
                'extra_samples': extra_samples
            }
        else:
            final_location_ids = set(matched_location_ids)
            extra_from_old = set()

        # 7. UNIFIED CATEGORY BREAKDOWN & METRICS (INVERTED PERSPECTIVE)
        locs_by_id = {l['id']: l for l in self.maps_data.get(map_id, {}).get('locations', [])}
        breakdown = {}

        for cat_key, cat_label in CATEGORIES_DISPLAY:
            cat_final = [lid for lid in final_location_ids if get_category_group(locs_by_id.get(lid, {}).get('category_id')) == cat_key]
            cat_save = [lid for lid in matched_location_ids if get_category_group(locs_by_id.get(lid, {}).get('category_id')) == cat_key]
            cat_extra = [lid for lid in extra_from_old if get_category_group(locs_by_id.get(lid, {}).get('category_id')) == cat_key]

            final_c = len(cat_final)
            save_c = len(cat_save)
            extra_c = len(cat_extra)

            if final_c > 0 or save_c > 0:
                # If extra points were added from old file, show them as samples so user sees what was added
                sample_loc_ids = cat_extra if cat_extra else cat_save
                samples = []
                seen_titles = set()
                for lid in sample_loc_ids:
                    l = locs_by_id.get(lid)
                    t = l.get('title') if l else None
                    if t and t not in seen_titles:
                        seen_titles.add(t)
                        samples.append(t)
                        if len(samples) >= 6:
                            break

                breakdown[cat_key] = {
                    'title': cat_label,
                    'count': final_c,
                    'save_count': save_c,
                    'extra_old_count': extra_c,
                    'samples': samples
                }

        merge_info = {
            'is_merged': bool(existing_fmg_data),
            'mode': options.get('merge_mode', 'sanitize') if existing_fmg_data else None,
            'save_count': len(matched_location_ids),
            'extra_from_old_count': len(extra_from_old),
            'final_count': len(final_location_ids),
            'old_file_total': len(existing_locs)
        }

        engine_stats = {
            'itemlots': len(detected_itemlot_ids),
            'unique_items': len(detected_unique_ids),
            'graces': len(detected_grace_ids),
            'bosses': len(detected_boss_ids),
            'boss_drops': len(detected_boss_drops_ids),
            'scarabs': len(detected_scarab_ids),
            'gestures': len(detected_gesture_ids)
        }

        # Build final FMG JSON payload
        sorted_locations = sorted(list(final_location_ids))
        fmg_payload = {
            "version": 2,
            "gameId": 111,
            "mapId": map_id,
            "userId": user_id,
            "data": {
                "locationIds": sorted_locations,
                "categoryIds": existing_fmg_data.get('data', {}).get('categoryIds', []) if existing_fmg_data else [],
                "notes": existing_fmg_data.get('data', {}).get('notes', []) if existing_fmg_data else [],
                "presets": existing_fmg_data.get('data', {}).get('presets', []) if existing_fmg_data else [],
                "presetOrder": existing_fmg_data.get('data', {}).get('presetOrder', []) if existing_fmg_data else [],
                "visibleCategoriesIds": existing_fmg_data.get('data', {}).get('visibleCategoriesIds', []) if existing_fmg_data else []
            }
        }

        return {
            'character_name': slot_data.get('name'),
            'level': slot_data.get('level'),
            'map_id': map_id,
            'map_name': "The Lands Between" if map_id == 413 else "Realm of Shadow",
            'total_locations_found': len(sorted_locations),
            'breakdown': breakdown,
            'merge_info': merge_info,
            'engine_stats': engine_stats,
            'diff_log': diff_log,
            'fmg_json': fmg_payload
        }
