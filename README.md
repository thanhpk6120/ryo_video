# Ryo Video for iOS (100% Local · Auto-Bootstrap · Self-Healing)

Tải video không logo, album ảnh / slideshow và nhạc MP3/M4A từ **TikTok, Douyin, Xiaohongshu (小红书), YouTube, Instagram (Video/Reels/Story/Carousel), Facebook, X (Twitter), Pinterest, Threads...** chạy **100% local trên iPhone/iPad** (cookie cá nhân không gửi lên server lạ).

> **Lưu ý về cài đặt 1 chạm:** Vì Apple chặn ký số `.shortcut` trên máy chủ không màn hình (GitHub Actions), bạn chỉ cần lắp Shortcut **`Ryo Video`** **1 lần duy nhất** trên iPhone theo hướng dẫn song ngữ Anh–Việt bên dưới (hoặc ký trên máy Mac nếu có Mac), rồi bấm **Share → Copy iCloud Link** để dùng và gửi cho người khác cài 2 bước.
> - **Self-Healing:** Khi nền tảng đổi thuật toán gây lỗi, script tự nâng cấp `yt-dlp` + `gallery-dl` + `ryo_video.py` rồi tự thử tải lại ngay lập tức.
> - **Auto-Update định kỳ:** Tự làm mới nhẹ sau mỗi 7 ngày, kèm nút **`update - Cập nhật ngay`** trong menu.

---

## Phần 1: Tạo Shortcut `Ryo Video` trên iPhone (đối chiếu chuẩn giao diện iOS Anh & Việt)

### Bước 0: Cài trước app `a-Shell`
1. Vào **App Store** tải app **`a-Shell`** (bản đầy đủ, miễn phí — **không** tải *a-Shell mini*).
2. **Mở app `a-Shell` lên 1 lần** rồi đóng lại *(bắt buộc làm trước để Shortcuts nhận diện được các action của `a-Shell`)*.

### Bước A: Tạo Shortcut, bật Share Sheet + tự lấy Clipboard
1. Mở app **Shortcuts (`Phím tắt`)** → bấm dấu **`+`** ở góc trên phải → chạm vào tên ở trên cùng → chọn **`Rename` (`Đổi tên`)** thành **`Ryo Video`**.
2. Bấm vào biểu tượng **`ⓘ`** ở thanh dưới cùng màn hình → bật **`Show in Share Sheet` (`Hiển thị trong bảng chia sẻ`)** → bấm **`Done` (`Xong`)**.
3. Quay lại trình soạn thảo, ở dòng đầu tiên **`Receive Any input from Share Sheet`** (`Nhận Bất kỳ đầu vào từ Bảng chia sẻ`), nhìn ngay dòng thứ hai **`If there's no input: Continue`** (`Nếu không có đầu vào: Tiếp tục`) → chạm vào **`Continue` (`Tiếp tục`)** → đổi thành **`Get Clipboard` (`Lấy bảng nhớ tạm`)**.

### Bước B: Thêm các bước theo đúng thứ tự sau
*(Trong ngoặc đơn là tên khi iPhone dùng Tiếng Việt. Riêng các action của **`a-Shell`** luôn hiển thị tiếng Anh dù iPhone để ngôn ngữ nào.)*

1. **`List` (`Danh sách`)** → thêm 6 dòng sau:
   - `best - Video tốt nhất`
   - `1080 - Video 1080p`
   - `720 - Video 720p`
   - `album - Album / Ảnh`
   - `audio - Chỉ tải Nhạc (MP3)`
   - `update - Cập nhật ngay`

2. **`Choose from List` (`Chọn từ danh sách`)** → tự nối với **`List` (`Danh sách`)** ở trên.

3. **`Text` (`Văn bản`)** → chạm vào ô nhập chữ → trên thanh biến phía trên bàn phím chọn **`Shortcut Input` (`Đầu vào phím tắt`)**.

4. **`Base64 Encode` (`Mã hóa Base64`)** → tự nối với **`Text` (`Văn bản`)** ở Bước 3.
   - Bấm mũi tên **`>`** → mục **Line Breaks (`Ngắt dòng`)** đổi từ `Every 76 Characters` sang **`None` (`Không có`)**.

