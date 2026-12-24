---
name: cinema-craft
description: Code-driven photorealistic 3D video production in Blender with a fast-first hybrid pipeline (EEVEE motion draft + 6 Cycles GPU hero stills in 2–6 minutes before Cycles Master), single timing sheet, multi-round visual Look-Dev self-critique, lens-clearance & delivery QC gates, seamless shot extension/reshoot, and optional Google Colab MCP cloud GPU offloading.
disable-model-invocation: true
---

# Cinema Craft

Produce photorealistic, cinema-grade procedural 3D short films in Blender Python (`bpy`)—never by writing a monolithic one-shot script and burning hours on blind full-sequence rendering.

Built on a **fast-first hybrid pipeline**: deliver a director-reviewable Draft Package (real-time EEVEE synced-audio motion draft + 6 Cycles GPU hero stills + Look-Dev progression sheet) in minutes, verify optics and clearance mechanically, and only launch full Cycles Master (locally or via Colab MCP cloud GPU) after sign-off.

## On-Demand References & Bundled Scripts

Load only the reference(s) needed for the current phase:
- **Scene architecture, Look-Dev & Blender 5.x optics** → [`references/lookdev-and-architecture.md`](references/lookdev-and-architecture.md)
- **Seamless shot extensions & lighting-only reshoots** → [`references/reshoot-and-extension.md`](references/reshoot-and-extension.md)
- **Hybrid cloud Cycles rendering via `colab-mcp` (L4/A100/H100)** → [`references/colab-gpu-farm.md`](references/colab-gpu-farm.md)
- **Reusable production scripts** → `scripts/` (`probe.py`, `render_runner.py`, `clearance_check.py`, `contact_sheet.py`, `progression_sheet.py`, `verify_delivery.py`, `pack_for_colab.py`, `colab_bootstrap.py`, `run_draft.sh`, `run_production.sh`). Copy `scripts/` into the project's `scaffold/` (or invoke directly via `SCAFFOLD_DIR`).

---

## Fast Pre-Production Ladder (Default: Draft First, Master Only After Approval)

| Tier | Preset | Engine & Spec | Typical 4–10s Time (Apple Silicon) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **L0 · Blocking** | `--preset playblast` | Workbench, 640×360, no raytracing | **5–15 s** | Scale, blocking, camera comfort, zero clipping |
| **L1 · Motion Draft** | `--preset draft-eevee` | EEVEE (raytracing on), 960×540, 16 samples | **30 s–2 min** | Full-speed synced-audio draft MP4 (pacing & mood) |
| **L2 · Look-Dev Stills** | `--preset preview-cycles` | Cycles GPU + OIDN, 960×540 (or 640×360), 32 samples | **20–40 s (6 frames)** | True path-traced realism (refraction, SSS, volumetrics) |
| **L3 · Final Master** | `--preset master` | Cycles GPU + OIDN High, 1280×720+, 64–112 samples | **20 min–4 hr** (or **3–12× faster** on Colab A100/H100) | Unattended final render ONLY after L1+L2 sign-off |

**Default Stop Gate**: Unless the user explicitly requests end-to-end Master rendering up front, **always pause at Stage 3** after delivering `output/draft_preview.mp4`, `output/draft_cycles_sheet.png`, `renders/progression.png`, clearance report, and an empirically measured Stage 3C Master ETA.

---

## 6-Stage Execution Protocol

### Stage 0 — Hardware & API Probe (30 seconds)
Run `scripts/probe.py` against the local Blender binary before writing scene code:
- Confirm exact Blender version and compositor API (`scene.compositing_node_group` in Blender 5.x vs legacy `use_nodes`).
- Confirm GPU backend (`METAL`, `OPTIX`, or `CUDA`). Abort if Cycles silently falls back to CPU.
- Verify a 320×180 smoke frame writes `renders/probe/probe_report.json`.

### Stage 1 — Single Timing Sheet & Modular Scene Build
Read [`references/lookdev-and-architecture.md`](references/lookdev-and-architecture.md) and enforce strict layer separation:
- **`scripts/pace.py`**: One shared clock driving camera pose, DOF rack focus, exposure curves, prop/character motion, and `scripts/sound.py` (48 kHz 24-bit stereo WAV). Zero A/V drift by construction.
- **Modular scene layers**: `surfaces.py` (seeded procedural maps), `scene_*.py` (hero/prop/environment geometry), **`lighting.py` (ALL lights, world sky, AND exterior emissive sky/backdrop/bokeh light shaders)**, `look.py` (camera, `AgX`, compositor), and `build.py` (deterministic assembly into `scene.blend`).
- Fix all random seeds and choose 6 fixed checkpoint hero frames covering every narrative beat.

