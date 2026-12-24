#!/bin/zsh
# Stage 4+5 wrapper: prevent Mac sleep, render missing/corrupt frames atomically,
# mux H.264 faststart master, build hero contact sheet, and run delivery QC.
set -euo pipefail

BLEND="${BLEND:-scene.blend}"
FRAMES="${FRAMES:-1-96}"
START_FRAME="${START_FRAME:-1}"
END_FRAME="${END_FRAME:-96}"
WIDTH="${WIDTH:-1280}"
FPS="${FPS:-24}"
SAMPLES="${SAMPLES:-96}"
THRESHOLD="${THRESHOLD:-0.018}"
SHUTTER="${SHUTTER:-0.22}"
FRAMES_DIR="${FRAMES_DIR:-renders/frames}"
OUT_MP4="${OUT_MP4:-output/master.mp4}"
AUDIO_WAV="${AUDIO_WAV:-output/audio.wav}"
HEROES="${HEROES:-1,20,38,58,78,96}"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
FFMPEG="${FFMPEG:-/opt/homebrew/bin/ffmpeg}"
PYTHON="${PYTHON:-.venv/bin/python}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCAFFOLD_DIR="${SCAFFOLD_DIR:-$SCRIPT_DIR}"

mkdir -p "$(dirname "$OUT_MP4")" "$FRAMES_DIR" logs output/stills

/usr/bin/caffeinate -i "$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
  -P "$SCAFFOLD_DIR/render_runner.py" -- \
  --frames "$FRAMES" --out "$FRAMES_DIR" --width "$WIDTH" --fps "$FPS" \
  --samples "$SAMPLES" --threshold "$THRESHOLD" --shutter "$SHUTTER" --only-missing

if [[ -f "$AUDIO_WAV" ]]; then
  "$FFMPEG" -y -loglevel error -framerate "$FPS" -start_number "$START_FRAME" \
    -i "$FRAMES_DIR/%04d.png" -i "$AUDIO_WAV" \
    -c:v libx264 -profile:v high -crf 17 -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
    -c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart -shortest "$OUT_MP4"
  "$PYTHON" "$SCAFFOLD_DIR/verify_delivery.py" "$FRAMES_DIR" \
    --start "$START_FRAME" --end "$END_FRAME" --width "$WIDTH" --fps "$FPS" \
    --movie "$OUT_MP4" --wav "$AUDIO_WAV" --out logs/delivery.json
else
  "$FFMPEG" -y -loglevel error -framerate "$FPS" -start_number "$START_FRAME" \
    -i "$FRAMES_DIR/%04d.png" \
    -c:v libx264 -profile:v high -crf 17 -pix_fmt yuv420p \
    -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
    -movflags +faststart "$OUT_MP4"
  "$PYTHON" "$SCAFFOLD_DIR/verify_delivery.py" "$FRAMES_DIR" \
    --start "$START_FRAME" --end "$END_FRAME" --width "$WIDTH" --fps "$FPS" \
    --movie "$OUT_MP4" --out logs/delivery.json
fi

"$PYTHON" "$SCAFFOLD_DIR/contact_sheet.py" "$FRAMES_DIR" \
  --heroes "$HEROES" --out output/contact_sheet.png --stills-dir output/stills