5. **Chuẩn bị lệnh & chạy `a-Shell` (gồm 2 action `5a` và `5b`):**
   - **5a. `Text` (`Văn bản`)** → dán nguyên đoạn lệnh sau vào ô chữ:
     ```text
     sh -c 'R="${SHORTCUTS:-$HOME/Documents}/ryo_video_result.txt"; F="$HOME/Documents/ryo_video/ryo_video.py"; mkdir -p "$(dirname "$R")"; printf "%s\n" "ERROR: Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log" > "$R"; if [ ! -s "$F" ]; then mkdir -p "$HOME/Documents/ryo_video/cookies" && curl -fsSL "https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py" -o "$F.tmp" && grep -q "def run_download(" "$F.tmp" && python3 -m py_compile "$F.tmp" && python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl && mv -f "$F.tmp" "$F" && date +%s > "$HOME/Documents/ryo_video/.last_update" || { rm -f "$F.tmp"; echo "ERROR: Cài đặt lần đầu thất bại. Kiểm tra mạng hoặc repo GitHub." > "$R"; exit 1; }; fi; python3 "$F" --mode="[Chosen Item]" --input-b64="[Base64 Encoded]"; true' ; open shortcuts://
     ```
     - Xóa chữ `[Chosen Item]` → trên thanh biến phía trên bàn phím chọn **`Chosen Item` (`Mục đã chọn`)** từ Bước 2.
     - Xóa chữ `[Base64 Encoded]` → chọn **`Base64 Encoded` (`Mã hóa Base64`)** từ Bước 4.
   - **5b. `Execute Command`** *(gõ `a-Shell` vào ô tìm kiếm, chọn đúng **`Execute Command`** có icon app **a-Shell**)*:
     - Chạm giữ (hoặc chạm) vào viên **`Command`** → chọn **`Select Variable` (`Chọn biến`)** → chạm vào **`Text` (`Văn bản`)** của Bước **5a**.
     - Bấm mũi tên **`>`** bên phải để mở cài đặt ẩn:
       - **`Open Window`** → chọn **`yes`** *(chạy full RAM trong `a-Shell`, không bị iOS ngắt giữa chừng)*.
       - **`Keep going after an error`** → **BẬT**.
       - **`Show When Run`** *(nếu có)* → **TẮT**.

6. **`Wait to Return` (`Chờ quay lại`)** *(đặt ngay dưới `Execute Command` để đợi a-Shell tải xong và quay lại Shortcuts)*.

7. **`Get File`** *(gõ `a-Shell` vào ô tìm kiếm, chọn đúng **`Get File`** có icon app **a-Shell** — **không** chọn `Get File from Folder` của Tệp/Files)*:
   - Chạm vào ô **`File Name`** → nhập: `ryo_video_result.txt`

8. **`Get Text from Input` (`Lấy văn bản từ đầu vào`)** → tự nối với **`File`** ở Bước 7.

9. **`If` (`Nếu`)** → đặt ngay dưới Bước 8 nên ô đầu đã tự điền sẵn **`Text` (`Văn bản`)** của Bước 8 (giữ nguyên) → chọn điều kiện **`does not have any value` (`không có bất kỳ giá trị nào`)**:
   - Bấm dấu **`×`** ở dòng **`Otherwise` (`Nếu không`)** để xóa nhánh thừa.
   - Thêm 2 action sau rồi **kéo-thả lên nằm giữa `If` và `End If`** *(thấy thụt lề vào trong)*:
     - **`Show Alert` (`Hiển thị cảnh báo`)**: xóa dòng chữ mẫu `Do you want to continue?`, nhập `Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log`
     - **`Stop This Shortcut` (`Dừng phím tắt này`)**

10. **`If` (`Nếu`)** → chạm vào biến tự điền `If Result` (`Kết quả Nếu`) → bấm **`Clear` (`Xóa`)** → **chạm lại vào ô trống `Input` (`Đầu vào`)** → bấm **`Select Variable` (`Chọn biến`)** → chọn **`Text` (`Văn bản`)** ngay dưới Bước 8 → **`begins with` (`bắt đầu bằng`)** → nhập `ERROR:`:
    - Bấm **`×`** xóa dòng **`Otherwise` (`Nếu không`)**.
    - Thêm 2 action sau rồi **kéo-thả lên nằm giữa `If` và `End If`**:
      - **`Show Alert` (`Hiển thị cảnh báo`)**: xóa dòng chữ mẫu mặc định → trên thanh biến phía trên bàn phím / **`Select Variable` (`Chọn biến`)** chọn **`Text` (`Văn bản`)** ngay dưới Bước 8.
      - **`Stop This Shortcut` (`Dừng phím tắt này`)**

11. **`If` (`Nếu`)** → chạm `If Result` (`Kết quả Nếu`) → **`Clear` (`Xóa`)** → **chạm lại ô trống** → **`Select Variable` (`Chọn biến`)** chọn **`Text` (`Văn bản`)** ngay dưới Bước 8 → **`begins with` (`bắt đầu bằng`)** → nhập `OK:`:
    - Bấm **`×`** xóa dòng **`Otherwise` (`Nếu không`)**.
    - Thêm 2 action sau rồi **kéo-thả lên nằm giữa `If` và `End If`**:
      - **`Show Alert` (`Hiển thị cảnh báo`)**: xóa chữ mẫu mặc định → chọn **`Text` (`Văn bản`)** ngay dưới Bước 8.
      - **`Stop This Shortcut` (`Dừng phím tắt này`)**

