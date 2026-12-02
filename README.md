# Ryo Video for iOS (100% Local · Cài 1 chạm · Auto-Bootstrap · Self-Healing)

Tải video không logo, album ảnh / slideshow và nhạc MP3/M4A từ **TikTok, Douyin, Xiaohongshu (小红书), YouTube, Instagram (Video/Reels/Story/Carousel), Facebook, X (Twitter), Pinterest, Threads...** chạy **100% local trên iPhone/iPad** (cookie cá nhân không gửi lên server lạ).

## Cài đặt nhanh trên iPhone (2 bước — không cần lắp tay)

1. Cài app **a-Shell** (bản đầy đủ, miễn phí) trên App Store.
2. Mở link sau bằng **Safari trên iPhone** để thêm thẳng Shortcut **`Ryo Video`**:
   - **Tải `RyoVideo.shortcut` (đã ký số):** https://github.com/thanhpk6120/ryo_video/releases/latest/download/RyoVideo.shortcut
3. Mở TikTok / YouTube / Douyin / IG / FB → bấm **Share** → chọn **`Ryo Video`** *(lần chạy đầu tự động tải script & cài thư viện trong ~1 phút, từ lần sau chạy thẳng)*.

> **Gần như không bao giờ phải cập nhật tay:**
> - **Self-Healing:** Khi nền tảng đổi thuật toán gây lỗi, script tự nâng cấp `yt-dlp` + `gallery-dl` + `ryo_video.py` rồi tự thử tải lại ngay lập tức.
> - **Auto-Update định kỳ:** Tự làm mới nhẹ sau mỗi 7 ngày.
> - **Nút `Cập nhật ngay`** sẵn trong menu Shortcut nếu muốn ép cập nhật 1 chạm.

---

## Phần 1: Đưa code lên GitHub (chủ repo làm 1 lần duy nhất)

Đẩy toàn bộ các file trong thư mục này (`ryo_video.py`, `build_shortcut.py`, `.github/workflows/build-shortcut.yml`, `install.sh`, `cookies.example.txt`, `README.md`) lên nhánh `main` của repo:
```text
https://github.com/thanhpk6120/ryo_video
```
Đảm bảo repo ở chế độ **Public** để iPhone có thể tự tải file raw:
```text
https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py
```

---

## Phần 2: Tạo Shortcut `Ryo Video` trên iPhone (làm 1 lần rồi Share iCloud Link)

Mở app **Shortcuts (Phím tắt)** → bấm dấu **`+`** → đặt tên là **`Ryo Video`**.

### Bước A: Bật Share Sheet + tự lấy Clipboard
1. Bấm biểu tượng **`i`** (Thông tin) ở dưới đáy màn hình → bật **`Show in Share Sheet` (Hiển thị trong bảng chia sẻ)**.
2. Ở đầu Shortcut, tại dòng `Receive [Any] input from [Share Sheet]`, nhấn vào `If there's no input:` → đổi thành **`Get Clipboard`**.

### Bước B: Thêm 12 bước theo đúng thứ tự sau

1. **Dictionary** → thêm 6 mục sau (Type = Text):
   | Key (hiển thị cho bạn chọn) | Value (truyền cho script) |
   |---|---|
   | `Video tốt nhất (Best)` | `best` |
   | `Video 1080p` | `1080` |
   | `Video 720p` | `720` |
   | `Album / Ảnh (Slideshow)` | `album` |
   | `Chỉ tải Nhạc (MP3)` | `audio` |
   | `Cập nhật ngay (Update)` | `update` |

2. **Choose from List** → chọn từ `Dictionary` (Prompt: `Ryo Video — Chọn chế độ:`)
   - **Set Variable** `Mode` to `Chosen Item`

3. **If** (`Mode` `is not` `update`) *(chạm vào biến `Mode` → đảm bảo đang ở kiểu **`Text`** để hiện toán tử `is not`)*
   - **Get URLs from Input** → chọn nguồn là `Shortcut Input`
   - **Get Item from List** → `First Item` from `URLs`
   - **If** (`Item from List` `does not have any value`)
     - **Show Alert** → Title: `Ryo Video`, Message: `Không tìm thấy đường link hợp lệ.` (tắt Cancel Button)
     - **Stop This Shortcut**
   - **End If**
   - **Text** → chèn `[Item from List]` vào khung văn bản *(bắt buộc bọc qua `Text` để bước `Base64 Encode` mã hóa đúng chuỗi đường link, không tự tải trang HTML của URL)*
   - **Base64 Encode** → Encode `[Text]` → mở mũi tên mở rộng đặt **Line Breaks:** **`None`**
   - **Set Variable** `UrlB64` to `Base64 Encoded`
   - **End If**

