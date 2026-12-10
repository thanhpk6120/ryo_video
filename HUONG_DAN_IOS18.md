# Ryo Video — Thao tác trên iPhone iOS 18

Hướng dẫn dựng Shortcut `Ryo Video` để tải video/album/nhạc 100% local bằng `a-Shell` + `yt-dlp` + `gallery-dl`.

Nguồn đối chiếu: `README.md` (thứ tự action, lệnh 5a), `ryo_video.py` (`VALID_MODES`, `run_download`, `write_result`), `install.sh` (bootstrap + `ffmpeg`).

---

## 0. Chuẩn bị

1. App Store → cài **a-Shell** bản **đầy đủ**. Không dùng *a-Shell mini*: thiếu `ffmpeg` nên không ghép 1080p và không trích được MP3.
2. Mở a-Shell một lần, rồi kill hẳn (vuốt lên trong App Switcher). Shortcuts chỉ thấy action của app sau khi app đã chạy ít nhất một lần.
3. Lần chạy đầu cần mạng: script tự `curl` về `~/Documents/ryo_video/ryo_video.py`, rồi `pip install yt-dlp gallery-dl`.

---

## 1. Tạo Shortcut + Share Sheet

1. **Shortcuts (Phím tắt)** → `+` → chạm tên trên cùng → **Rename (Đổi tên)** → `Ryo Video`.
2. Nút **ⓘ** (thanh dưới) → bật **Show in Share Sheet (Hiển thị trong bảng chia sẻ)**.
   - Nếu bảng chi tiết có mục chọn loại nội dung nhận vào (Text/URLs/Images): chọn **Text** + **URLs**. Không có mục đó thì bỏ qua.
   - **Done (Xong)**.
3. Dòng 1 của shortcut là `Receive Any input from Share Sheet`. Dòng 2 mặc định `If there's no input: Continue` → chạm **Continue** → đổi thành **Get Clipboard (Lấy bảng nhớ tạm)**.
   - Mục đích: bấm shortcut từ Home Screen vẫn đọc được link đang có trong clipboard.

---

## 2. Thứ tự action

### 2.1 List chế độ

Thêm **List (Danh sách)** với đúng 6 dòng:

```text
best - Video tốt nhất
1080 - Video 1080p
720 - Video 720p
album - Album / Ảnh
audio - Chỉ tải Nhạc (MP3)
update - Cập nhật ngay
```

`normalize_mode()` chỉ đọc token đầu (lowercase) và bắt buộc thuộc `("best", "1080", "720", "audio", "album", "update")`; phần sau dấu `-` chỉ để hiển thị.

### 2.2 Chuyển input thành Base64

| # | Action | Cấu hình |
|---|---|---|
| 1 | **Choose from List (Chọn từ danh sách)** | nối với `List` ở 2.1 |
| 2 | **Text (Văn bản)** | bấm ô nhập → thanh biến phía trên bàn phím → **Shortcut Input (Đầu vào phím tắt)** |
| 3 | **Base64 Encode (Mã hóa Base64)** | nối với `Text` bước 2 → mở `>` → **Line Breaks (Ngắt dòng)** = **None (Không có)** |

`Line Breaks = None` là bắt buộc: mặc định 76 ký tự sẽ chèn `\n` và làm hỏng tham số shell.

### 2.3 Lệnh chạy trong a-Shell

**5a. `Text`** — dán nguyên dòng sau (giữ nguyên cả đuôi `; open shortcuts://`):

```bash
sh -c 'R="${SHORTCUTS:-$HOME/Documents}/ryo_video_result.txt"; F="$HOME/Documents/ryo_video/ryo_video.py"; mkdir -p "$(dirname "$R")"; printf "%s\n" "ERROR: Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log" > "$R"; if [ ! -s "$F" ]; then mkdir -p "$HOME/Documents/ryo_video/cookies" && curl -fsSL "https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py" -o "$F.tmp" && grep -q "def run_download(" "$F.tmp" && python3 -m py_compile "$F.tmp" && python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl && mv -f "$F.tmp" "$F" && date +%s > "$HOME/Documents/ryo_video/.last_update" || { rm -f "$F.tmp"; echo "ERROR: Cài đặt lần đầu thất bại. Kiểm tra mạng hoặc repo GitHub." > "$R"; exit 1; }; fi; python3 "$F" --mode="[Chosen Item]" --input-b64="[Base64 Encoded]"; true' ; open shortcuts://
```