12. **`Split Text` (`Chia nhỏ văn bản`)** → chạm `If Result` (`Kết quả Nếu`) → **`Clear` (`Xóa`)** → **chạm lại ô trống** → **`Select Variable` (`Chọn biến`)** chọn **`Text` (`Văn bản`)** ngay dưới Bước 8 → chia theo **`New Lines` (`Dòng mới`)**.

13. **`Repeat with Each` (`Lặp lại với từng mục`)** → lặp qua **`Split Text` (`Văn bản được chia nhỏ`)** ở Bước 12:
    - **Bước 13.1 — Khối `If` ngoài & `Get File`:**
      - Thêm **`If` (`Nếu`)**, bấm **`×`** xóa dòng **`Otherwise` (`Nếu không`)**, rồi **kéo-thả cả khối `If ... End If` này lên nằm giữa `Repeat with Each` và `End Repeat`**.
      - Chạm vào biến tự điền `Repeat Results` (`Kết quả lặp lại`) trong `If` → bấm **`Clear` (`Xóa`)** → **chạm lại ô trống** → chọn trực tiếp **`Repeat Item` (`Mục lặp lại`)** trong menu bật lên *(không bấm `Select Variable`)* → chọn điều kiện **`has any value` (`có bất kỳ giá trị nào`)**.
      - Thêm **`Get File`** *(của **`a-Shell`**)* → **kéo-thả lên nằm giữa `If` và `End If` vừa tạo** → chạm vào ô **`File Name`** → chọn trực tiếp **`Repeat Item` (`Mục lặp lại`)**.
    - **Bước 13.2 — Khối `If` chọn lưu Nhạc hay Ảnh/Video:**
      - Thêm **`If` (`Nếu`)** *(giữ nguyên dòng **`Otherwise` (`Nếu không`)**)* → **kéo-thả cả khối `If ... Otherwise ... End If` lên nằm ngay dưới `Get File` (bên trong `If` ngoài)**.
      - Chạm vào biến tự điền trong `If` mới → **`Clear` (`Xóa`)** → **chạm lại ô trống** → bấm **`Select Variable` (`Chọn biến`)** → chọn **`Chosen Item` (`Mục đã chọn`)** từ Bước 2 → **chạm lại vào viên biến `Chosen Item` đó → đổi `Type` (`Loại`) sang `Text` (`Văn bản`)** → chọn **`begins with` (`bắt đầu bằng`)** → nhập `audio`.
      - Thêm **`Save File` (`Lưu tệp`)** → **kéo-thả lên nằm giữa `If` và `Otherwise`** → nếu tự điền `Repeat Results`, chạm vào → **`Clear` (`Xóa`)** → **chạm lại ô trống** → **`Select Variable` (`Chọn biến`)** → chọn **`File`** ngay dưới `Get File` trong vòng lặp.
      - Thêm **`Save to Photo Album` (`Lưu vào album ảnh`)** → **kéo-thả lên nằm giữa `Otherwise` và `End If`** → nếu tự điền `Repeat Results`, chạm vào → **`Clear` (`Xóa`)** → **chạm lại ô trống** → **`Select Variable` (`Chọn biến`)** → chọn **`File`** ngay dưới `Get File` trong vòng lặp → lưu vào `Recents` (`Gần đây`).

14. **`Show Notification` (`Hiển thị thông báo`)** *(đặt dưới cùng, ngoài `End Repeat`)* → xóa chữ mẫu mặc định, nhập `Đã tải xong!`.

### Bước C: Xuất link iCloud để share cho người khác (cài 2 bước)
Sau khi lắp xong và test thử trên iPhone của bạn → bấm nút **Share → Copy iCloud Link**.
Khi gửi cho bạn bè, họ **chỉ cần làm đúng 2 bước**:
1. Tải app **a-Shell** (bản đầy đủ, miễn phí) trên App Store.
2. Bấm vào **link iCloud Shortcut `Ryo Video`** của bạn → bấm **Add Shortcut** → dùng ngay *(lần chạy đầu tự cài mất ~1 phút)*.

---

## Phần 2: Nếu bạn có máy Mac (tự ký file `.shortcut` trong 10 giây)

Nếu bạn có/mượn được máy Mac có Apple ID, không cần bấm tay trên iPhone:
```bash
git clone https://github.com/thanhpk6120/ryo_video.git
cd ryo_video
python3 build_shortcut.py --output RyoVideo_unsigned.shortcut
shortcuts sign --mode anyone --input RyoVideo_unsigned.shortcut --output RyoVideo.shortcut
```
Gửi file `RyoVideo.shortcut` qua AirDrop sang iPhone hoặc upload lên GitHub Releases là người khác bấm 1 phát cài luôn.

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