4. **Execute Command** (chọn từ nhóm app **a-Shell**):
   - **Command** *(bọc trong `sh -c` chuẩn POSIX của `a-Shell`: tự xóa kết quả cũ, tự bootstrap atomic lần đầu, tự chạy và luôn quay lại Shortcuts)*:
     ```text
     sh -c 'R="${SHORTCUTS:-$HOME/Documents}/ryo_video_result.txt"; F="$HOME/Documents/ryo_video/ryo_video.py"; rm -f "$R"; if [ ! -s "$F" ]; then mkdir -p "$HOME/Documents/ryo_video/cookies" && curl -fsSL "https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py" -o "$F.tmp" && grep -q "def run_download(" "$F.tmp" && python3 -m py_compile "$F.tmp" && python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl && mv -f "$F.tmp" "$F" && date +%s > "$HOME/Documents/ryo_video/.last_update" || { rm -f "$F.tmp"; echo "ERROR: Cài đặt lần đầu thất bại. Kiểm tra mạng hoặc repo GitHub đã Public chưa." > "$R"; exit 1; }; fi; python3 "$F" --mode="[Mode]" --input-b64="[UrlB64]"' ; open shortcuts://
     ```
     *(Chèn biến `Mode` vào `[Mode]` và biến `UrlB64` vào `[UrlB64]`. Giữ nguyên dấu nháy đơn `'...'` bọc quanh nội dung `sh -c` và `; open shortcuts://` ở ngoài cùng)*
   - Mở mũi tên mở rộng của `Execute Command`:
     - **Open Window:** chọn **`Always`** *(chạy full RAM trong `a-Shell`, không bị iOS ngắt/timeout; lệnh `; open shortcuts://` tự quay lại Shortcuts khi xong)*.

5. **Wait to Return (Chờ quay lại)** *(bắt buộc đặt ngay sau `Execute Command` để Shortcuts dừng chờ `a-Shell` hoàn tất rồi mới đọc kết quả)*

6. **Get File** (từ nhóm app **a-Shell**) → File path: `ryo_video_result.txt`
   - **Get Text from Input** → từ `File`
   - **Set Variable** `Result` to `Text`

7. **If** (`Result` `does not have any value`)
   - **Show Alert** → Title: `Tải thất bại`, Message: `Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log`
   - **Stop This Shortcut**
   - **End If**

8. **If** (`Result` `begins with` `ERROR:`)
   - **Show Alert** → Title: `Tải thất bại`, Message: `[Result]`
   - **Stop This Shortcut**
   - **End If**

9. **If** (`Result` `begins with` `OK:`)
   - **Show Alert** → Title: `Ryo Video`, Message: `[Result]` (tắt Cancel Button)
   - **Stop This Shortcut**
   - **End If**

10. **Split Text** → Split `[Result]` by `New Lines`

11. **Repeat with Each** item in `Split Text`:
    - **If** (`Repeat Item` `has any value`)
      - **Get File** (từ nhóm app **a-Shell**) → File path: `[Repeat Item]`
      - **Set Variable** `MediaFile` to `File` *(tránh nhầm với Magic Variable `File` ở Bước 6)*
      - **If** (`Mode` `is` `audio`) *(đảm bảo `Mode` ở kiểu **`Text`**)*
        - **Save File** → `[MediaFile]` *(lưu vào `iCloud Drive > Downloads` hoặc `On My iPhone`)*
      - **Otherwise**
        - **Save to Photo Album** → `[MediaFile]` to `Recents` *(hoặc album riêng `Ryo Video`)*
      - **End If**
    - **End If**
    - **End Repeat**

12. **Show Notification** → Title: `Ryo Video`, Body: `Đã tải xong!`

### Bước C: Xuất link iCloud để share cho người khác (cài 2 bước siêu dễ)
Sau khi lắp xong và test thử trên iPhone của bạn → bấm nút **Share → Copy iCloud Link**.
Khi gửi cho bạn bè, họ **chỉ cần làm đúng 2 bước**:
1. Tải app **a-Shell** (bản đầy đủ, miễn phí) trên App Store.
2. Bấm vào **link iCloud Shortcut `Ryo Video`** của bạn → bấm **Add Shortcut** → Share video bất kỳ (lần đầu tiên sẽ tự cài đặt mất ~1 phút, từ lần 2 trở đi chạy thẳng).

---

## Phần 3: Thêm Cookies cá nhân (tải Video Private, Story IG, Douyin, Xiaohongshu)

Cookie lưu **100% trên máy từng người**, không gửi đi bất kỳ server nào:
1. Trên máy tính (Chrome / Edge / Firefox), cài extension **Get cookies.txt LOCALLY**.
2. Đăng nhập trang cần tải → bấm **Export** ra file `.txt` (định dạng Netscape).
3. Chuyển file vào iPhone, đặt vào thư mục:
   ```text
   On My iPhone > a-Shell > ryo_video > cookies/
   ```
4. Đặt tên file theo nền tảng (script ưu tiên file riêng; không có sẽ dùng `cookies.txt` chung):
   - `instagram.txt`, `douyin.txt`, `tiktok.txt`, `xiaohongshu.txt`, `facebook.txt`, `youtube.txt`, `x.txt`, `pinterest.txt`, `threads.txt`
   - Hoặc `cookies.txt` *(file chung)*

---

## Xử lý sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Lần đầu chạy bị báo lỗi không nhận được kết quả | Kiểm tra đã bật quyền mạng cho `a-Shell` và repo GitHub đã để **Public** chưa. Có thể mở `a-Shell` chạy 1 dòng: `curl -fsSL https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/install.sh \| sh` để xem log trực tiếp. |
| Không ghép được video 1080p / không ra MP3 | Cần cài **a-Shell** bản đầy đủ (có `ffmpeg`), không dùng *a-Shell mini*. Chế độ audio vẫn tự fallback sang `.m4a` nếu thiếu `ffmpeg`. |
| Muốn xem chi tiết lỗi | Mở app **Files (Tệp)** → `On My iPhone > a-Shell > ryo_video > last.log`. |
| Instagram Story / Douyin yêu cầu đăng nhập | Xuất cookie tương ứng và thả vào `On My iPhone > a-Shell > ryo_video > cookies/`. |