- Xoá chữ `[Chosen Item]` → chọn biến **Chosen Item (Mục đã chọn)** của 2.2 bước 1.
- Xoá chữ `[Base64 Encoded]` → chọn biến **Base64 Encoded** của 2.2 bước 3.

Vai trò từng phần:

- `printf ... > "$R"` ghi lỗi mặc định trước khi chạy, để `Get File` luôn đọc được file kể cả khi tiến trình crash.
- `if [ ! -s "$F" ]` = bootstrap lần đầu: tải script, `py_compile`, cài `yt-dlp`/`gallery-dl`, ghi `.last_update`.
- `; true` đảm bảo exit code 0.
- `; open shortcuts://` chuyển lại Shortcuts sau khi a-Shell xong. **Thiếu phần này, `Wait to Return` ở 2.4 bước 1 sẽ treo** và mỗi lần tải phải bấm tay quay về.

**5b. `Execute Command`** (gõ `a-Shell` vào ô tìm kiếm, chọn đúng action có icon a-Shell):

- Ô **Command** → **Select Variable** → chọn `Text` của 5a.
- Mở `>`:
  - **Open Window** = **yes** (chạy full RAM trong a-Shell, iOS không kill giữa chừng).
  - **Keep going after an error** = **bật**.
  - **Show When Run** = **tắt** (nếu có).

### 2.4 Đọc kết quả

| # | Action | Cấu hình |
|---|---|---|
| 1 | **Wait to Return (Chờ quay lại)** | đặt ngay dưới `Execute Command` |
| 2 | **Get File** (của **a-Shell**, không phải `Get File from Folder` của Files) | **File Name** = `ryo_video_result.txt` |
| 3 | **Get Text from Input (Lấy văn bản từ đầu vào)** | nối với `File` bước 2 |

Định dạng file kết quả (do `write_result()` ghi):

- Tải thành công: mỗi dòng là một đường dẫn tương đối so với `$SHORTCUTS`, ví dụ `ryo_video_out/20261211_101500_1234/video.mp4`.
- Mode `update`: một dòng `OK: ...`.
- Lỗi: một dòng bắt đầu bằng `ERROR: ...`.

### 2.5 Ba khối If bắt lỗi / báo thành công

**If #1 — file rỗng.** Ô đầu đã tự điền `Text` của 2.4 bước 3, giữ nguyên → điều kiện **does not have any value (không có bất kỳ giá trị nào)**.

- Xoá nhánh **Otherwise** (nút `×`).
- Thêm **Show Alert** (`Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log`) và **Stop This Shortcut**, kéo vào giữa `If` và `End If`.

**If #2 — lỗi.** Chạm `If Result` → **Clear** → chạm ô trống → **Select Variable** → `Text` của 2.4 bước 3 → **begins with** → `ERROR:`.

- Xoá Otherwise. Thêm **Show Alert** (nhập biến `Text` đó) và **Stop This Shortcut** vào trong `If`.

**If #3 — cập nhật thành công.** Như If #2 nhưng **begins with** = `OK:`.

- Xoá Otherwise. Thêm **Show Alert** (biến `Text`) và **Stop This Shortcut**.
- Khối này chỉ bắt kết quả của mode `update`, vốn trả `OK: ...` và không có file media nào.

### 2.6 Lưu file

1. **Split Text (Chia nhỏ văn bản)** — `If Result` → **Clear** → ô trống → **Select Variable** → `Text` của 2.4 bước 3 → chia theo **New Lines (Dòng mới)**.
2. **Repeat with Each (Lặp lại với từng mục)** — lặp qua `Split Text`.
   - **If ngoài:** thêm **If**, xoá Otherwise, kéo cả khối vào trong `Repeat with Each`. Biến `Repeat Results` → **Clear** → chạm ô trống → chọn **Repeat Item (Mục lặp lại)** trong menu bật lên (không qua Select Variable) → điều kiện **has any value**.
   - **Get File** (a-Shell) đặt trong `If` đó → **File Name** → chọn **Repeat Item**.
   - **If trong:** thêm **If** (giữ Otherwise), kéo vào ngay dưới `Get File`, bên trong `If` ngoài. Biến → **Clear** → **Select Variable** → **Chosen Item** của 2.2 bước 1 → chạm lại viên biến → **Type** = `Text` → **begins with** → `audio`.
     - Nhánh `If`: **Save File (Lưu tệp)**, biến = `File` vừa lấy trong vòng lặp.
     - Nhánh `Otherwise`: **Save to Photo Album (Lưu vào album ảnh)**, biến = cùng `File`, album `Recents (Gần đây)`.
