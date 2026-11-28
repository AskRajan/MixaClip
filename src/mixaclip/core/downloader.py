"""
Downloader module for MixaClip.
Wraps yt-dlp to download footage into storage/downloads/ with quality selection.
"""

import sys
import shutil
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
DOWNLOADS_DIR = ROOT_DIR / "storage" / "downloads"
BIN_YTDLP = ROOT_DIR / "bin" / "yt-dlp.exe"

def find_ytdlp() -> str:
    if BIN_YTDLP.exists():
        return str(BIN_YTDLP)
    legacy = ROOT_DIR / "YT-Downloader" / "yt-dlp.exe"
    if legacy.exists():
        return str(legacy)
    system_ytdlp = shutil.which("yt-dlp")
    if system_ytdlp:
        return system_ytdlp
    return sys.executable + " -m yt_dlp"

def download_video(url: str, output_dir: Path = DOWNLOADS_DIR, quality: str = "auto") -> Path:
    import json
    output_dir.mkdir(parents=True, exist_ok=True)
    ytdlp = find_ytdlp()

    # Format string based on requested quality
    if quality in ["auto", "best"]:
        fmt = "bestvideo+bestaudio/best"
    elif quality == "1080p60":
        fmt = "bestvideo[height<=1080][fps>=50]+bestaudio/best[height<=1080]"
    elif quality == "1080p":
        fmt = "bestvideo[height<=1080]+bestaudio/best[height<=1080]"
    elif quality == "720p":
        fmt = "bestvideo[height<=720]+bestaudio/best[height<=720]"
    else:  # default 720p30 / fast
        fmt = "bestvideo[height<=720][fps<=30]+bestaudio/best[height<=720]"

    out_tmpl = str(output_dir / "%(title)s [%(id)s].%(ext)s")
    cmd = [
        ytdlp,
        "-f", fmt,
        "--merge-output-format", "mp4",
        "-o", out_tmpl,
        url
    ]

    print(f"Downloading {url} to {output_dir} (Quality: {quality})...")
    subprocess.check_call(cmd)
    
    # Return downloaded mp4 files and save metadata
    mp4s = sorted(output_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    if mp4s:
        latest = mp4s[0]
        try:
            from mixaclip.utils.video_info import probe_video, get_matching_vertical_profile
            info = probe_video(latest)
            vw, vh, vfps = get_matching_vertical_profile(info["width"], info["height"], info["fps"])
            meta = {
                "source_file": str(latest),
                "source_width": info["width"],
                "source_height": info["height"],
                "source_fps": info["fps"],
                "export_width": vw,
                "export_height": vh,
                "export_fps": vfps
            }
            with open(output_dir / "latest_video_info.json", "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2)
            print(f"[*] Detected video quality: {info['width']}x{info['height']} @ {info['fps']}fps -> Auto export set to: {vw}x{vh} @ {vfps}fps")
        except Exception as e:
            print(f"[!] Warning: Could not write video info: {e}")
        return latest
    return output_dir
