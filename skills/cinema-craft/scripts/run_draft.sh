#!/bin/zsh
# Fast Two-Part Pre-Production Draft Package (~2-6 minutes total on Apple Silicon):
#   Part A: Full-sequence real-time EEVEE draft MP4 (with synced audio) to approve motion & pacing
#   Part B: 6 Cycles Metal hero stills + contact sheet to approve photorealistic look & lighting
# Only proceed to run_production.sh (Cycles Master) AFTER director approval of this draft!
set -euo pipefail

BLEND="${BLEND:-scene.blend}"
START_FRAME="${START_FRAME:-1}"
END_FRAME="${END_FRAME:-96}"
FPS="${FPS:-24}"
STRIDE="${STRIDE:-1}"                 # Set STRIDE=2 for ultra-fast 12fps motion draft
DRAFT_PRESET="${DRAFT_PRESET:-draft-eevee}"  # Use 'playblast' for 10-second Workbench pass
DRAFT_WIDTH="${DRAFT_WIDTH:-960}"
DRAFT_SAMPLES="${DRAFT_SAMPLES:-16}"
HEROES="${HEROES:-1,20,38,58,78,96}"
HERO_WIDTH="${HERO_WIDTH:-960}"
HERO_SAMPLES="${HERO_SAMPLES:-32}"
AUDIO_WAV="${AUDIO_WAV:-output/audio.wav}"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
FFMPEG="${FFMPEG:-/opt/homebrew/bin/ffmpeg}"
PYTHON="${PYTHON:-.venv/bin/python}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCAFFOLD_DIR="${SCAFFOLD_DIR:-$SCRIPT_DIR}"

DRAFT_DIR="renders/draft_${DRAFT_PRESET}"
HERO_DIR="renders/draft_cycles_heroes"
DRAFT_MP4="output/draft_preview.mp4"
HERO_SHEET="output/draft_cycles_sheet.png"

mkdir -p "$DRAFT_DIR" "$HERO_DIR" output logs

# 1. Clearance safety gate first (seconds)
"$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
  -P "$SCAFFOLD_DIR/clearance_check.py" -- \
  --start "$START_FRAME" --end "$END_FRAME" --out logs/clearance_draft.json

# 2. Fast motion draft (Workbench or EEVEE)
FRAME_RANGE="${START_FRAME}-${END_FRAME}-${STRIDE}"
"$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
  -P "$SCAFFOLD_DIR/render_runner.py" -- \
  --preset "$DRAFT_PRESET" --frames "$FRAME_RANGE" --out "$DRAFT_DIR" \
  --width "$DRAFT_WIDTH" --fps "$FPS" --samples "$DRAFT_SAMPLES" --only-missing

EFF_FPS=$(( FPS / STRIDE ))
if [[ "$STRIDE" -eq 1 ]]; then
  INPUT_ARGS=(-framerate "$FPS" -start_number "$START_FRAME" -i "$DRAFT_DIR/%04d.png")
else
  # Glob ordered strided frames when STRIDE > 1
  INPUT_ARGS=(-framerate "$EFF_FPS" -pattern_type glob -i "$DRAFT_DIR/[0-9][0-9][0-9][0-9].png")
fi

if [[ -f "$AUDIO_WAV" ]]; then
  "$FFMPEG" -y -loglevel error "${INPUT_ARGS[@]}" -i "$AUDIO_WAV" \
    -c:v libx264 -crf 20 -pix_fmt yuv420p -r "$FPS" \
    -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -shortest "$DRAFT_MP4"
else
  "$FFMPEG" -y -loglevel error "${INPUT_ARGS[@]}" \
    -c:v libx264 -crf 20 -pix_fmt yuv420p -r "$FPS" -movflags +faststart "$DRAFT_MP4"
fi

# 3. 6 Cycles GPU hero look-dev stills + contact sheet
"$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
  -P "$SCAFFOLD_DIR/render_runner.py" -- \
  --preset preview-cycles --frames "$HEROES" --out "$HERO_DIR" \
  --width "$HERO_WIDTH" --fps "$FPS" --samples "$HERO_SAMPLES"

"$PYTHON" "$SCAFFOLD_DIR/contact_sheet.py" "$HERO_DIR" \
  --heroes "$HEROES" --out "$HERO_SHEET"

echo "Draft package ready:"
echo "  Motion draft  : $DRAFT_MP4"
echo "  Cycles stills : $HERO_SHEET"