3. **Show Notification (Hiển thị thông báo)** — đặt ngoài `End Repeat`, nội dung `Đã tải xong!`.

Việc tách nhánh theo `audio` là cần thiết: mode `audio` trả `.mp3`/`.m4a`, `Save to Photo Album` không nhận các định dạng này.

---

## 3. Test lần đầu

1. Mở TikTok/YouTube → **Share** → **Ryo Video** → chọn `best - Video tốt nhất`.
2. Lần đầu mất khoảng 1 phút: a-Shell bật lên, tự cài script + `yt-dlp` + `gallery-dl`.
3. Script chạy xong → `open shortcuts://` đưa về Shortcuts → `Wait to Return` nhả → notification `Đã tải xong!` → file nằm trong Photos.
4. Chạy lại lần 2 để xác nhận nhánh nhanh (không bootstrap lại).

---

## 4. Cookie (video private, IG Story, Douyin, Xiaohongshu)

1. Trên máy tính: cài extension **Get cookies.txt LOCALLY** (Chrome/Edge/Firefox), đăng nhập trang cần tải, **Export** ra file `.txt` định dạng Netscape.
2. Chuyển file sang iPhone, đặt vào `On My iPhone > a-Shell > ryo_video > cookies/`.
3. Tên file theo `DOMAIN_COOKIE_MAP`:

| Nền tảng | Tên file |
|---|---|
| TikTok | `tiktok.txt` |
| Douyin | `douyin.txt` |
| Xiaohongshu | `xiaohongshu.txt` |
| Instagram | `instagram.txt` |
| Facebook | `facebook.txt` |
| YouTube | `youtube.txt` |
| X / Twitter | `x.txt` |
| Pinterest | `pinterest.txt` |
| Threads | `threads.txt` |
| Dùng chung | `cookies.txt` |

Script ưu tiên file riêng của nền tảng, không có thì fallback `cookies.txt`.

---

## 5. Sự cố

| Hiện tượng | Xử lý |
|---|---|
| Lần đầu báo "Không nhận được kết quả từ a-Shell" | Repo GitHub phải **Public**; kiểm tra quyền mạng của a-Shell. Chạy tay trong a-Shell: `curl -fsSL https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/install.sh \| sh` |
| Shortcut treo ở `Wait to Return`, a-Shell vẫn mở | Thiếu `; open shortcuts://` ở cuối Text 5a |
| Không ghép được 1080p / không ra MP3 | Đang dùng a-Shell mini → cài bản đầy đủ. Mode `audio` tự fallback `.m4a` khi thiếu `ffmpeg` |
| Action a-Shell không có trong ô tìm kiếm | Mở a-Shell một lần rồi kill; vẫn không có thì restart máy |
| Xem lỗi chi tiết | `Files > On My iPhone > a-Shell > ryo_video > last.log` |
| Lỗi chứa `cookie` / `login` / `private` / `401` / `403` | Thiếu cookie nền tảng đó; script tự thêm gợi ý này vào thông báo lỗi |

---

## 6. Ghi chú chưa kiểm chứng

Các điểm dưới đây không có trong `README.md` và chưa được kiểm chứng trên máy thật:

- Prompt cấp quyền mạng của a-Shell ở lần chạy đầu. Không thấy prompt thì bỏ qua, chỉ cần xem `last.log` nếu lần đầu thất bại.
- Sự tồn tại của mục chọn loại nội dung trong bảng Share Sheet. Có thì chọn Text + URLs, không có thì bỏ qua — shortcut vẫn nhận input.

---

## 7. Ghi chú kỹ thuật

- Mode hợp lệ: `best`, `1080`, `720`, `audio`, `album`, `update`. Sai token → `ERROR: Chế độ không hợp lệ`.
- Tự cập nhật định kỳ mỗi 7 ngày (`PERIODIC_UPDATE_INTERVAL`); self-healing khi lỗi không phải auth, cooldown 6 giờ (`SELF_HEAL_COOLDOWN`).
- Output: `$SHORTCUTS/ryo_video_out/<run_id>/`, giữ 2 lần chạy gần nhất (`cleanup_old_outputs`).
- Kết quả trung gian: `$SHORTCUTS/ryo_video_result.txt`. Log: `~/Documents/ryo_video/last.log`.
- `--input-b64` được ưu tiên để tránh lỗi shell quoting khi URL chứa ký tự đặc biệt.
