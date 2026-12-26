import json
import logging
import mimetypes
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError


ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DEFAULT_DOWNLOAD_DIR = Path.home() / "Downloads" / "YT Downloads"
if os.name == "nt":
    SETTINGS_ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
elif sys.platform == "darwin":
    SETTINGS_ROOT = Path.home() / "Library" / "Application Support"
else:
    SETTINGS_ROOT = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
SETTINGS_FILE = SETTINGS_ROOT / "Yonder" / "settings.json"
HOST = "127.0.0.1"
PORT = 8765
QUALITY_HEIGHTS = (2160, 1440, 1080, 720, 480, 360)
ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
}

try:
    import imageio_ffmpeg
except ImportError:
    imageio_ffmpeg = None

FFMPEG_PATH = shutil.which("ffmpeg")
if FFMPEG_PATH is None and imageio_ffmpeg is None and __name__ == "__main__" and not getattr(sys, "frozen", False):
    print("FFmpeg is missing. Installing the bundled FFmpeg dependency...")
    try:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
            check=True,
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "Could not install bundled FFmpeg. Check your internet connection and try again."
        ) from error
    import imageio_ffmpeg

if FFMPEG_PATH is None and imageio_ffmpeg is not None:
    FFMPEG_PATH = imageio_ffmpeg.get_ffmpeg_exe()

FFMPEG_AVAILABLE = FFMPEG_PATH is not None


