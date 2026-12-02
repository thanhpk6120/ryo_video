#!/bin/sh
# Script cài đặt / cập nhật thủ công cho Ryo Video bên trong app a-Shell (iOS)
# (Thông thường Shortcut tự bootstrap 1 chạm nên bạn không cần chạy tay;
#  chỉ dùng khi muốn cài trước hoặc kiểm tra môi trường trong a-Shell.)
#
# Cách chạy trực tiếp 1 dòng từ GitHub trong a-Shell:
#   curl -fsSL https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/install.sh | sh

set -e

REPO_RAW="https://raw.githubusercontent.com/thanhpk6120/ryo_video/main"
BASE_DIR="$HOME/Documents/ryo_video"
TARGET="$BASE_DIR/ryo_video.py"
TMP_SCRIPT="$TARGET.tmp"

cleanup() {
    rm -f "$TMP_SCRIPT"
}
trap cleanup EXIT

echo "=== [1/4] Tạo thư mục ryo_video và cookies ==="
mkdir -p "$BASE_DIR/cookies"

echo "=== [2/4] Tải và kiểm tra ryo_video.py từ GitHub ==="
curl -fsSL "$REPO_RAW/ryo_video.py" -o "$TMP_SCRIPT"
grep -q "def run_download(" "$TMP_SCRIPT" && grep -q "SELF_UPDATE_URL" "$TMP_SCRIPT"
python3 -m py_compile "$TMP_SCRIPT"

echo "=== [3/4] Cài đặt / cập nhật yt-dlp và gallery-dl ==="
python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl
mv -f "$TMP_SCRIPT" "$TARGET"
date +%s > "$BASE_DIR/.last_update"

echo "=== [4/4] Kiểm tra môi trường a-Shell ==="
python3 -c "import yt_dlp, gallery_dl; print('yt-dlp:', yt_dlp.version.__version__, '| gallery-dl:', gallery_dl.__version__)"
python3 -c "import PIL; print('Pillow: OK (built-in)')" 2>/dev/null || echo "Pillow: chưa có (ảnh .webp sẽ giữ nguyên)"
command -v ffmpeg >/dev/null 2>&1 && echo "ffmpeg: OK" || echo "CẢNH BÁO: Không tìm thấy ffmpeg (hãy dùng a-Shell bản đầy đủ để ghép video HD và trích xuất MP3)."

echo ""
echo "HOÀN TẤT! Bạn có thể dùng Shortcut Ryo Video ngay bây giờ."
echo "Nếu cần tải video private / Story IG / Douyin, thả file cookie xuất thật vào:"
echo "  On My iPhone > a-Shell > ryo_video > cookies"
