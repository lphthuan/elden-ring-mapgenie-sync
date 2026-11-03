# HƯỚNG DẪN SỬ DỤNG CÔNG CỤ ĐỒNG BỘ ELDEN RING ➔ MAPGENIE (FMG) v2.0.0 🗡️🗺️

Công cụ độc lập giải mã file save của Elden Ring PC (`ER0000.sl2`), tự động đối chiếu toàn bộ tiến trình thế giới (Điểm ân điển, Trùm, Vật phẩm, Hòm kho báu, Bọ hung Scarab, ItemLot nhặt đồ) và xuất ra file JSON chuẩn để **Import** trực tiếp vào extension **Free Map Genie (FMG)** trên Chrome.

---

## 🚀 ĐIỂM MỚI ĐỘT PHÁ Ở PHIÊN BẢN v2.0.0

1. **Ma Trận Quy Đổi Tọa Độ Affine Transform ($R^2 > 0.999$, độ lệch $\approx 15\text{m}$)**:
   - Ánh xạ trực tiếp từ hệ tọa độ thế giới in-game $(X, Z)$ sang hệ tọa độ bản đồ MapGenie $(\text{Lat}, \text{Lng})$.
   - Đảm bảo độ chính xác tuyệt đối ở cấp độ phân vùng Sector $256\text{m} \times 256\text{m}$.
2. **Động cơ Quét Cờ ItemLot Theo Phân Vùng Tọa Độ (Sector-level ItemLot Engine)**:
   - Tự động bóc tách và giải mã toàn bộ dải cờ nhị phân sự kiện nhặt đồ (`10XXYYZZZZ`) trong save game.
   - Quét và đánh dấu chính xác từng đốm sáng nhặt đồ ngoài thế giới (Đá rèn, Hạt vàng Golden Runes, Sách nấu ăn, Tro tàn chiến tranh, Thảo mộc, Rương kho báu, Đồ nhặt trên xác chết).
3. **Quét Cử Chỉ & Điệu Bộ (Gestures & Emotes)**:
   - Tự động bóc tách mảng nhị phân 64 ô cử chỉ tại offset `storageInventory + 8` trong save game, đánh dấu chính xác các cử chỉ đã học được trên bản đồ.
4. **Quét Trang Bị Đang Mặc & Tro Tàn Đang Ép Lên Vũ Khí**:
   - Giải mã `direct_equip_ids` và mảng đối tượng `chr_asm2` để nhận diện tất cả vũ khí, khiên, giáp trụ, bùa hộ mệnh đang mặc trên người.
   - Trích xuất handle `gem_gaitem_handle` trên vũ khí ép tro tàn và tra cứu trực tiếp qua bảng `SwordArtsParam.txt`.
5. **Đồng Bộ Thương Nhân & Vật Phẩm Đã Mua**:
   - Tự động đánh dấu các thương nhân du mục (`category 5694`) đã ghé thăm gần các Grace đã kích hoạt.
   - Đối chiếu các sách công thức, bình gỉ, hộp chế tạo và chìa khóa đã mua từ thương nhân.
6. **Thống Kê Gộp Điểm Chuẩn Xác & Minh Bạch Theo Chiều Xuôi (Save-First Inverted Merge)**:
   - Lấy số lượng quét trực tiếp từ file Save mới làm gốc chuẩn ($S$).
   - Thể hiện rõ ràng từng danh mục: `Số lượng từ Save + X vị trí khác từ file cũ ➔ Tổng cộng sau gộp`.
   - Phân loại 100% các điểm vào đúng nhóm danh mục tương ứng.
7. **Bộ Chuẩn Hóa Tiêu Đề & Số Lượng Thông Minh (Composite Title & Multiplier Normalizer)**:
   - Xử lý thông minh các tiền tố/hậu tố số lượng của MapGenie (ví dụ: `Smithing Stone [1] x3`, `3x Large Glintstone Scrap`, `Banished Knight's Halberd +8`).
   - Tách các tên gộp dấu gạch chéo `/`, dấu `&` hoặc dấu phẩy `,`, khớp ngay lập tức hơn 117+ vật phẩm từng bị bỏ lỡ ở các bản cũ.
