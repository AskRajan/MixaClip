"""
Unified CLI Entrypoint for MixaClip.
Usage:
    python -m mixaclip check
    python -m mixaclip run "<YOUTUBE_URL>"
    python -m mixaclip export --moments path/to/moments.json
"""

import argparse
import sys
from pathlib import Path
from mixaclip.utils.system_check import verify_all
from mixaclip.core.exporter import export_clips, get_next_project_dir

def main():
    parser = argparse.ArgumentParser(
        prog="mixaclip",
        description="MixaClip - Automated Gaming Highlights & 9:16 Vertical Shorts Pipeline"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: check
    subparsers.add_parser("check", help="Verify local environment, FFmpeg, and Python packages")

    # Command: export
    export_parser = subparsers.add_parser("export", help="Export vertical shorts from approved moments.json")
    export_parser.add_argument("--moments", type=str, required=True, help="Path to moments.json file")
    export_parser.add_argument("--video", type=str, default=None, help="Path to source video (auto-detects quality if width/height/fps not set)")
    export_parser.add_argument("--width", type=int, default=None, help="Output width (default: auto-detected from source video or 720)")
    export_parser.add_argument("--height", type=int, default=None, help="Output height (default: auto-detected from source video or 1280)")
    export_parser.add_argument("--fps", type=int, default=None, help="Output framerate (default: auto-detected from source video or 30)")
    export_parser.add_argument("--template", type=int, default=1, help="Template index (default: 1)")

    # Command: run
    run_parser = subparsers.add_parser("run", help="Run full pipeline from YouTube URL")
    run_parser.add_argument("url", type=str, help="YouTube video URL")
    run_parser.add_argument("--quality", type=str, default="auto", choices=["auto", "best", "1080p60", "1080p", "720p", "720p30"], help="Video download quality (default: auto / same as source)")

    args = parser.parse_args()

    if args.command == "check":
        ok = verify_all()
        sys.exit(0 if ok else 1)

    elif args.command == "export":
        moments_p = Path(args.moments).resolve()
        if not moments_p.exists():
            print(f"[!] Error: Moments file not found at {moments_p}")
            sys.exit(1)
        source_vid = Path(args.video).resolve() if args.video else None
        p_dir = get_next_project_dir()
        export_clips(
            moments_p,
            project_dir=p_dir,
            width=args.width,
            height=args.height,
            fps=args.fps,
            template=args.template,
            source_video=source_vid
        )

    elif args.command == "run":
        from mixaclip.core.downloader import download_video
        print(f"[*] Starting MixaClip pipeline for: {args.url}")
        verify_all()
        download_video(args.url, quality=args.quality)
        print("[*] Download complete. Next step: analyze moments and export.")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()
