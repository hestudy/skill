---
name: cinema-craft
description: Code-driven photorealistic 3D video production in Blender following a real studio pipeline: fast proxy Previz & Camera Lock first, then frustum-only asset polish & capped Look-Dev, lightweight story drafts vs Pre-Master sign-off, off-camera geometry pruning for multi-part extensions, automated delivery QC, and optional Google Colab cloud GPU offloading.
disable-model-invocation: true
---

# Cinema Craft

Produce photorealistic, cinema-grade procedural 3D short films in Blender Python (`bpy`)—never by writing a monolithic one-shot script or sculpting 50,000 leaves before the director approves the story and camera pacing.

Follow the **real studio pre-production order** (Blocking/Previz FIRST → Camera Lock → Frustum-Only Polish → Picture Lock → Final Master):
1. **Previz & Camera Lock (`MODE=previz`)**: Prove story beats, camera movement, lens clearance, and synced audio with **rough proxy geometry** in minutes. Pause for director approval before heavy asset sculpting!
2. **Frustum-Only Polish & Capped Look-Dev**: Upgrade geometry, materials, and lighting **only inside the locked camera corridor** (pruning off-camera bloat on multi-part extensions via `frustum_cull.py`), using 3 focused Cycles Look-Dev rounds.
3. **Story Draft vs Pre-Master Sign-Off**: Chain fast drafts (`MODE=fast` / `animatic`) across multi-part stories without burning 30–40 min per part on raytraced EEVEE or 112-sample benchmarks; run full `MODE=signoff` + Stage 3C sampling benchmarks **once** right before launching Stage 4 Final Master.

## On-Demand References & Bundled Scripts

Load only the reference(s) needed for the current phase:
- **Scene architecture, Blocking-First & Blender 5.x optics** → [`references/lookdev-and-architecture.md`](references/lookdev-and-architecture.md)
- **Seamless shot extensions, multi-part pruning & lighting reshoots** → [`references/reshoot-and-extension.md`](references/reshoot-and-extension.md)
- **Hybrid cloud Cycles rendering via Google Colab (Web UI / `colab` CLI)** → [`references/colab-gpu-farm.md`](references/colab-gpu-farm.md)
- **Reusable production scripts** → `scripts/` (`probe.py`, `render_runner.py`, `draft_pipeline.py`, `animatic.py`, `frustum_cull.py`, `export_web_preview.py`, `clearance_check.py`, `contact_sheet.py`, `progression_sheet.py`, `verify_delivery.py`, `pack_for_colab.py`, `colab_bootstrap.py`, `run_draft.sh`, `run_production.sh`). Copy `scripts/` into the project's `scaffold/` (or invoke directly via `SCAFFOLD_DIR`).

---

## Fast Pre-Production Ladder (Studio Order: Previz First → Polish → Master)

| Tier | Preset / Mode | Engine & Spec | Typical 4–10s Time (Apple Silicon) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **L0 · Previz (Camera Lock)** | `MODE=previz` (or `export_web_preview.py`) | Single-process: clearance + Workbench 640×360 12fps JPEG + synced WAV (**skips Cycles stills**) | **5–25 s** | **First gate!** Lock story, blocking, pacing & clearance with rough proxy meshes before sculpting details |
| **L1A · Beat Animatic** | `MODE=animatic` (`animatic.py`) | 8–12 beat frames in `preview-cycles-fast` (640×360, 16spp, FAST OIDN, persistent) + synced WAV | **15–45 s** | Fastest way to review **true Cycles look + audio pacing** remotely |
| **L1B · Fast Story Draft** | `MODE=fast` (default `run_draft.sh`) | Single-process: `draft-eevee-fast` (640×360, 12fps, 6spp, JPEG, no RT/MB/comp) + 6 `preview-cycles-fast` stills | **20 s–2 min** | Default draft for multi-part story continuation & quick lit review (no heavy audits) |
| **L2 · Pre-Master Sign-Off** | `MODE=signoff` | Single-process: `draft-eevee` (960×540, 24fps, 16spp, RT on) + 6 `preview-cycles` (960×540, 32spp, HIGH OIDN) | **2–6 min** *(slower on >500 MB multi-part scenes)* | Final pre-Master quality sign-off ONLY right before launching L3 Master |
| **L3 · Final Master** | `--preset master` | Cycles GPU + OIDN High, 1280×720+, 64–112 samples | **20 min–4 hr** (or **3–18× faster** on Colab L4/A100/H100/G4) | Unattended final render ONLY after Picture Lock & L2 sign-off |

