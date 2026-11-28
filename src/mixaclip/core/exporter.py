"""
Native FFmpeg Ultra-Fast Compositor & Exporter for MixaClip.
Exports vertical shorts directly into storage/output/Project_X/.
"""

import json
import re
import subprocess
import time
from pathlib import Path
from mixaclip.utils.system_check import find_ffmpeg
from mixaclip.templates.split_screen import generate_split_screen_ass, get_split_screen_filtergraph

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_OUTPUT_BASE = ROOT_DIR / "storage" / "output"
CLIPS_DIR = ROOT_DIR / "clipper-tool" / "public" / "clips"

def get_next_project_dir(output_base: Path = DEFAULT_OUTPUT_BASE) -> Path:
    output_base.mkdir(parents=True, exist_ok=True)
    existing = [d for d in output_base.iterdir() if d.is_dir() and d.name.startswith("Project_")]
    if not existing:
        next_dir = output_base / "Project_1"
    else:
        indices = []
        for d in existing:
            m = re.search(r'Project_(\d+)', d.name)
            if m:
                indices.append(int(m.group(1)))
        next_idx = max(indices) + 1 if indices else 1
        next_dir = output_base / f"Project_{next_idx}"
    next_dir.mkdir(parents=True, exist_ok=True)
    return next_dir

def export_clips(moments_file: Path, project_dir: Path = None, width=None, height=None, fps=None, template=1, source_video: Path = None):
    ffmpeg_bin = find_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("FFmpeg binary not found. Please install FFmpeg or place in bin/ffmpeg/bin/.")

    with open(moments_file, "r", encoding="utf-8") as f:
        moments = json.load(f)

    if project_dir is None:
        project_dir = get_next_project_dir()
    project_dir.mkdir(parents=True, exist_ok=True)

    # Auto-detect source video quality if width, height, or fps not explicitly provided
    detected_w, detected_h, detected_fps = None, None, None
    try:
        from mixaclip.utils.video_info import probe_video, get_matching_vertical_profile
        candidate_video = source_video

        # Check latest_video_info.json in storage/downloads or cache
        if not candidate_video:
            latest_info_path = ROOT_DIR / "storage" / "downloads" / "latest_video_info.json"
            if latest_info_path.exists():
                with open(latest_info_path, "r", encoding="utf-8") as vf:
                    meta = json.load(vf)
                    detected_w = meta.get("export_width")
                    detected_h = meta.get("export_height")
                    detected_fps = meta.get("export_fps")
                    src_f = meta.get("source_file")
                    if src_f and Path(src_f).exists():
                        candidate_video = Path(src_f)
                    print(f"[*] Auto-detected export settings from source metadata: {detected_w}x{detected_h} @ {detected_fps}fps")

        # Always check most recent mp4 in storage/downloads if candidate_video still None
        if not candidate_video:
            dl_dir = ROOT_DIR / "storage" / "downloads"
            mp4s = sorted(dl_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
            if mp4s:
                candidate_video = mp4s[0]

        # Probe candidate video directly if dimensions not detected yet
        if (detected_w is None or detected_h is None or detected_fps is None) and candidate_video and Path(candidate_video).exists():
            vinfo = probe_video(Path(candidate_video))
            detected_w, detected_h, detected_fps = get_matching_vertical_profile(vinfo["width"], vinfo["height"], vinfo["fps"])
            print(f"[*] Probed source video ({candidate_video}): {vinfo['width']}x{vinfo['height']} @ {vinfo['fps']}fps -> Exporting at matching {detected_w}x{detected_h} @ {detected_fps}fps")
    except Exception as e:
        print(f"[!] Info auto-detection note: {e}")

    # Fallback to defaults only if neither specified nor detected
    width = width if width is not None else (detected_w if detected_w is not None else 720)
    height = height if height is not None else (detected_h if detected_h is not None else 1280)
    fps = fps if fps is not None else (detected_fps if detected_fps is not None else 30)

    print("================================================================")
    print("       MIXA-CLIP ULTRA-FAST DIRECT FFMPEG PIPELINE              ")
    print("================================================================")
    print(f"Target Output Folder: {project_dir}")
    print(f"Resolution: {width}x{height} @ {fps}fps | Template: {template}\n")

    face_h = int(height * 0.30)
    game_h = height - face_h

    total_time = 0.0
    exported_files = []

    # Temporary directory for ASS files
    temp_ass_dir = project_dir / ".temp_ass"
    temp_ass_dir.mkdir(parents=True, exist_ok=True)

    for idx, m in enumerate(moments, start=1):
        hook = m.get("hook_heading", f"MOMENT {idx}")
        start_time = m.get("start_time", 0.0)
        duration = m.get("duration_seconds", 28.0)
        face_in = CLIPS_DIR / f"clip{idx}_face.mp4"
        game_in = CLIPS_DIR / f"clip{idx}_game.mp4"

        ass_file = temp_ass_dir / f"clip{idx}.ass"
        out_file = project_dir / f"clip_0{idx}_{width}p{fps}.mp4"

        generate_split_screen_ass(m, ass_file, width=width, height=height)

        if face_in.exists() and game_in.exists():
            filtergraph = get_split_screen_filtergraph(
                width=width,
                height=height,
                face_h=face_h,
                game_h=game_h,
                ass_filename=ass_file.name
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-i", str(face_in),
                "-i", str(game_in),
                "-filter_complex", filtergraph,
                "-map", "[outv]",
                "-map", "1:a?",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-crf", "20",
                "-r", str(fps),
                "-c:a", "aac", "-b:a", "192k",
                str(out_file)
            ]
        elif candidate_video and Path(candidate_video).exists():
            from mixaclip.utils.aspect_ratio import get_proportional_filter
            face_filter = f"crop=367:225:1524:126,{get_proportional_filter(width, face_h)}"
            game_filter = get_proportional_filter(width, game_h)
            filtergraph = (
                f"[0:v]split=2[vface][vgame];"
                f"[vface]{face_filter}[face];"
                f"[vgame]{game_filter}[game];"
                f"[face][game]vstack=inputs=2[stacked];"
                f"[stacked]ass={ass_file.name}[outv]"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-ss", str(start_time),
                "-t", str(duration),
                "-i", str(candidate_video),
                "-filter_complex", filtergraph,
                "-map", "[outv]",
                "-map", "0:a?",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-crf", "20",
                "-r", str(fps),
                "-c:a", "aac", "-b:a", "192k",
                str(out_file)
            ]
        else:
            print(f"[!] Error on clip #{idx}: Neither clips in {CLIPS_DIR} nor source video found!")
            continue

        t0 = time.time()
        res = subprocess.run(cmd, cwd=str(temp_ass_dir), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        elapsed = time.time() - t0

        if res.returncode == 0:
            size_mb = out_file.stat().st_size / (1024 * 1024)
            total_time += elapsed
            exported_files.append((out_file, elapsed, size_mb))
            print(f"[{idx}/{len(moments)}] Clip #{idx} ({hook}) exported in {elapsed:.2f}s ({size_mb:.1f} MB)")
        else:
            print(f"[!] Error on clip #{idx}: {res.stderr}")

    print("\n================================================================")
    print(f"   EXPORT COMPLETE: {len(exported_files)} CLIPS IN {total_time:.2f}s TOTAL!    ")
    print(f"   Saved to: {project_dir}")
    print("================================================================")
    return exported_files
