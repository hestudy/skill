# Hybrid Cloud Cycles Farm via `colab-mcp` (Stage 4B)

Use this workflow when `colab-mcp` is available, the user has access to high-tier NVIDIA GPUs in Google Colab (**L4, A100, H100**), and Stage 3C estimates local Cycles Master render time > 30 minutes.

## Division of Labor (Keep Pre-Production Local!)

- **Local machine (Stages 0–3C)**: Coding, Look-Dev, clearance checks, EEVEE motion drafts (EEVEE requires an OpenGL/Vulkan display context and is fragile on headless Linux), and sampling benchmarks.
- **Google Colab GPU (Stage 4B + Stage 5)**: Headless Cycles path tracing (`OPTIX` with automatic `CUDA` fallback), FFmpeg H.264 mastering, automated `verify_delivery.py` QC, and lightweight deliverable packaging.

## GPU Tier Guard

`scripts/colab_bootstrap.py` automatically classifies `nvidia-smi`:
- **Approved (3×–18× faster than Apple M1 Max)**: `H100`, `H200`, `A100`, `L40S`, `L4`, `RTX 4090/5090`.
- **Blocked by default**: `CPU` and free `T4` (`T4` ≈ 0.9–1.1× Apple M1 Max — no speedup for the upload/setup overhead; override only with `--allow-t4`).

## Step-by-Step Offload Protocol

### 1. Connect to Browser Session
Call `open_colab_browser_connection` (`colab-mcp`). Remind the user beforehand: it opens a Colab tab in their local browser and waits **60 seconds** for interactive confirmation. Ask the user to sign in, confirm the MCP connection, and select an **A100 / H100 / L4 GPU** runtime.

### 2. Pack Self-Contained Job Bundle Locally
Ensure all textures are packed into the `.blend`, then build a compact tarball (~4–50 MB):
```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
  --python-exit-code 1 --python-expr \
  "import bpy; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath='scene_packed.blend', compress=True)"

python scripts/pack_for_colab.py \
  --blend scene_packed.blend \
  --frames 1-240 --start 1 --end 240 --width 1280 --fps 24 \
  --samples 96 --threshold 0.018 --shutter 0.22 \
  --heroes 1,48,84,120,175,225 --blender-version 5.1.2 \
  --audio output/audio.wav \
  --out output/colab_bundle.tar.gz
```

### 3. Mount Google Drive & Run Headless Cycles Farm in Colab
Upload `colab_bundle.tar.gz` to `/content/colab_bundle.tar.gz` (or Google Drive). Mount Google Drive inside Colab so both the Linux Blender tarball and completed CRC-verified PNG frames survive disconnects:
```python
from google.colab import drive
drive.mount('/content/drive')
```
Then execute:
```bash
tar -xzf /content/colab_bundle.tar.gz -C /content/render_job
python /content/render_job/scaffold/colab_bootstrap.py \
  --bundle /content/colab_bundle.tar.gz \
  --work-dir /content/render_job \
  --checkpoint-dir /content/drive/MyDrive/blender_jobs/<job_id> \
  --cache-dir /content/drive/MyDrive/blender_cache \
  --out-tar /content/colab_result.tar.gz
```

### 4. Optional Multi-Colab Sharding
For very long renders, split frame ranges across two runtimes pointing at the same Google Drive `--checkpoint-dir`:
- Worker 1: `--frames-override 1-120 --skip-master`
- Worker 2: `--frames-override 121-240 --skip-master`
- Finalize once on either runtime (existing CRC-valid frames are skipped via `--only-missing`, then FFmpeg + QC + contact sheet run automatically).

### 5. Retrieve Lightweight Deliverables Only
Download only `/content/colab_result.tar.gz` (~15–25 MB containing `output/master.mp4`, `output/contact_sheet.png`, `output/stills/`, `logs/delivery.json`, `logs/timing.jsonl`)—never pull hundreds of megabytes of raw PNG frames back unless needed for grading. Inspect `output/contact_sheet.png` locally before final handoff.
