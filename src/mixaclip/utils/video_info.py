"""
Video Information and Quality Auto-Matching Utility for MixaClip.
Detects source video resolution and frame rate, matching export quality to source quality.
"""

import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Optional, Tuple

def find_ffprobe() -> str:
    """Find ffprobe binary in bin/ or system PATH."""
    root = Path(__file__).resolve().parent.parent.parent.parent
    local_bin = root / "bin" / "ffmpeg" / "bin" / "ffprobe.exe"
    if local_bin.exists():
        return str(local_bin)
    
    clipper_bin = root / "clipper-tool" / "ffmpeg" / "bin" / "ffprobe.exe"
    if clipper_bin.exists():
        return str(clipper_bin)
        
    system_bin = shutil.which("ffprobe")
    if system_bin:
        return system_bin
    return ""

def probe_video(video_path: Path) -> Dict[str, any]:
    """
    Extract video width, height, and fps using ffprobe (fallback to PyAV).
    """
    p = Path(video_path)
    if not p.exists():
        raise FileNotFoundError(f"Video file not found: {p}")

    ffprobe = find_ffprobe()
    if ffprobe:
        try:
            cmd = [
                ffprobe,
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=width,height,avg_frame_rate,r_frame_rate",
                "-of", "json",
                str(p)
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
            data = json.loads(res.stdout)
            stream = data["streams"][0]
            width = int(stream["width"])
            height = int(stream["height"])

            # Calculate FPS
            fps_str = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "30/1"
            if "/" in fps_str:
                num, den = fps_str.split("/")
                fps = round(float(num) / float(den)) if float(den) != 0 else 30
            else:
                fps = round(float(fps_str))

            return {
                "width": width,
                "height": height,
                "fps": max(1, fps)
            }
        except Exception:
            pass

    # Fallback to PyAV if available
    try:
        import av
        with av.open(str(p)) as container:
            stream = container.streams.video[0]
            fps = round(float(stream.average_rate)) if stream.average_rate else 30
            return {
                "width": stream.width,
                "height": stream.height,
                "fps": max(1, fps)
            }
    except Exception as e:
        raise RuntimeError(f"Could not probe video {video_path}: {e}")

def get_matching_vertical_profile(source_width: int, source_height: int, source_fps: int) -> Tuple[int, int, int]:
    """
    Maps source video quality to an equivalent 9:16 vertical export format:
    - 1920x1080 @ 60fps -> 1080x1920 @ 60fps
    - 1280x720 @ 30fps  -> 720x1280 @ 30fps
    - 3840x2160 @ 60fps -> 2160x3840 @ 60fps
    - Any custom landscape (W > H): canvas width = H, canvas height = round(H * 16 / 9)
    - If already vertical (H >= W): canvas width = W, canvas height = H
    """
    # If source is horizontal / landscape (W > H)
    if source_width > source_height:
        target_w = source_height
        target_h = int(round((source_height * 16) / 9))
        # Ensure dimensions are even numbers for H.264
        if target_w % 2 != 0:
            target_w += 1
        if target_h % 2 != 0:
            target_h += 1
    else:
        target_w = source_width
        target_h = source_height

    return target_w, target_h, source_fps