def validate_download_directory(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Choose a download folder.")
    try:
        directory = Path(value).expanduser().resolve(strict=True)
        if not directory.is_dir():
            raise ValueError("The selected download location is not a folder.")
        with tempfile.TemporaryFile(dir=str(directory)):
            pass
    except ValueError:
        raise
    except (OSError, RuntimeError) as error:
        raise ValueError(f"The selected folder is not writable: {error}") from error
    return directory


def choose_download_directory(initial_directory):
    if sys.platform == "darwin":
        initial_path = str(initial_directory).replace("\\", "\\\\").replace('"', '\\"')
        script = (
            f'set initialFolder to POSIX file "{initial_path}" as alias\n'
            "POSIX path of (choose folder default location initialFolder "
            'with prompt "Choose a download folder")'
        )
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            if "(-128)" in result.stderr or "User canceled" in result.stderr:
                return ""
            raise RuntimeError(result.stderr.strip() or "macOS could not open the folder picker.")
        return result.stdout.strip()

    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    try:
        root.attributes("-topmost", True)
        return filedialog.askdirectory(
            parent=root,
            title="Choose a download folder",
            initialdir=str(initial_directory),
            mustexist=True,
        )
    finally:
        root.destroy()


def validate_youtube_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError("Enter a valid YouTube video or playlist URL.")
    parsed = urlparse(value.strip())
    if parsed.scheme not in ("http", "https") or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Please enter a YouTube or youtu.be URL.")
    return value.strip()


def format_selector(quality):
    if not FFMPEG_AVAILABLE:
        if quality == "best":
            return "best"
        if not re.fullmatch(r"\d{3,4}", str(quality)):
            raise ValueError("Choose a valid video quality.")
        height = int(quality)
        if height not in QUALITY_HEIGHTS:
            raise ValueError("Choose a valid video quality.")
        return f"best[height<={height}]/best"
    if quality == "best":
        return "bestvideo+bestaudio/best"
    if not re.fullmatch(r"\d{3,4}", str(quality)):
        raise ValueError("Choose a valid video quality.")
    height = int(quality)
    if height not in QUALITY_HEIGHTS:
        raise ValueError("Choose a valid video quality.")
    return (
        f"bestvideo[height<={height}]+bestaudio/"
        f"best[height<={height}]/bestvideo+bestaudio/best"
    )


def metadata_options(ignore_playlists):
    return {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": bool(ignore_playlists),
        "extract_flat": False,
    }


def format_size(fmt, duration):
    size = fmt.get("filesize") or fmt.get("filesize_approx")
    if size:
        return int(size)
    bitrate = fmt.get("tbr")
    if bitrate and duration:
        return int(float(bitrate) * float(duration) * 125)
    return None


def estimate_video_size(info, quality):
    if not isinstance(info, dict):
        return None
    formats = info.get("formats") or []
    duration = info.get("duration")
    target_height = None if quality == "best" else int(quality)
    if not FFMPEG_AVAILABLE:
        combined = [
            item for item in formats
            if item.get("vcodec") not in (None, "none")
            and item.get("acodec") not in (None, "none")
            and (target_height is None or not item.get("height") or item["height"] <= target_height)
        ]
        combined.sort(key=lambda item: (item.get("height") or 0, item.get("tbr") or 0))
        return format_size(combined[-1], duration) if combined else format_size(info, duration)

    videos = [
        item for item in formats
        if item.get("vcodec") not in (None, "none")
        and (target_height is None or not item.get("height") or item["height"] <= target_height)
    ]
    audios = [
        item for item in formats
        if item.get("acodec") not in (None, "none")
        and item.get("vcodec") == "none"
    ]
    videos.sort(key=lambda item: (item.get("height") or 0, item.get("tbr") or 0))
    audios.sort(key=lambda item: item.get("abr") or item.get("tbr") or 0)

    video_size = format_size(videos[-1], duration) if videos else None
    audio_size = format_size(audios[-1], duration) if audios else None
    if video_size is not None and audio_size is not None:
        return video_size + audio_size

    combined = [
        item for item in formats
        if item.get("vcodec") not in (None, "none")
        and item.get("acodec") not in (None, "none")
        and (target_height is None or not item.get("height") or item["height"] <= target_height)
    ]
    combined.sort(key=lambda item: (item.get("height") or 0, item.get("tbr") or 0))
    if combined:
        return format_size(combined[-1], duration)

    return format_size(info, duration)


def available_qualities(info, entries=None):
    formats = info.get("formats") or []
    if not formats and entries:
        formats = next(
            (entry.get("formats") for entry in entries if entry.get("formats")),
            [],
        )
    heights = [
        item.get("height")
        for item in formats
        if item.get("vcodec") not in (None, "none")
        and (FFMPEG_AVAILABLE or item.get("acodec") not in (None, "none"))
        and item.get("height")
    ]
    if not heights:
        return [{"value": "best", "label": "Best available"}]
    maximum = max(heights)
    choices = [{"value": "best", "label": f"Best available · up to {maximum}p"}]
    choices.extend(
        {"value": str(height), "label": f"{height}p"}
        for height in QUALITY_HEIGHTS
        if height <= maximum
        and any(available_height <= height for available_height in heights)
    )
    return choices


def playlist_entries(info):
    entries = info.get("entries")
    if entries is None:
        return []
    return [entry for entry in entries if entry]


def describe_info(info, quality="best"):
    entries = playlist_entries(info)
    is_playlist = bool(entries) or info.get("_type") == "playlist"
    title = info.get("title") or "YouTube video"
    if is_playlist:
        sizes = [estimate_video_size(entry, quality) for entry in entries]
        known_sizes = [size for size in sizes if size is not None]
        estimated_bytes = sum(known_sizes) if known_sizes else None
        estimate_complete = len(known_sizes) == len(entries) and bool(entries)
    else:
        estimated_bytes = estimate_video_size(info, quality)
        estimate_complete = estimated_bytes is not None
    return {
        "title": title,
        "thumbnail": info.get("thumbnail"),
        "duration": info.get("duration"),
        "isPlaylist": is_playlist,
        "playlistCount": len(entries),
        "estimatedBytes": estimated_bytes,
        "estimateComplete": estimate_complete,
        "qualities": available_qualities(info, entries),
    }


class DownloadManager:
    def __init__(self):
        self.lock = threading.RLock()
        self.jobs = {}
        self.pending = []
        self.max_concurrent = 2
        self.active = 0
        self.download_directory = DEFAULT_DOWNLOAD_DIR
        try:
            settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            saved_directory = settings.get("downloadDirectory")
            if saved_directory:
                self.download_directory = validate_download_directory(saved_directory)
        except FileNotFoundError:
            pass
        except (OSError, json.JSONDecodeError, ValueError) as error:
            logging.warning("Could not load saved download folder: %s", error)

    def set_concurrency(self, value):
        try:
            value = int(value)
        except (ValueError, TypeError):
            raise ValueError("Choose between 1 and 5 simultaneous downloads.")
        if value < 1 or value > 5:
            raise ValueError("Choose between 1 and 5 simultaneous downloads.")
        with self.lock:
            self.max_concurrent = value
            self._dispatch_locked()
        return value

    def set_download_directory(self, value):
        directory = validate_download_directory(value)
        settings = {"downloadDirectory": str(directory)}
        with self.lock:
            try:
                SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
                temporary_file = SETTINGS_FILE.with_suffix(".tmp")
                temporary_file.write_text(json.dumps(settings), encoding="utf-8")
                temporary_file.replace(SETTINGS_FILE)
            except OSError as error:
                raise ValueError(f"Could not save the download folder setting: {error}") from error
            self.download_directory = directory
        return str(directory)

    def add(self, url, ignore_playlists, quality):
        job_id = uuid.uuid4().hex[:12]
        with self.lock:
            self.jobs[job_id] = {
                "id": job_id,
                "url": url,
                "ignorePlaylists": ignore_playlists,
                "quality": quality,
                "downloadDirectory": str(self.download_directory),
                "title": "Preparing download",
                "currentTitle": "",
                "status": "queued",
                "progress": 0,
                "downloadedBytes": 0,
                "totalBytes": None,
                "eta": None,
                "error": None,
            }
            self.pending.append(job_id)
            self._dispatch_locked()
            return dict(self.jobs[job_id])

    def _dispatch_locked(self):
        while self.pending and self.active < self.max_concurrent:
            job_id = self.pending.pop(0)
            self.active += 1
            self.jobs[job_id]["status"] = "downloading"
            threading.Thread(
                target=self._run_job,
                args=(job_id,),
                daemon=True,
            ).start()

    def _progress_hook(self, job_id, data):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["status"] != "downloading":
                return
            if data.get("status") == "downloading":
                downloaded = data.get("downloaded_bytes") or 0
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                job["downloadedBytes"] = downloaded
                job["totalBytes"] = total
                job["eta"] = data.get("eta")
                job["currentTitle"] = (
                    data.get("info_dict", {}).get("title") or job["title"]
                )
                if total:
                    job["progress"] = min(99, int(downloaded * 100 / total))
            elif data.get("status") == "finished":
                job["progress"] = max(job["progress"], 99)

    def _run_job(self, job_id):
        with self.lock:
            job = self.jobs[job_id]
            url = job["url"]
            ignore_playlists = job["ignorePlaylists"]
            quality = job["quality"]
            download_directory = job["downloadDirectory"]
        options = {
            "format": format_selector(quality),
            "outtmpl": str(Path(download_directory) / "%(title).180B [%(id)s].%(ext)s"),
            "noplaylist": ignore_playlists,
            "quiet": True,
            "no_warnings": True,
            "progress_hooks": [lambda data: self._progress_hook(job_id, data)],
            "continuedl": True,
            "retries": 3,
        }
        if FFMPEG_PATH:
            options["ffmpeg_location"] = FFMPEG_PATH
        try:
            with YoutubeDL(options) as downloader:
                details = downloader.extract_info(url, download=True)
            with self.lock:
                job = self.jobs[job_id]
                job["title"] = details.get("title") or job["title"]
                job["currentTitle"] = job["title"]
                job["status"] = "complete"
                job["progress"] = 100
        except Exception as error:
            logging.exception("Download job %s failed", job_id)
            with self.lock:
                job = self.jobs[job_id]
                job["status"] = "failed"
                message = str(error) or "The download failed."
                if "ffmpeg" in message.lower():
                    message = (
                        "This video quality needs FFmpeg to combine video and audio. "
                        "Install FFmpeg, add it to PATH, and restart Yonder."
                    )
                elif not FFMPEG_AVAILABLE and "requested format is not available" in message.lower():
                    message = (
                        "This video has no single-file format available. "
                        "Install FFmpeg and restart Yonder to download it."
                    )
                job["error"] = message
        finally:
            with self.lock:
                self.active -= 1
                self._dispatch_locked()

    def list_jobs(self):
        with self.lock:
            return [dict(job) for job in reversed(list(self.jobs.values()))]

    def settings(self):
        with self.lock:
            return {
                "concurrency": self.max_concurrent,
                "downloadDirectory": str(self.download_directory),
                "ffmpegAvailable": FFMPEG_AVAILABLE,
                "folderPickerAvailable": True,
            }


MANAGER = DownloadManager()


class LocalHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class RequestHandler(BaseHTTPRequestHandler):
    server_version = "YTDownloader/1.0"

    def log_message(self, message, *args):
        logging.info("%s - %s", self.address_string(), message % args)

    def send_json(self, payload, status=200):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > 1024 * 1024:
            raise ValueError("The request body is empty or too large.")
        try:
            return json.loads(self.rfile.read(length))
        except json.JSONDecodeError:
            raise ValueError("The request must contain valid JSON.")

    def do_GET(self):
        if self.path == "/api/jobs":
            self.send_json({"jobs": MANAGER.list_jobs()})
            return
        if self.path == "/api/settings":
            self.send_json(MANAGER.settings())
            return
        requested = self.path.split("?", 1)[0]
        if requested == "/":
            requested = "/index.html"
        if requested not in ("/index.html", "/styles.css", "/app.js"):
            self.send_error(404)
            return
        file_path = ROOT / requested.lstrip("/")
        try:
            content = file_path.read_bytes()
        except OSError:
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        try:
            body = self.read_json()
            if self.path == "/api/info":
                url = validate_youtube_url(body.get("url"))
                ignore_playlists = bool(body.get("ignorePlaylists", True))
                quality = body.get("quality", "best")
                format_selector(quality)
                with YoutubeDL(metadata_options(ignore_playlists)) as downloader:
                    info = downloader.extract_info(url, download=False)
                self.send_json(describe_info(info, quality))
                return
            if self.path == "/api/jobs":
                url = validate_youtube_url(body.get("url"))
                ignore_playlists = bool(body.get("ignorePlaylists", True))
                quality = body.get("quality", "best")
                format_selector(quality)
                job = MANAGER.add(url, ignore_playlists, quality)
                self.send_json({"job": job}, 202)
                return
            if self.path == "/api/settings":
                concurrency = MANAGER.set_concurrency(body.get("concurrency"))
                self.send_json({"concurrency": concurrency})
                return
            if self.path == "/api/browse":
                with MANAGER.lock:
                    initial_directory = MANAGER.download_directory
                selected_directory = choose_download_directory(initial_directory)
                if not selected_directory:
                    self.send_json({"cancelled": True})
                    return
                download_directory = MANAGER.set_download_directory(selected_directory)
                self.send_json({"cancelled": False, "downloadDirectory": download_directory})
                return
            self.send_error(404)
        except ValueError as error:
            self.send_json({"error": str(error)}, 400)
        except DownloadError as error:
            self.send_json({"error": str(error)}, 422)
        except Exception as error:
            logging.exception("Request failed")
            self.send_json({"error": str(error) or "The request failed."}, 500)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    DEFAULT_DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    try:
        server = LocalHTTPServer((HOST, PORT), RequestHandler)
    except OSError as error:
        raise SystemExit(
            f"Another Yonder server is already using http://{HOST}:{PORT}. "
            "Close its console window before starting Yonder again."
        ) from error
    print(f"YT Downloader is ready at http://{HOST}:{PORT}")
    webbrowser.open(f"http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping YT Downloader...")
    finally:
        server.server_close()
