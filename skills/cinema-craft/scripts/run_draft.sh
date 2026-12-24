#!/bin/zsh
# Headless Pre-Production Draft Pipeline (Single-Process Blender + Fast Modes)
#
# Modes (set MODE=...):
#   - previz        : ~5-25s total! Stage 1 Camera Lock ONLY: clearance + Workbench 640x360 12fps
#                     JPEG + synced WAV -> output/previz.mp4 (skips Cycles hero stills)
#   - fast (default): ~15-45s total! Single Blender launch -> clearance +
#                     draft-eevee-fast (640x360, STRIDE=2 12fps, JPEG, no RT/MB/comp)
#                     + 6 Cycles hero stills (preview-cycles-fast: 640x360, 16spp, FAST OIDN, persistent)
#   - playblast     : ~10-25s total! Workbench 12fps JPEG + 6 fast Cycles hero stills
#   - animatic      : ~15-30s total! 8-12 Cycles beat stills + synced audio beat animatic MP4 + storyboard
#   - signoff       : High-clarity pre-Master sign-off (960x540 24fps EEVEE RT + 960x540 32spp Cycles)
#
# Optional accelerators:
#   - PATCH_SCRIPT=scripts/lighting.py  : hot-reload lighting/look in-memory without rebuilding scene.blend
#   - SKIP_CLEARANCE=1                  : skip clearance check during pure lighting iterations
#   - HERO_BORDER=0.25,0.25,0.75,0.75   : render-region 4x crop on hero stills for macro look-dev
#   - EXPORT_WEB_PREVIEW=1              : also export self-contained headless 3D interactive HTML viewer
set -euo pipefail

BLEND="${BLEND:-scene.blend}"
MODE="${MODE:-fast}"
START_FRAME="${START_FRAME:-1}"
END_FRAME="${END_FRAME:-96}"
FPS="${FPS:-24}"
STRIDE="${STRIDE:-}"
DRAFT_PRESET="${DRAFT_PRESET:-}"
DRAFT_WIDTH="${DRAFT_WIDTH:-}"
DRAFT_SAMPLES="${DRAFT_SAMPLES:-}"
HEROES="${HEROES:-1,20,38,58,78,96}"
BEATS="${BEATS:-1,14,28,42,56,70,84,96}"
HERO_PRESET="${HERO_PRESET:-}"
HERO_WIDTH="${HERO_WIDTH:-}"
HERO_SAMPLES="${HERO_SAMPLES:-}"
HERO_BORDER="${HERO_BORDER:-}"
PATCH_SCRIPT="${PATCH_SCRIPT:-}"
SKIP_CLEARANCE="${SKIP_CLEARANCE:-0}"
EXPORT_WEB_PREVIEW="${EXPORT_WEB_PREVIEW:-0}"
AUDIO_WAV="${AUDIO_WAV:-output/audio.wav}"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
FFMPEG="${FFMPEG:-/opt/homebrew/bin/ffmpeg}"
PYTHON="${PYTHON:-.venv/bin/python}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCAFFOLD_DIR="${SCAFFOLD_DIR:-$SCRIPT_DIR}"

# Resolve mode-aware defaults for shell muxing
case "$MODE" in
  previz)
    : "${STRIDE:=2}"
    : "${DRAFT_PRESET:=playblast}"
    : "${DRAFT_WIDTH:=640}"
    : "${DRAFT_SAMPLES:=8}"
    : "${HERO_PRESET:=}"
    : "${HERO_WIDTH:=640}"
    : "${HERO_SAMPLES:=0}"
    DRAFT_EXT="jpg"
    ;;
  fast)
    : "${STRIDE:=2}"
    : "${DRAFT_PRESET:=draft-eevee-fast}"
    : "${DRAFT_WIDTH:=640}"
    : "${DRAFT_SAMPLES:=6}"
    : "${HERO_PRESET:=preview-cycles-fast}"
    : "${HERO_WIDTH:=640}"
    : "${HERO_SAMPLES:=16}"
    DRAFT_EXT="jpg"
    ;;
  playblast)
    : "${STRIDE:=2}"
    : "${DRAFT_PRESET:=playblast}"
    : "${DRAFT_WIDTH:=640}"
    : "${DRAFT_SAMPLES:=8}"
    : "${HERO_PRESET:=preview-cycles-fast}"
    : "${HERO_WIDTH:=640}"
    : "${HERO_SAMPLES:=16}"
    DRAFT_EXT="jpg"
    ;;
  animatic)
    : "${STRIDE:=1}"
    : "${DRAFT_PRESET:=}"
    : "${HERO_PRESET:=preview-cycles-fast}"
    : "${HERO_WIDTH:=640}"
    : "${HERO_SAMPLES:=16}"
    HEROES="$BEATS"
    DRAFT_EXT="png"
    ;;
  signoff)
    : "${STRIDE:=1}"
    : "${DRAFT_PRESET:=draft-eevee}"
    : "${DRAFT_WIDTH:=960}"
    : "${DRAFT_SAMPLES:=16}"
    : "${HERO_PRESET:=preview-cycles}"
    : "${HERO_WIDTH:=960}"
    : "${HERO_SAMPLES:=32}"
    DRAFT_EXT="png"
    ;;
  *)
    echo "Unknown MODE='$MODE' (expected: previz, fast, playblast, animatic, signoff)" >&2
    exit 1
    ;;
