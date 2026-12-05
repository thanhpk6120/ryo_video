#!/usr/bin/env python3
"""
Ryo Video for iOS (a-Shell + Apple Shortcuts)
Chạy 100% local trên iPhone/iPad với yt-dlp + gallery-dl, không cần server.
Tích hợp:
  - Auto-Update định kỳ (mỗi 7 ngày) cho yt-dlp, gallery-dl và chính ryo_video.py
  - Self-Healing: tự nâng cấp thư viện + tự thử tải lại ngay khi nền tảng đổi API
  - Hỗ trợ cookies cá nhân theo từng nền tảng (giữ hoàn toàn local trên iPhone)

Repo: https://github.com/thanhpk6120/ryo_video
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import importlib
import importlib.util
import io
import os
import re
import shlex
import shutil
import sys
import time
import traceback
import urllib.request
from pathlib import Path
from typing import List, Optional, Set, Tuple
from urllib.parse import urlparse


# URL bản mới nhất của script trên GitHub (dùng cho tự cập nhật)
SELF_UPDATE_URL = "https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py"

# Chu kỳ tự cập nhật (giây)
PERIODIC_UPDATE_INTERVAL = 7 * 24 * 3600  # 7 ngày
SELF_HEAL_COOLDOWN = 6 * 3600             # 6 tiếng

# Thư mục script/cookie/log nằm trong ~/Documents của a-Shell (Files > On My iPhone > a-Shell)
DOCS_DIR = Path.home() / "Documents"
BASE_DIR = DOCS_DIR / "ryo_video"
SCRIPT_PATH = BASE_DIR / "ryo_video.py"
COOKIE_DIR = BASE_DIR / "cookies"
LOG_FILE = BASE_DIR / "last.log"
UPDATE_STAMP = BASE_DIR / ".last_update"

# Thư mục App Group dùng chung với Apple Shortcuts ($SHORTCUTS — nơi action Get File của a-Shell đọc)
_env_shortcuts = os.environ.get("SHORTCUTS", "").strip()
SHORTCUTS_DIR = Path(_env_shortcuts) if _env_shortcuts else DOCS_DIR
OUT_ROOT = SHORTCUTS_DIR / "ryo_video_out"
RESULT_FILE = SHORTCUTS_DIR / "ryo_video_result.txt"

# Các định dạng media hợp lệ trả về cho Shortcuts
VIDEO_EXTS = {".mp4", ".mov", ".m4v"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".heic", ".webp"}
AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".aac", ".opus", ".ogg", ".flac", ".webm"}

AUTH_ERROR_KEYWORDS = (
    "login",
    "cookie",
    "private",
    "sign in",
    "authentication",
    "authorization",
    "401",
    "403",
)

NON_POSTPROCESS_ERROR_KEYWORDS = (
    "login",
    "cookie",
    "private",
    "sign in",
    "authentication",
    "authorization",
    "401",
    "403",
    "404",
    "not found",
    "unavailable",
    "timed out",
    "connection",
    "urlopen error",
    "unsupported url",
)

# Ánh xạ domain -> tên file cookie riêng trong ~/Documents/ryo_video/cookies/
DOMAIN_COOKIE_MAP = [
    (("tiktok.com",), "tiktok.txt"),
    (("douyin.com", "iesdouyin.com"), "douyin.txt"),
    (("xiaohongshu.com", "xhslink.com"), "xiaohongshu.txt"),
    (("instagram.com", "instagr.am"), "instagram.txt"),
    (("facebook.com", "fb.watch", "fb.com"), "facebook.txt"),
    (("youtube.com", "youtu.be"), "youtube.txt"),
    (("x.com", "twitter.com", "t.co"), "x.txt"),
    (("pinterest.com", "pin.it"), "pinterest.txt"),
    (("threads.net", "threads.com"), "threads.txt"),
]

# URL pattern thường là album ảnh / slideshow nên ưu tiên gallery-dl trước
GALLERY_HINT_PATTERNS = [
    r"tiktok\.com/.+/photo/",
    r"xiaohongshu\.com/",
    r"xhslink\.com/",
    r"pinterest\.com/pin/",
    r"pin\.it/",
]


class LogWriter:
    """Ghi toàn bộ log debug ra file để giữ kết quả trả về sạch tuyệt đối cho Shortcuts."""

    def __init__(self, log_path: Path):
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._fp = open(self.log_path, "w", encoding="utf-8")

    def write(self, msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        self._fp.write(f"[{ts}] {msg}\n")
        self._fp.flush()

    def close(self) -> None:
        try:
            self._fp.close()
        except Exception:
            pass


class YtdlpSilentLogger:
    """Logger cho yt-dlp để không in rác ra stdout/stderr."""

    def __init__(self, log: LogWriter):
        self.log = log
        self.last_error: str = ""

    def debug(self, msg: str) -> None:
        if not msg.startswith("[debug] "):
            self.log.write(f"[yt-dlp] {msg}")

    def info(self, msg: str) -> None:
        self.log.write(f"[yt-dlp] {msg}")

    def warning(self, msg: str) -> None:
        self.log.write(f"[yt-dlp WARN] {msg}")

    def error(self, msg: str) -> None:
        self.last_error = msg
        self.log.write(f"[yt-dlp ERROR] {msg}")


def decode_input(raw_input: str, input_b64: str) -> str:
    """Giải mã --input-b64 (ưu tiên để tránh lỗi shell quoting) hoặc dùng --input trực tiếp."""
    if input_b64:
        padded = input_b64.strip()
        padded += "=" * (-len(padded) % 4)
        try:
            return base64.b64decode(padded).decode("utf-8", errors="replace")
        except Exception:
            return input_b64
    return raw_input or ""


def extract_url(raw_text: str) -> Optional[str]:
    """
    Trích xuất URL đầu tiên từ văn bản bất kỳ.
    Chỉ khớp ký tự URL ASCII hợp lệ để không nuốt chữ Hán/emoji dính sát sau link Douyin/Xiaohongshu.
    """
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    match = re.search(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+", cleaned)
    if not match:
        return None
    url = match.group(0).rstrip(".,;:!?\"')]}")
    return url or None


def is_valid_cookie_file(path: Path) -> bool:
    """Kiểm tra file cookie có tồn tại và chứa ít nhất 1 dòng cookie thật (bao gồm #HttpOnly_)."""
    if not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fp:
            for line in fp:
                stripped = line.strip()
                if stripped and (not stripped.startswith("#") or stripped.startswith("#HttpOnly_")):
                    return True
    except Exception:
        return False
    return False


def find_cookie_file(url: str, log: LogWriter) -> Optional[Path]:
    """
    Tìm file cookie phù hợp theo domain:
    1. Ưu tiên file riêng theo nền tảng (vd: cookies/instagram.txt, cookies/douyin.txt)
    2. Fallback sang file tổng cookies/cookies.txt
    """
    COOKIE_DIR.mkdir(parents=True, exist_ok=True)
    host = (urlparse(url).hostname or "").lower()

    for domains, filename in DOMAIN_COOKIE_MAP:
        if any(host == d or host.endswith("." + d) for d in domains):
            candidate = COOKIE_DIR / filename
            if is_valid_cookie_file(candidate):
                log.write(f"Using domain cookie: {candidate}")
                return candidate

    fallback = COOKIE_DIR / "cookies.txt"
    if is_valid_cookie_file(fallback):
        log.write(f"Using fallback cookie: {fallback}")
        return fallback

    log.write("No valid cookie file found; proceeding anonymously.")
    return None


def get_last_update_age() -> float:
    """Trả về số giây kể từ lần update gần nhất (rất lớn nếu chưa từng update)."""
    if not UPDATE_STAMP.is_file():
        return float("inf")
    try:
        ts = float(UPDATE_STAMP.read_text(encoding="utf-8").strip())
        return max(0.0, time.time() - ts)
    except Exception:
        return float("inf")


def mark_updated_at(timestamp: Optional[int] = None) -> None:
    ts = int(time.time()) if timestamp is None else int(timestamp)
    UPDATE_STAMP.parent.mkdir(parents=True, exist_ok=True)
    UPDATE_STAMP.write_text(str(ts), encoding="utf-8")


def mark_updated_now() -> None:
    mark_updated_at(int(time.time()))


def has_required_packages() -> bool:
    """Kiểm tra nhanh cả yt_dlp và gallery_dl đã được cài đặt chưa."""
    return (
        importlib.util.find_spec("yt_dlp") is not None
        and importlib.util.find_spec("gallery_dl") is not None
    )


def self_update_script(log: LogWriter) -> bool:
    """
    Tải bản ryo_video.py mới nhất từ GitHub Raw, kiểm tra cú pháp trước khi thay thế atomic.
    """
    if not SELF_UPDATE_URL:
        return False
    log.write(f"Checking script update from {SELF_UPDATE_URL}")
    try:
        req = urllib.request.Request(
            SELF_UPDATE_URL,
            headers={"User-Agent": "RyoVideo-iOS-Updater/1.0"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            if getattr(resp, "status", 200) != 200:
                log.write(f"Script update skipped: HTTP {resp.status}")
                return False
            content = resp.read().decode("utf-8")
        if "def run_download(" not in content or "SELF_UPDATE_URL" not in content:
            log.write("Script update rejected: unexpected content")
            return False
        compile(content, "ryo_video.py", "exec")

        SCRIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = SCRIPT_PATH.with_suffix(".py.tmp")
        tmp_path.write_text(content, encoding="utf-8", newline="\n")
        os.replace(tmp_path, SCRIPT_PATH)
        log.write("Script ryo_video.py updated successfully.")
        return True
    except Exception as exc:
        log.write(f"Script self-update skipped ({exc})")
        return False


def clear_downloader_modules() -> None:
    """Xóa cache module yt_dlp / gallery_dl trong sys.modules để bản mới có hiệu lực ngay."""
    for mod_name in list(sys.modules.keys()):
        if (
            mod_name == "yt_dlp"
            or mod_name.startswith("yt_dlp.")
            or mod_name == "gallery_dl"
            or mod_name.startswith("gallery_dl.")
        ):
            sys.modules.pop(mod_name, None)
    importlib.invalidate_caches()


def upgrade_packages(log: LogWriter) -> bool:
    """
    Nâng cấp yt-dlp và gallery-dl qua os.system (chạy chuẩn qua ios_system trong a-Shell).
    """
    pip_log = BASE_DIR / "pip_update.log"
    cmd = (
        f"python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl "
        f"> {shlex.quote(str(pip_log))} 2>&1"
    )
    log.write(f"Running package upgrade: {cmd}")
    rc = os.system(cmd)
    if pip_log.is_file():
        try:
            tail = pip_log.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[-15:]
            for line in tail:
                log.write(f"[pip] {line}")
        except Exception:
            pass
    if rc == 0:
        clear_downloader_modules()
        log.write("Package upgrade completed successfully.")
        return True
    log.write(f"Package upgrade exited with code {rc}")
    return False


def perform_full_update(log: LogWriter) -> Tuple[bool, str]:
    """Cập nhật cả yt-dlp/gallery-dl và ryo_video.py; chỉ ghi .last_update khi pip thành công."""
    pkg_ok = upgrade_packages(log)
    self_update_script(log)
    if pkg_ok:
        mark_updated_now()
        try:
            import yt_dlp  # type: ignore
            import gallery_dl  # type: ignore
            ver = f"yt-dlp {yt_dlp.version.__version__}, gallery-dl {gallery_dl.__version__}"
        except Exception:
            ver = "yt-dlp & gallery-dl"
        return True, f"Đã cập nhật Ryo Video ({ver})."
    return False, "Không thể cập nhật yt-dlp/gallery-dl. Kiểm tra kết nối mạng và xem ryo_video/last.log."


def maybe_periodic_update(log: LogWriter) -> bool:
    """
    Đảm bảo thư viện đã cài và tự cập nhật định kỳ mỗi 7 ngày.
    Trả về True nếu đã thử nâng cấp trong lượt chạy này (tránh Self-Healing chạy pip đúp).
    """
    if not has_required_packages():
        log.write("Missing yt_dlp or gallery_dl; installing automatically...")
        if upgrade_packages(log):
            mark_updated_now()
        return True

    if not UPDATE_STAMP.is_file():
        if SCRIPT_PATH.is_file():
            mark_updated_at(int(SCRIPT_PATH.stat().st_mtime))
        else:
            return False

    if get_last_update_age() >= PERIODIC_UPDATE_INTERVAL:
        log.write("Periodic auto-update triggered (>= 7 days since last update).")
        perform_full_update(log)
        return True

    return False


def cleanup_old_outputs(keep_latest: int = 2) -> None:
    """Dọn các thư mục tải cũ để tiết kiệm bộ nhớ iPhone."""
    if not OUT_ROOT.exists():
        return
    dirs = sorted(
        [p for p in OUT_ROOT.iterdir() if p.is_dir()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old_dir in dirs[keep_latest:]:
        shutil.rmtree(old_dir, ignore_errors=True)


def allowed_exts_for_mode(mode: str) -> Set[str]:
    """Lọc đúng loại media theo mode để không đẩy file nhạc vào Save to Photo Album."""
    if mode == "audio":
        return AUDIO_EXTS
    return VIDEO_EXTS | IMAGE_EXTS


def list_media_files(directory: Path, mode: str) -> List[Path]:
    """Liệt kê tất cả file media hợp lệ theo mode trong thư mục output, sắp xếp ổn định."""
    allowed = allowed_exts_for_mode(mode)
    files: List[Path] = []
    if not directory.exists():
        return files
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix.lower() in allowed and path.stat().st_size > 0:
            files.append(path)
    return files


def convert_webp_if_needed(files: List[Path], log: LogWriter) -> List[Path]:
    """
    iOS Photos đôi khi lỗi khi lưu ảnh .webp từ Xiaohongshu/TikTok.
    Nếu có Pillow (built-in trong a-Shell bản full) thì chuyển ảnh .webp tĩnh sang .jpg.
    """
    converted: List[Path] = []
    pil_image = None
    for f in files:
        if f.suffix.lower() != ".webp":
            converted.append(f)
            continue
        try:
            if pil_image is None:
                from PIL import Image  # type: ignore
                pil_image = Image
            with pil_image.open(f) as im:
                if getattr(im, "is_animated", False):
                    log.write(f"Skip animated WEBP: {f.name}")
                    converted.append(f)
                    continue
                jpg_path = f.with_suffix(".jpg")
                if jpg_path.exists():
                    jpg_path = f.with_name(f"{f.stem}_webp.jpg")
                im.convert("RGB").save(jpg_path, "JPEG", quality=95)
            f.unlink(missing_ok=True)
            log.write(f"Converted WEBP -> JPG: {jpg_path.name}")
            converted.append(jpg_path)
        except Exception as exc:
            log.write(f"Skip WEBP convert ({exc}), keeping original: {f.name}")
            converted.append(f)
    return converted


def get_ytdlp_format(mode: str, has_ffmpeg: bool = True) -> str:
    """
    Ưu tiên H.264 (avc1) + AAC (m4a) trong container MP4 để lưu thẳng vào iOS Photos.
    Khi không có ffmpeg, chỉ chọn stream đơn đã ghép sẵn hình+tiếng (tránh tải video mất tiếng).
    """
    if mode == "audio":
        return "ba[ext=m4a]/ba/b"

    if not has_ffmpeg:
        if mode == "1080":
            return (
                "b[height<=1080][ext=mp4][vcodec^=avc1]/"
                "b[height<=1080][ext=mp4]/b[height<=1080]/b[ext=mp4]/best"
            )
        if mode == "720":
            return (
                "b[height<=720][ext=mp4][vcodec^=avc1]/"
                "b[height<=720][ext=mp4]/b[height<=720]/b[ext=mp4]/best"
            )
        return "b[ext=mp4][vcodec^=avc1]/b[ext=mp4]/best"

    if mode == "1080":
        return (
            "bv*[height<=1080][ext=mp4][vcodec^=avc1]+ba[ext=m4a]/"
            "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/"
            "b[height<=1080][ext=mp4]/"
            "bv*[height<=1080]+ba/b[height<=1080]/best"
        )
    if mode == "720":
        return (
            "bv*[height<=720][ext=mp4][vcodec^=avc1]+ba[ext=m4a]/"
            "bv*[height<=720][ext=mp4]+ba[ext=m4a]/"
            "b[height<=720][ext=mp4]/"
            "bv*[height<=720]+ba/b[height<=720]/best"
        )
    return (
        "bv*[ext=mp4][vcodec^=avc1]+ba[ext=m4a]/"
        "bv*[ext=mp4]+ba[ext=m4a]/"
        "b[ext=mp4]/"
        "bv*+ba/best"
    )


def _run_ytdlp_once(
    url: str,
    mode: str,
    out_dir: Path,
    cookie_file: Optional[Path],
    log: LogWriter,
    audio_codec: Optional[str] = "mp3",
) -> Tuple[List[Path], Optional[str]]:
    import yt_dlp  # type: ignore

    out_dir.mkdir(parents=True, exist_ok=True)
    logger = YtdlpSilentLogger(log)
    outtmpl = str(out_dir / "%(autonumber)02d_%(id)s.%(ext)s")
    has_ffmpeg = shutil.which("ffmpeg") is not None

    ydl_opts = {
        "outtmpl": outtmpl,
        "format": get_ytdlp_format(mode, has_ffmpeg=has_ffmpeg),
        "quiet": True,
        "no_warnings": False,
        "noprogress": True,
        "no_color": True,
        "noplaylist": True,
        "logger": logger,
        "retries": 3,
        "fragment_retries": 3,
    }

    if mode == "audio":
        if audio_codec and has_ffmpeg:
            pp = {
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_codec,
            }
            if audio_codec == "mp3":
                pp["preferredquality"] = "192"
            ydl_opts["postprocessors"] = [pp]
    else:
        if has_ffmpeg:
            ydl_opts["merge_output_format"] = "mp4"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegVideoRemuxer",
                    "preferedformat": "mp4",
                }
            ]

    if cookie_file:
        ydl_opts["cookiefile"] = str(cookie_file)

    log.write(f"Running yt-dlp (mode={mode}, has_ffmpeg={has_ffmpeg}, audio_codec={audio_codec}) on {url}")
    out_buf, err_buf = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
        if out_buf.getvalue().strip():
            log.write(f"[yt-dlp stdout] {out_buf.getvalue().strip()}")
        if err_buf.getvalue().strip():
            log.write(f"[yt-dlp stderr] {err_buf.getvalue().strip()}")
        files = list_media_files(out_dir, mode)
        if not files:
            downloaded_any = [p.name for p in out_dir.rglob("*") if p.is_file() and p.stat().st_size > 0]
            if downloaded_any:
                return [], f"Định dạng file tải về không tương thích với chế độ {mode}: {', '.join(downloaded_any[:3])}"
        return files, None
    except Exception as exc:
        if err_buf.getvalue().strip():
            log.write(f"[yt-dlp stderr] {err_buf.getvalue().strip()}")
        err_msg = str(exc) or logger.last_error
        log.write(f"yt-dlp failed: {err_msg}")
        return [], err_msg


def _should_retry_audio_fallback(err: Optional[str]) -> bool:
    """Không retry audio fallback nếu lỗi là auth/404/network/unsupported URL."""
    if not err:
        return True
    low = err.lower()
    return not any(k in low for k in NON_POSTPROCESS_ERROR_KEYWORDS)


def download_with_ytdlp(
    url: str,
    mode: str,
    out_dir: Path,
    cookie_file: Optional[Path],
    log: LogWriter,
) -> Tuple[List[Path], Optional[str]]:
    """Tải video / audio trực tiếp qua Python API của yt-dlp (in-process, an toàn trên iOS)."""
    try:
        import yt_dlp  # type: ignore  # noqa: F401
    except ImportError:
        return [], "ImportError: Chưa cài yt-dlp. Hãy chọn chế độ 'Cập nhật ngay' hoặc chạy install.sh trong a-Shell."

    has_ffmpeg = shutil.which("ffmpeg") is not None
    if mode != "audio":
        return _run_ytdlp_once(url, mode, out_dir / "ytdlp", cookie_file, log, audio_codec=None)

    first_codec = "mp3" if has_ffmpeg else None
    files, err = _run_ytdlp_once(
        url,
        mode,
        out_dir / ("audio_mp3" if has_ffmpeg else "audio_raw"),
        cookie_file,
        log,
        audio_codec=first_codec,
    )
    if files or not has_ffmpeg or not _should_retry_audio_fallback(err):
        return files, err

    # Chỉ fallback sang m4a / raw khi có ffmpeg và lỗi có khả năng từ postprocessor MP3
    log.write("Fallback audio: retrying with FFmpegExtractAudio (m4a)")
    files, err_m4a = _run_ytdlp_once(url, mode, out_dir / "audio_m4a", cookie_file, log, audio_codec="m4a")
    if files:
        return files, None

    log.write("Fallback audio: retrying without FFmpegExtractAudio (raw audio stream)")
    files, err_raw = _run_ytdlp_once(url, mode, out_dir / "audio_raw", cookie_file, log, audio_codec=None)
    if files:
        return files, None
    return [], err or err_m4a or err_raw


def download_with_gallery_dl(
    url: str,
    mode: str,
    out_dir: Path,
    cookie_file: Optional[Path],
    log: LogWriter,
) -> Tuple[List[Path], Optional[str]]:
    """
    Tải album ảnh / slideshow / carousel (TikTok Photo, Xiaohongshu, Instagram, Pinterest, X)
    bằng Python API của gallery-dl trên thư mục con cô lập riêng.
    """
    try:
        from gallery_dl import config as gdl_config  # type: ignore
        from gallery_dl import job as gdl_job  # type: ignore
    except ImportError:
        return [], "ImportError: Chưa cài gallery-dl. Hãy chọn chế độ 'Cập nhật ngay' hoặc chạy install.sh trong a-Shell."

    gdl_dir = out_dir / "gallery_dl"
    gdl_dir.mkdir(parents=True, exist_ok=True)

    log.write(f"Running gallery-dl on {url}")
    out_buf, err_buf = io.StringIO(), io.StringIO()
    try:
        gdl_config.clear()
        gdl_config.set(("extractor",), "base-directory", str(gdl_dir))
        gdl_config.set(("output",), "mode", "null")
        gdl_config.set(("output",), "progress", False)
        if cookie_file:
            gdl_config.set(("extractor",), "cookies", str(cookie_file))

        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            dl_job = gdl_job.DownloadJob(url)
            status = dl_job.run()

        out_text = out_buf.getvalue().strip()
        err_text = err_buf.getvalue().strip()
        if out_text:
            log.write(f"[gallery-dl stdout] {out_text}")
        if err_text:
            log.write(f"[gallery-dl stderr] {err_text}")

        files = list_media_files(gdl_dir, mode)
        files = convert_webp_if_needed(files, log)
        log.write(f"gallery-dl finished with status={status}, files={len(files)}")
        if files:
            return files, None

        err_lines = [line.strip() for line in err_text.splitlines() if line.strip()]
        detail = err_lines[-1] if err_lines else ""
        if isinstance(status, int) and (status & 16):
            auth_msg = f"Authentication error (gallery-dl status={status})"
            return [], f"{auth_msg}: {detail}" if detail else auth_msg
        if detail:
            return [], f"gallery-dl lỗi (status={status}): {detail}"
        return [], f"gallery-dl không tìm thấy media nào (status={status})"
    except Exception as exc:
        if err_buf.getvalue().strip():
            log.write(f"[gallery-dl stderr] {err_buf.getvalue().strip()}")
        log.write(f"gallery-dl failed: {exc}\n{traceback.format_exc()}")
        return [], str(exc)


def should_prefer_gallery_dl(url: str, mode: str) -> bool:
    if mode == "album":
        return True
    if mode == "audio":
        return False
    return any(re.search(pat, url, re.IGNORECASE) for pat in GALLERY_HINT_PATTERNS)


def attempt_download(
    url: str,
    mode: str,
    out_dir: Path,
    cookie_file: Optional[Path],
    log: LogWriter,
) -> Tuple[List[Path], Optional[str], Optional[str]]:
    """Thực hiện 1 lượt tải (primary + fallback giữa yt-dlp và gallery-dl với thư mục con riêng)."""
    files: List[Path] = []
    err_primary: Optional[str] = None
    err_fallback: Optional[str] = None

    if should_prefer_gallery_dl(url, mode):
        files, err_primary = download_with_gallery_dl(url, mode, out_dir, cookie_file, log)
        if not files and mode != "album":
            log.write("Fallback: gallery-dl empty -> trying yt-dlp")
            files, err_fallback = download_with_ytdlp(url, mode, out_dir, cookie_file, log)
    else:
        files, err_primary = download_with_ytdlp(url, mode, out_dir, cookie_file, log)
        if not files and mode != "audio":
            log.write("Fallback: yt-dlp empty -> trying gallery-dl (slideshow/album)")
            files, err_fallback = download_with_gallery_dl(url, mode, out_dir, cookie_file, log)

    return files, err_primary, err_fallback


def to_relative_shortcuts_path(path: Path) -> str:
    """
    Trả về đường dẫn tương đối tính từ $SHORTCUTS (dùng .resolve() để tránh lệch
    symlink /var vs /private/var trên iOS).
    """
    try:
        return path.resolve().relative_to(SHORTCUTS_DIR.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def write_result(lines: List[str]) -> None:
    """Ghi kết quả sạch ra $SHORTCUTS/ryo_video_result.txt và in ra stdout."""
    payload = "\n".join(lines)
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text(payload, encoding="utf-8")
    print(payload)


def format_error_line(reason: str) -> str:
    single_line = " ".join((reason or "").splitlines()).strip()
    return f"ERROR: {single_line or 'Không thể tải nội dung từ liên kết này.'}"


def run_download(raw_input: str, mode: str) -> int:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    COOKIE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ROOT.mkdir(parents=True, exist_ok=True)

    # Ghi sẵn lỗi mặc định vào RESULT_FILE để Get File của a-Shell luôn đọc được file nếu tiến trình crash giữa chừng
    RESULT_FILE.write_text(
        format_error_line("Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log"),
        encoding="utf-8",
    )

    log = LogWriter(LOG_FILE)
    try:
        log.write(f"Start Ryo Video | raw_mode={mode!r} | shortcuts_dir={SHORTCUTS_DIR}")

        try:
            mode = normalize_mode(mode)
        except ValueError as exc:
            log.write(f"Invalid mode: {exc}")
            write_result([format_error_line(str(exc))])
            return 1

        # Chế độ cập nhật thủ công 1 chạm từ menu Shortcut
        if mode == "update":
            ok, msg = perform_full_update(log)
            if ok:
                write_result([f"OK: {msg}"])
                return 0
            write_result([format_error_line(msg)])
            return 1

        url = extract_url(raw_input)
        if not url:
            write_result([format_error_line("Không tìm thấy đường link hợp lệ trong nội dung bạn chia sẻ hoặc clipboard.")])
            return 1

        # Đảm bảo đã cài thư viện & tự cập nhật định kỳ mỗi 7 ngày
        upgrade_attempted = maybe_periodic_update(log)

        log.write(f"Extracted URL: {url}")
        cleanup_old_outputs(keep_latest=2)

        run_id = f"{time.strftime('%Y%m%d_%H%M%S')}_{os.getpid()}"
        out_dir = OUT_ROOT / run_id
        out_dir.mkdir(parents=True, exist_ok=True)

        cookie_file = find_cookie_file(url, log)
        files, err_primary, err_fallback = attempt_download(url, mode, out_dir, cookie_file, log)

        # Self-Healing: nếu tải thất bại do đổi API (quá cooldown 6h) hoặc thiếu thư viện (ImportError)
        if not files and not upgrade_attempted:
            combined_low = f"{err_primary or ''} {err_fallback or ''}".lower()
            is_missing_pkg = "importerror" in combined_low
            is_auth_err = any(k in combined_low for k in AUTH_ERROR_KEYWORDS)
            should_heal = is_missing_pkg or (not is_auth_err and get_last_update_age() >= SELF_HEAL_COOLDOWN)
            if should_heal:
                log.write("Self-healing triggered: upgrading downloader packages and retrying once...")
                if upgrade_packages(log):
                    self_update_script(log)
                    mark_updated_now()
                    retry_dir = OUT_ROOT / f"{run_id}_retry"
                    retry_dir.mkdir(parents=True, exist_ok=True)
                    files, err_p2, err_f2 = attempt_download(url, mode, retry_dir, cookie_file, log)
                    if not files:
                        err_primary = err_p2 or err_primary
                        err_fallback = err_f2 or err_fallback

        if not files:
            reason = err_primary or err_fallback or "Không thể tải nội dung từ liên kết này."
            combined_err = f"{err_primary or ''} {err_fallback or ''}".lower()
            if any(k in combined_err for k in AUTH_ERROR_KEYWORDS):
                reason += " (Gợi ý: thêm file cookie vào On My iPhone > a-Shell > ryo_video > cookies)"
            write_result([format_error_line(reason)])
            return 1

        rel_paths = [to_relative_shortcuts_path(f) for f in files]
        for rel in rel_paths:
            log.write(f"OUTPUT: {rel}")
        write_result(rel_paths)
        return 0
    except Exception as exc:
        log.write(f"Unhandled error: {traceback.format_exc()}")
        write_result([format_error_line(f"Lỗi không xác định: {exc}")])
        return 1
    finally:
        log.close()


VALID_MODES = ("best", "1080", "720", "audio", "album", "update")


def normalize_mode(raw_mode: str) -> str:
    """Cho phép truyền 'best' hoặc 'best - Video tốt nhất' từ List của Apple Shortcuts."""
    cleaned = (raw_mode or "").strip().lower()
    if not cleaned:
        return "best"
    token = re.split(r"[\s\-–—]+", cleaned, maxsplit=1)[0]
    if token not in VALID_MODES:
        raise ValueError(
            f"Chế độ không hợp lệ: {raw_mode!r}. Hợp lệ: {', '.join(VALID_MODES)}"
        )
    return token


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ryo Video local downloader for iOS a-Shell")
    parser.add_argument(
        "--mode",
        default="best",
        help="Chế độ: best, 1080, 720, audio (MP3/M4A), album (nhiều ảnh/slideshow), update (cập nhật ngay)",
    )
    parser.add_argument(
        "--input",
        dest="raw_input",
        default="",
        help="URL hoặc đoạn text chứa URL từ Share Sheet / Clipboard",
    )
    parser.add_argument(
        "--input-b64",
        dest="input_b64",
        default="",
        help="Chuỗi URL/text mã hóa Base64 (khuyên dùng từ Apple Shortcuts để tránh lỗi shell quoting)",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    decoded = decode_input(args.raw_input, args.input_b64)
    return run_download(decoded, args.mode)


if __name__ == "__main__":
    sys.exit(main())
