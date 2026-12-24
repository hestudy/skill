# Hybrid Cloud Cycles Farm via Google Colab (Stage 4B)

Use this workflow when the user has access to high-tier NVIDIA GPUs in Google Colab (**L4, A100, H100, G4 / RTX PRO 6000**) and Stage 3C estimates local Cycles Master render time > 30 minutes.

## Division of Labor (Keep Pre-Production Local!)

- **Local machine (Stages 0–3C)**: Coding, proxy Previz (`MODE=previz`), Look-Dev, clearance checks, EEVEE motion drafts (EEVEE requires an OpenGL/Vulkan display context and is fragile on headless Linux), and sampling benchmarks.
- **Google Colab GPU (Stage 4B + Stage 5)**: Headless Cycles path tracing (`OPTIX` with automatic `CUDA` fallback), FFmpeg H.264 mastering, automated `verify_delivery.py` QC, and lightweight deliverable packaging.

## GPU Tier Guard

`scripts/colab_bootstrap.py` automatically classifies `nvidia-smi`:
- **Approved (3×–20× faster than Apple M1 Max)**: `RTX PRO 6000 / G4 / Blackwell`, `RTX 4090/5090`, `L40S`, `H100`, `H200`, `A100`, `L4`.
- **Blocked by default**: `CPU` and free `T4` (`T4` ≈ 0.9–1.1× Apple M1 Max — no speedup vs local Apple Silicon; override only with `--allow-t4` when explicitly offloading background work or sharding across local + cloud).

## Choosing Your Colab Connection Path (Empirical Caveat!)

| Path | Best For | Known Limits |
| :--- | :--- | :--- |
| **Colab Web UI + Google Drive** *(Recommended for L4/A100/H100/G4)* | Reliably provisioning high-tier GPUs (`L4`, `A100`, `H100`, `G4`) + persistent Drive checkpoints | Upload large `.blend` once via Drive; run bootstrap cell in browser |
| **`google-colab-cli` (`colab` CLI)** | Automated `colab upload` / `download` / `exec` / `ssh` / `run` when runtime allocation succeeds quickly (`CPU`, `T4`, or low-congestion GPU) | **30-second `/tun/m/assign` HTTP 503 deadline**: high-tier GPU cold boots (`G4`/`H100`/`A100`/`L4`) often exceed 30 s and return `HTTP 503` via CLI even when Web UI succeeds. **NEVER loop aggressive retries** (can trigger temporary account `outcome: 5` denylist!). Set `COLAB_CLI_ASSIGN_RETRIES=0` when probing and fall back to Web UI on 503. |

## Step-by-Step Offload Protocol

### 1. Provision GPU Runtime & Verify `OPTIX`
- **Via Web UI (most reliable for L4/A100/H100/G4)**: Open [colab.research.google.com](https://colab.research.google.com), switch **Runtime → Change runtime type → L4 / A100 / H100 / G4**, and verify `nvidia-smi`.
- **Via `colab` CLI**: Test allocation once with `COLAB_CLI_ASSIGN_RETRIES=0 colab new -s render-farm --gpu L4` (never hammer 503s in a loop!). Note that CLI can only manage sessions it created itself (`colab sessions` marks browser-created runtimes `[?]`).
- **Always run a 2-frame cloud benchmark first** (same 2 frames as local Stage 3C, exact Blender version e.g. `5.1.2`) to verify `OPTIX` speedup, VRAM headroom, and visual parity before committing a 240–480 frame batch.

### 2. Pack Self-Contained Job Bundle Locally
Ensure all textures are packed and compressed (`compress=True`) into the `.blend` (and prune unseen off-camera geometry first via `frustum_cull.py` if extending a multi-part scene!):
```bash
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
  --python-exit-code 1 --python-expr \
  "import bpy; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath='scene_packed.blend', compress=True)"

python scaffold/pack_for_colab.py \
  --blend scene_packed.blend \
  --frames 1-240 --start 1 --end 240 --width 1280 --fps 24 \
  --samples 96 --threshold 0.018 --shutter 0.22 \
  --heroes 1,48,84,120,175,225 --blender-version 5.1.2 \
  --audio output/audio.wav \
  --out output/colab_bundle.tar.gz
```
*(Tip: If `scene_packed.blend` is already zstd-compressed and large, upload it directly via Google Drive or `colab upload -s render-farm scene_packed.blend /content/scene.blend` instead of double-gzipping it inside a `.tar.gz`.)*

### 3. Mount Google Drive & Run Headless Cycles Farm in Colab
Mount Google Drive inside Colab so both the Linux Blender tarball and completed CRC-verified PNG frames survive disconnects:
```python
from google.colab import drive
drive.mount('/content/drive')
```
Then execute:
```bash
mkdir -p /content/render_job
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

### 5. Retrieve Lightweight Deliverables & Stop Runtime
Download only `/content/colab_result.tar.gz` (~15–25 MB containing `output/master.mp4`, `output/contact_sheet.png`, `output/stills/`, `logs/delivery.json`, `logs/timing.jsonl`)—never pull hundreds of megabytes of raw PNG frames back unless needed for grading or splicing onto prior local parts. Always **stop/disconnect the Colab runtime** (`colab stop -s render-farm` or Runtime → Disconnect and delete runtime) as soon as deliverables are verified!