8. **Hỗ trợ Bọ Hung Scarab (Teardrop Scarabs)**:
   - Quét và đánh dấu đầy đủ các loại bọ hung: Hồi bình máu (Crimson), hồi bình mana (Cerulean), rơi Tro tàn (Ash of War) và rơi Đá rèn (Smithing/Somber Stone).
9. **Mở rộng hỗ trợ Vùng Đất Ngầm & DLC Shadow of the Erdtree**:
   - Quét chuẩn xác các khu vực ngầm: Sông Siofra, Sông Ainsel, Vực Sâu Cội Rễ (Deeproot Depths).
   - Hỗ trợ toàn diện bản đồ DLC Realm of Shadow (Map 638).
10. **Số Lượng Điểm Quét Tăng Vượt Trội**:
    - Map The Lands Between (Map 413): Tăng từ ~1,020 lên **hơn 2,530 điểm**.
    - Map DLC Realm of Shadow (Map 638): Tăng từ 35 lên **hơn 342 điểm**.
11. **Tốc độ xử lý siêu tốc**:
    - Cây nhị phân BST nạp và tra cứu hơn 50.000 cờ sự kiện chỉ trong chưa đầy 100ms.

---

## 🌟 CÁC TÍNH NĂNG CHÍNH

1. **Tự động tìm kiếm file save Steam**:
   - Tự động nhận diện đường dẫn save Steam tại `%APPDATA%\EldenRing\<SteamID>\ER0000.sl2`.
   - Hỗ trợ kéo thả hoặc nạp file save từ bất kỳ thư mục nào trên máy tính.
2. **Hỗ trợ đầy đủ 10 Slot nhân vật**:
   - Hiển thị tên nhân vật, cấp độ (Level), thời gian chơi (Playtime), số lần tử trận (Deaths).
3. **Độ chính xác cao & Phân loại chi tiết**:
   - **Sites of Grace (Điểm ân điển)**: Quét chính xác theo cờ kích hoạt event của game.
   - **Bosses & Great Enemies (Trùm & Kẻ địch)**: Quét trùm chính, trùm phụ thế giới, trùm đêm, kẻ xâm lăng NPC.
   - **Vũ khí, Giáp, Bùa hộ mệnh, Phép thuật, Sách nấu ăn, Tro tàn chiến tranh**.
   - **Vật liệu nâng cấp (Materials)**: Đá rèn, Hoa hầm mộ, Thảo mộc hiếm.
   - **Vật phẩm dùng 1 lần (Consumables)**: Hạt vàng (Golden Runes), Cung lửa, Bình gỉ.
   - **Hòm đồ (Storage Box)**: Quét cả vật phẩm cất trong rương tại Grace.
4. **Động cơ Nhận diện Không gian Thông minh (Smart Spatial Engine)**:
   - **Cửa Hầm ngục (Dungeons)**: Tự động đánh dấu lối vào hầm ngục khi Điểm Ân Điển bên trong đã mở.
   - **Ngục tù vĩnh hằng (Evergaols)**: Tự động đánh dấu khi trùm bên trong bị hạ gục.
   - **Tượng ấn Yêu tinh (Imp Seal Statues)**: Đánh dấu tượng dùng Stonesword Key khi đã lấy đồ/Grace sau tượng.
5. **Tính năng Smart Merge & Override (Gộp file FMG cũ)**:
   - **Gộp Bổ Sung (Additive Union - Mặc định)**: Giữ 100% tất cả các điểm đánh dấu tỉ mỉ bằng tay (Landmarks, NPCs, ghi chú thế giới, hoa cỏ) + Bổ sung tất cả các điểm mới tự động phát hiện từ Save game.
   - **Ghi Đè Độc Nhất (Strict Override)**: Giữ các điểm khám phá nhỏ, nhưng riêng với Điểm Ân Điển (Grace) và Trùm (Boss) sẽ ghi đè 100% theo đúng tiến trình thực tế của file save.
   - **Bảng Nhật Ký So Sánh (Diff Log)**: Hiển thị chi tiết những điểm file cũ bị thừa hoặc nhầm lẫn và các điểm mới được file save bổ sung.