**Headless Iteration Accelerators**:
- **Single-process draft (`draft_pipeline.py`)**: Runs hot-patch + clearance + motion draft + optional Cycles hero stills in **one** Blender launch instead of 3 cold starts.
- **Hot-patch lighting/look (`--patch-script scripts/lighting.py`)**: Reloads lighting/look directly on an existing `scene.blend` in memory—skipping full geometry rebuilds (`build.py`) during Look-Dev.
- **Macro render border (`--border 0.25,0.25,0.75,0.75`)**: Renders only the active 25% focal region at full native detail (~3–4× faster for close-up dial/eye/glass tuning).
- **Shot-range off-camera pruning (`frustum_cull.py`)**: Audits and hides/prunes historical off-camera geometry across multi-part continuations so `.blend` size stays lean and EEVEE stays fast.

**Two-Gate Stop Discipline**:
- **Gate A — Previz Stop (when building a new shot/story from scratch)**: Deliver `output/previz.mp4` (proxy blocking + synced audio + clearance check) and pause for Camera Lock BEFORE investing in high-poly sculpting or multi-round Look-Dev—unless the user explicitly asks to go straight to a polished Look-Dev draft.
- **Gate B — Draft Stop (default before Master)**: Always pause at Stage 3 before launching Stage 4 Final Master. During **exploratory / multi-part story drafts**, deliver `MODE=fast` (or `animatic`) and **skip** 24fps raytraced `MODE=signoff`, Stage 3C 112-sample benchmarks, 112-sample seam renders, and custom offline HTML players until the user signals readiness for Final Master!

---

## 6-Stage Studio Execution Protocol

### Stage 0 — Hardware & API Probe (30 seconds)
Run `scripts/probe.py` against the local Blender binary before writing scene code:
- Confirm exact Blender version and compositor API (`scene.compositing_node_group` in Blender 5.x vs legacy `use_nodes`).
- Confirm GPU backend (`METAL`, `OPTIX`, or `CUDA`). Abort if Cycles silently falls back to CPU.
- Verify a 320×180 smoke frame writes `renders/probe/probe_report.json`.

### Stage 1 — Blocking, Timing Sheet & Previz (`MODE=previz`)
Read [`references/lookdev-and-architecture.md`](references/lookdev-and-architecture.md) and **block before sculpting**:
- **`scripts/pace.py`**: One shared clock driving camera pose, DOF rack focus, exposure curves, prop/character motion, and `scripts/sound.py` (48 kHz 24-bit stereo WAV). Zero A/V drift by construction.
- **Proxy-First Geometry**: Start with clean low-poly / silhouette-accurate proxy meshes (`scene_*.py`) and base `lighting.py` + `look.py` assembled via `build.py` into `scene_previz.blend`. Do NOT generate tens of thousands of hero leaves, feathers, or micro-displacements before camera pacing is approved.
- **Run Previz Gate**: Run `MODE=previz scripts/run_draft.sh` (single-process clearance + Workbench 12fps JPEG + synced `output/audio.wav` → `output/previz.mp4`, optional `EXPORT_WEB_PREVIEW=1` for 3D orbit review).
- **Director Camera Lock**: Present `output/previz.mp4` for pacing, framing, and story sign-off (or proceed directly to Stage 2 if the user explicitly requested a polished Look-Dev draft in one pass).

### Stage 2 — Frustum-Aware Asset Polish & Capped Look-Dev (3 Focused Rounds)
Once camera motion is locked, detail **only what enters the camera corridor**:
1. For multi-part extensions, run `scripts/frustum_cull.py` first to identify (and optionally hide/prune) off-camera geometry from earlier parts so the active `.blend` stays lean and fast.
2. Replace proxy heroes and foreground sets inside the camera frustum with photorealistic procedural geometry and PBR materials (`surfaces.py`, `scene_*.py`, `lighting.py`), keeping distant unseen zones lightweight.
3. Render 6 fixed checkpoint frames with `--preset preview-cycles-fast` (`640×360`, 16 samples, FAST OIDN, auto persistent data) into `renders/round0/` via `scripts/render_runner.py`.
4. **Visually inspect every single rendered PNG.** Rank concrete flaws worst-first (disconnected geometry, plastic speculars, washed-out shadows, glass glare blocking focal detail, wrong DOF distance, noisy volumetrics, flat silhouettes).
5. Fix only the responsible module(s): for lighting/look-only tweaks, hot-patch directly via `--patch-script scripts/lighting.py` without rebuilding `scene.blend`; for macro heroes (eyes/paws/dials), use `--border 0.25,0.25,0.75,0.75` for 4× faster native-detail inspection.
6. **Cap exploratory Look-Dev at 3 focused rounds (`round1`–`round3`)** unless a concrete defect remains—avoid burning an hour on diminishing-returns micro-tweaks (`round6`–`round8`) before director review. Build `renders/progression.png` via `scripts/progression_sheet.py`.

