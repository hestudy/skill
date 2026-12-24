"""Stage 2/3 fast headless preview: build a synced-audio Cycles beat animatic MP4
and annotated storyboard contact sheet from 6-16 rendered key beat frames.

Instead of rendering every frame of a 96-240 frame sequence just to check pacing and
lighting mood, render only the narrative beat frames with `preview-cycles-fast` and
assemble them with exact frame-accurate hold durations + synced WAV audio.

Usage:
  python scaffold/animatic.py renders/animatic_beats \
      --beats 1,14,28,42,56,70,84,96 --end-frame 96 --fps 24 \
      --audio output/audio.wav --out output/animatic.mp4 \
      --sheet output/animatic_sheet.png
"""
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"


def resolve_frame_path(frames_dir: Path, frame: int) -> Path:
    for ext in ("png", "jpg", "jpeg"):
        cand = frames_dir / f"{frame:04d}.{ext}"
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Missing beat frame {frame:04d} (.png/.jpg) in {frames_dir}")


def compute_beat_durations(beats: list[int], end_frame: int, fps: int) -> list[tuple[int, float]]:
    """Compute exact hold duration (seconds) for each sorted unique beat frame."""
    ordered = sorted(set(beats))
    if not ordered:
        raise ValueError("Beat frame list is empty.")
    if ordered[-1] > end_frame:
        end_frame = ordered[-1]
    result: list[tuple[int, float]] = []
    for i, f in enumerate(ordered):
        if i + 1 < len(ordered):
            span_frames = max(1, ordered[i + 1] - f)
        else:
            span_frames = max(1, end_frame - f + 1)
        result.append((f, span_frames / float(fps)))
    return result


def build_storyboard_sheet(
    frames_dir: Path,
    durations: list[tuple[int, float]],
    fps: int,
    out_sheet: Path,
    cols: int | None = None,
) -> Path:
    paths = [resolve_frame_path(frames_dir, f) for f, _ in durations]
    with Image.open(paths[0]) as ref:
        w, h = ref.size
    if cols is None:
        cols = 4 if len(paths) >= 8 else min(3, len(paths))
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * w, rows * h), "#121010")
    font = ImageFont.load_default(size=max(12, w // 42))

    for i, ((f, dur), p) in enumerate(zip(durations, paths)):
        with Image.open(p) as src:
            tile = src.convert("RGB").copy()
        draw = ImageDraw.Draw(tile)
        t_sec = (f - 1) / float(fps)
        label = f"F{f:04d} | {t_sec:04.2f}s (+{dur:.2f}s)"
        box_w = min(w - 8, max(140, int(len(label) * (w / 68)) + 16))
        box_h = max(20, h // 14)
        draw.rectangle((4, 4, 4 + box_w, 4 + box_h), fill=(15, 14, 14))
        draw.text((10, 7), label, font=font, fill=(255, 240, 214))
        canvas.paste(tile, ((i % cols) * w, (i // cols) * h))

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_sheet, compress_level=4)
    return out_sheet


def build_animatic(
    frames_dir: Path,
    beats: list[int],
    end_frame: int,
    fps: int,
    out_mp4: Path,
    audio_wav: Path | None = None,
    out_sheet: Path | None = None,
    ffmpeg_bin: str = FFMPEG,
) -> dict:
    durations = compute_beat_durations(beats, end_frame=end_frame, fps=fps)
    paths = [resolve_frame_path(frames_dir, f) for f, _ in durations]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="animatic_") as td:
        concat_file = Path(td) / "concat.txt"
        lines: list[str] = []
        for (_, dur), p in zip(durations, paths):
            safe_path = str(p.resolve()).replace("'", "'\\''")
            lines.append(f"file '{safe_path}'")
            lines.append(f"duration {dur:.6f}")
        # FFmpeg concat demuxer requires repeating the final file without duration.
        last_safe = str(paths[-1].resolve()).replace("'", "'\\''")
        lines.append(f"file '{last_safe}'")
        concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        cmd = [
            ffmpeg_bin, "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
        ]
        if audio_wav is not None and audio_wav.is_file():
            cmd.extend([
                "-i", str(audio_wav),
                "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(fps),
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", "-shortest", str(out_mp4),
            ])
        else:
            cmd.extend([
                "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(fps),
                "-movflags", "+faststart", str(out_mp4),
            ])
        subprocess.run(cmd, check=True)

    sheet_written = None
    if out_sheet is not None:
        sheet_written = str(build_storyboard_sheet(frames_dir, durations, fps, out_sheet))

    return {
        "beats": [f for f, _ in durations],
        "total_duration_s": round(sum(d for _, d in durations), 3),
        "mp4": str(out_mp4),
        "sheet": sheet_written,
        "has_audio": bool(audio_wav is not None and audio_wav.is_file()),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("frames_dir", type=Path)
    p.add_argument("--beats", required=True, help="Comma-separated beat frames, e.g. 1,14,28,42,56,70,84,96")
    p.add_argument("--end-frame", type=int, required=True)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--audio", type=Path, default=None)
    p.add_argument("--out", type=Path, default=Path("output/animatic.mp4"))
    p.add_argument("--sheet", type=Path, default=Path("output/animatic_sheet.png"))
    p.add_argument("--ffmpeg", default=FFMPEG)
    opt = p.parse_args()

    beats = [int(x.strip()) for x in opt.beats.split(",") if x.strip()]
    rep = build_animatic(
        opt.frames_dir,
        beats=beats,
        end_frame=opt.end_frame,
        fps=opt.fps,
        out_mp4=opt.out,
        audio_wav=opt.audio,
        out_sheet=opt.sheet,
        ffmpeg_bin=opt.ffmpeg,
    )
    print(f"Animatic ready ({rep['total_duration_s']}s, {len(rep['beats'])} beats) -> {rep['mp4']}")
    if rep["sheet"]:
        print(f"Storyboard sheet -> {rep['sheet']}")


if __name__ == "__main__":
    main()