6. **Hỗ trợ cả 2 bản đồ**:
   - **The Lands Between** (Bản đồ game gốc - Map ID `413`).
   - **Realm of Shadow** (DLC Shadow of the Erdtree - Map ID `638`).

---

## 🚀 CÁCH SỬ DỤNG (CỰC KỲ ĐƠN GIẢN)

### Cách 1: Sử dụng Giao diện Web (Khuyên dùng)
1. Nhấp đúp vào file **`Chay_Tool_Sync.bat`** (hoặc `run_web_ui.bat`).
2. Trình duyệt Chrome sẽ tự động mở trang giao diện: `http://127.0.0.1:8088`.
3. Nhấp nút **"Nạp File Này"** (công cụ tự phát hiện save Steam) hoặc kéo thả file `ER0000.sl2` vào trang web.
4. Bấm chọn **Nhân vật** bạn muốn đồng bộ (ví dụ: Slot 1: Thune - Level 99).
5. *(Tùy chọn)* Kéo thả file **FMG JSON cũ** đã đánh dấu bằng tay vào khung **"Kết Hợp Với File FMG Cũ"** và chọn chế độ:
   - **Gộp Bổ Sung**: Giữ nguyên toàn bộ điểm cũ + thêm điểm mới.
   - **Ghi Đè Độc Nhất**: Cập nhật lại Grace và Boss theo đúng file save.
6. Chọn bản đồ (**The Lands Between** hoặc **Realm of Shadow**).
7. Tùy chỉnh các mục muốn đồng bộ (bật/tắt Cờ ItemLot, Bọ hung Scarab, Vật liệu, v.v.).
8. Bấm nút **"⚡ Bắt Đầu Quét & Tạo File FMG"**.
9. Bấm **"📥 Tải File JSON Cho FMG"** để lưu file import về máy.

---

### Cách 2: Sử dụng dòng lệnh (CLI)
Mở PowerShell hoặc CMD trong thư mục công cụ:
```bash
# Quét tự động save Steam, xuất cho bản đồ The Lands Between:
python elden_ring_fmg_sync.py --slot 0 --map 413 --output fmg_sync_map413.json

# Quét cho bản đồ DLC Realm of Shadow:
python elden_ring_fmg_sync.py --slot 0 --map 638 --output fmg_sync_dlc.json

# Quét và gộp bổ sung (Additive) với file FMG cũ:
python elden_ring_fmg_sync.py --slot 0 --map 413 --merge "data/manual_fmg_user_marked.json" --merge-mode additive --output fmg_merged.json

# Quét và ghi đè độc nhất (Override) Grace/Boss theo file save:
python elden_ring_fmg_sync.py --slot 0 --map 413 --merge "data/manual_fmg_user_marked.json" --merge-mode override --output fmg_merged_override.json

# Các tùy chọn tắt mở:
#   --no-itemlots       Tắt quét cờ ItemLot theo tọa độ Sector
#   --no-scarabs        Tắt quét Bọ hung Teardrop Scarabs
#   --no-materials      Tắt quét vật liệu nâng cấp
#   --no-consumables    Tắt quét vật phẩm dùng 1 lần & runes
#   --no-spatial        Tắt nhận diện không gian lối vào hầm ngục
```

---

## 📥 HƯỚNG DẪN IMPORT VÀO MAPGENIE (FMG)

1. Mở trình duyệt Chrome có cài extension **Free Map Genie (FMG)**.
2. Bấm vào icon **FMG** trên thanh công cụ tiện ích ➔ Chọn **Data Manager** (hoặc mở trực tiếp file `dataManager.html` của extension).
3. Tại giao diện Data Manager:
   - Chuyển sang thẻ **Import**.
   - Kéo thả file JSON vừa tạo (`fmg_sync_map413.json` hoặc file vừa tải về) vào khung Import.
   - Nhấn nút xác nhận Import.
4. Mở lại bản đồ [MapGenie Elden Ring](https://mapgenie.io/elden-ring/maps/the-lands-between) và nhấn **F5 (Reload)**.
5. Toàn bộ các Điểm ân điển, Trùm, Rương báu, Bọ hung và Đốm nhặt đồ mà nhân vật của bạn đã hoàn thành sẽ tự động được tích dấu trên bản đồ!