### Stage 3 — Pre-Production Gates & Director Sign-Off Package
Do NOT launch Stage 4 Master rendering until the appropriate Stage 3 gates pass:
- **Gate 3A — Clearance & Exposure Stability**: Run `scripts/clearance_check.py` (included automatically in single-process `run_draft.sh`) at 1/4-frame substeps across the active frame range. Require zero mesh intrusions within `clip_start + margin` and smooth single-frame EV steps.
- **Gate 3B — Draft Package (Pick Tier to Match Intent!)**:
  - **Fast Story Draft (`MODE=fast`, default for multi-part continuation & draft review)**: Single-process `draft-eevee-fast` (`output/draft_preview.mp4`, 640×360 12fps + synced `audio.wav`) + 6 `preview-cycles-fast` hero stills (`output/draft_cycles_sheet.png`). Keeps turnaround fast; **defer** `MODE=signoff`, Stage 3C 112-sample benchmarks, and offline HTML players until Master is actually requested!
  - **Beat Animatic (`MODE=animatic`)**: 8–12 `preview-cycles-fast` beat frames assembled into `output/animatic.mp4` + annotated `output/animatic_sheet.png`.
  - **Pre-Master Sign-Off (`MODE=signoff`, run ONLY right before Stage 4 Master)**: Full 960×540 24fps raytraced EEVEE + 960×540 32spp HIGH-OIDN Cycles stills + seam verification (`SSIM ≥ 0.999` for extensions).
- **Gate 3C — Sampling Benchmark (Run ONLY When Approaching Stage 4 Master)**: Benchmark the 2 hardest frames (darkest/volumetric + closest macro) at target resolution across 2 candidate sample budgets (e.g., `64` vs `96` or `112` samples) to choose the noise-free sweet spot and compute an exact Master ETA.
- **Director Sign-Off Pause**: Present the Draft Package (plus Master ETA when Gate 3C was run) and wait for approval.

### Stage 4 — Atomic Resumable Master Render (Local GPU or Colab Cloud Farm)
- **Option 4A — Local GPU (`scripts/run_production.sh`)**: Best when Stage 3C ETA ≤ 30–45 min or for unattended overnight runs. Wraps `scripts/render_runner.py` in `caffeinate -i` (macOS), enforces `use_animated_seed = False`, `OpenImageDenoise` High (`RGB_ALBEDO_NORMAL`, `ACCURATE`), `--only-missing`, chunk-by-chunk PNG CRC32 atomic writes, and **keeps `--persistent-data` OFF** for long multi-hundred-frame takes to prevent mid-sequence shading dropouts.
- **Option 4B — Hybrid Google Colab Cloud Farm**: When local ETA > 30 min and a high-tier NVIDIA GPU (`L4`, `A100`, `H100`, `G4` / RTX PRO 6000) is available, follow [`references/colab-gpu-farm.md`](references/colab-gpu-farm.md) to render headlessly on `OPTIX`/`CUDA` with Google Drive checkpoints and retrieve only the lightweight mastered deliverables.

### Stage 5 — Mastering & Automated Delivery QC
1. Mux PNG sequence + 48 kHz stereo `audio.wav` into H.264 High (`-crf 17`, `-pix_fmt yuv420p`, `bt709`, AAC 256k, `-movflags +faststart`).
2. Run `scripts/verify_delivery.py` to enforce:
   - Exact frame count, RGB mode, zero dark/corrupt/duplicate frames, no single-frame luma flash spikes.
   - `moov` before `mdat`, error-free full decode, decoded SSIM ≥ 0.89 vs source PNGs.
   - Exact WAV sample length, FFT audio sync lag ≤ 1 sample, correlation > 0.95, and logged EBU R128 loudness (`LUFS` / `true_peak_db`).
3. Build pixel-verified `output/contact_sheet.png` and `output/stills/` via `scripts/contact_sheet.py`, and visually inspect the final sheet before reporting done.

## Reshoots & Shot Extensions

When asked to **extend an existing shot** or execute a **targeted reshoot** (e.g., lighting/time-of-day swap without altering geometry or camera), load [`references/reshoot-and-extension.md`](references/reshoot-and-extension.md) first. Never overwrite prior rendered frames (`--immutable-dir`), prune unseen off-camera historical geometry (`frustum_cull.py`) to avoid >1 GB scene snowballing, and verify seam SSIM / geometry SHA-256 invariance before Master rendering.