### Stage 2 — Visual Look-Dev Loop (Minimum 3 Rounds)
Never judge 3D realism from code alone:
1. Render the 6 fixed checkpoint frames at `640×360`, 32 samples Cycles GPU into `renders/round0/` via `scripts/render_runner.py`.
2. **Visually inspect every single rendered PNG.** Rank concrete flaws worst-first (disconnected geometry, plastic speculars, washed-out shadows, crystal/glass glare blocking focal detail, wrong DOF distance, noisy volumetrics, flat silhouettes).
3. Fix only the responsible module(s), rebuild `scene.blend`, and render `renders/round1/`, `round2/`, `round3/` until every still reads like a film frame.
4. For tricky macro heroes (hands/paws, watch dials, glass/crema, foliage), run isolated close-up studies before full integration.
5. Build `renders/progression.png` via `scripts/progression_sheet.py` so every round's improvement is visually auditable.

### Stage 3 — Three Hard Pre-Production Gates & Draft Package
Do NOT launch Master rendering until all three gates pass:
- **Gate 3A — Clearance & Exposure Stability**: Run `scripts/clearance_check.py` at 1/4-frame substeps across the entire frame range. Require zero mesh intrusions within `clip_start + margin` and smooth single-frame EV steps.
- **Gate 3B — Fast Motion Draft + Cycles Hero Sheet**: Run `scripts/run_draft.sh` to deliver:
  - `output/draft_preview.mp4` — full-length 960×540 EEVEE motion draft with synced `output/audio.wav`
  - `output/draft_cycles_sheet.png` — 6 full-clarity 960×540 Cycles Metal hero stills
  - Visually inspect both before proceeding.
- **Gate 3C — Sampling Benchmark**: Benchmark the 2 hardest frames (darkest/volumetric + closest macro) at target resolution across 2 candidate sample budgets (e.g., `64` vs `96` or `112` samples) to choose the noise-free sweet spot and compute an exact Master ETA.
- **Director Sign-Off Pause**: Present the Draft Package + Master ETA and wait for approval (unless end-to-end Master was requested).

### Stage 4 — Atomic Resumable Master Render (Local GPU or Colab MCP Farm)
- **Option 4A — Local GPU (`scripts/run_production.sh`)**: Best when Stage 3C ETA ≤ 30–45 min. Wraps `scripts/render_runner.py` in `caffeinate -i` (macOS), enforces `use_animated_seed = False`, `OpenImageDenoise` High (`RGB_ALBEDO_NORMAL`, `ACCURATE`), `--only-missing`, chunk-by-chunk PNG CRC32 atomic writes, and **keeps `--persistent-data` OFF** for long multi-hundred-frame takes to prevent mid-sequence shading dropouts.
- **Option 4B — Hybrid Colab MCP Cloud Farm**: When local ETA > 30 min and `colab-mcp` is available with a high-tier GPU (`L4`, `A100`, `H100`), follow [`references/colab-gpu-farm.md`](references/colab-gpu-farm.md) to pack a lightweight `colab_bundle.tar.gz`, render headlessly on `OPTIX`/`CUDA` with Google Drive checkpoints, and retrieve only the ~15–25 MB mastered deliverables.

### Stage 5 — Mastering & Automated Delivery QC
1. Mux PNG sequence + 48 kHz stereo `audio.wav` into H.264 High (`-crf 17`, `-pix_fmt yuv420p`, `bt709`, AAC 256k, `-movflags +faststart`).
2. Run `scripts/verify_delivery.py` to enforce:
   - Exact frame count, RGB mode, zero dark/corrupt/duplicate frames, no single-frame luma flash spikes.
   - `moov` before `mdat`, error-free full decode, decoded SSIM ≥ 0.89 vs source PNGs.
   - Exact WAV sample length, FFT audio sync lag ≤ 1 sample, correlation > 0.95, and logged EBU R128 loudness (`LUFS` / `true_peak_db`).
3. Build pixel-verified `output/contact_sheet.png` and `output/stills/` via `scripts/contact_sheet.py`, and visually inspect the final sheet before reporting done.

## Reshoots & Shot Extensions

When asked to **extend an existing shot** or execute a **targeted reshoot** (e.g., lighting/time-of-day swap without altering geometry or camera), load [`references/reshoot-and-extension.md`](references/reshoot-and-extension.md) first. Never overwrite prior rendered frames (`--immutable-dir`) and always verify seam SSIM / geometry SHA-256 invariance.