esac

DRAFT_DIR="renders/draft_${MODE}"
HERO_DIR="renders/draft_cycles_${MODE}"
DRAFT_MP4="output/draft_preview.mp4"
[[ "$MODE" == "previz" ]] && DRAFT_MP4="output/previz.mp4"
HERO_SHEET="output/draft_cycles_sheet.png"

mkdir -p output logs
[[ -n "$HERO_PRESET" ]] && mkdir -p "$HERO_DIR"
[[ -n "$DRAFT_PRESET" ]] && mkdir -p "$DRAFT_DIR"

# 1. Single-process Blender execution (patch + clearance + motion draft + optional Cycles hero/beat stills)
PIPE_ARGS=(
  --mode "$MODE"
  --start "$START_FRAME"
  --end "$END_FRAME"
  --fps "$FPS"
  --stride "$STRIDE"
  --only-missing
)
if [[ -n "$HERO_PRESET" ]]; then
  PIPE_ARGS+=(
    --heroes "$HEROES"
    --hero-preset "$HERO_PRESET"
    --hero-width "$HERO_WIDTH"
    --hero-samples "$HERO_SAMPLES"
    --hero-out "$HERO_DIR"
  )
else
  PIPE_ARGS+=(--skip-heroes)
fi
if [[ -n "$DRAFT_PRESET" ]]; then
  PIPE_ARGS+=(
    --draft-preset "$DRAFT_PRESET"
    --draft-width "$DRAFT_WIDTH"
    --draft-samples "$DRAFT_SAMPLES"
    --draft-out "$DRAFT_DIR"
  )
fi
[[ "$SKIP_CLEARANCE" == "1" ]] && PIPE_ARGS+=(--skip-clearance)
[[ -n "$HERO_BORDER" ]] && PIPE_ARGS+=(--border "$HERO_BORDER")
[[ -n "$PATCH_SCRIPT" ]] && PIPE_ARGS+=(--patch-script "$PATCH_SCRIPT")

"$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
  -P "$SCAFFOLD_DIR/draft_pipeline.py" -- "${PIPE_ARGS[@]}"

# 2. Mux video + contact sheet
if [[ "$MODE" == "animatic" ]]; then
  ANIM_ARGS=(
    "$HERO_DIR"
    --beats "$HEROES"
    --end-frame "$END_FRAME"
    --fps "$FPS"
    --out "output/animatic.mp4"
    --sheet "output/animatic_sheet.png"
    --ffmpeg "$FFMPEG"
  )
  [[ -f "$AUDIO_WAV" ]] && ANIM_ARGS+=(--audio "$AUDIO_WAV")
  "$PYTHON" "$SCAFFOLD_DIR/animatic.py" "${ANIM_ARGS[@]}"
  echo "Animatic package ready:"
  echo "  Beat animatic : output/animatic.mp4"
  echo "  Storyboard    : output/animatic_sheet.png"
else
  EFF_FPS=$(( FPS / STRIDE ))
  if [[ "$STRIDE" -eq 1 ]]; then
    INPUT_ARGS=(-framerate "$FPS" -start_number "$START_FRAME" -i "$DRAFT_DIR/%04d.$DRAFT_EXT")
  else
    INPUT_ARGS=(-framerate "$EFF_FPS" -pattern_type glob -i "$DRAFT_DIR/*.$DRAFT_EXT")
  fi

  if [[ -f "$AUDIO_WAV" ]]; then
    "$FFMPEG" -y -loglevel error "${INPUT_ARGS[@]}" -i "$AUDIO_WAV" \
      -c:v libx264 -crf 20 -pix_fmt yuv420p -r "$FPS" \
      -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -shortest "$DRAFT_MP4"
  else
    "$FFMPEG" -y -loglevel error "${INPUT_ARGS[@]}" \
      -c:v libx264 -crf 20 -pix_fmt yuv420p -r "$FPS" -movflags +faststart "$DRAFT_MP4"
  fi

  if [[ "$MODE" == "previz" ]]; then
    echo "Previz package ready (Camera Lock gate):"
    echo "  Previz clip   : $DRAFT_MP4"
  else
    "$PYTHON" "$SCAFFOLD_DIR/contact_sheet.py" "$HERO_DIR" \
      --heroes "$HEROES" --out "$HERO_SHEET"

    echo "Draft package ready (MODE=$MODE):"
    echo "  Motion draft  : $DRAFT_MP4"
    echo "  Cycles stills : $HERO_SHEET"
  fi
fi

# 3. Optional headless interactive 3D HTML viewer
if [[ "$EXPORT_WEB_PREVIEW" == "1" ]]; then
  "$BLENDER" -b --factory-startup "$BLEND" --python-exit-code 1 \
    -P "$SCAFFOLD_DIR/export_web_preview.py" -- \
    --start "$START_FRAME" --end "$END_FRAME" --fps "$FPS" \
    --out output/web_preview.html --embed-glb
  echo "  3D web viewer : output/web_preview.html"
fi
