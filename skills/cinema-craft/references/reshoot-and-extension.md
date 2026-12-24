# Seamless Shot Extensions & Directed Reshoots

Code-driven 3D scenes have a decisive advantage over pixel-diffusion video generators: **exact engineering-grade editability**. Follow these strict verification rules so extensions and reshoots never break continuity or overwrite approved work.

---

## 1. Seamless Shot Extension (e.g., Extending Frames 1–240 to 1–480)

### Preservation Rules
1. **Never overwrite prior master assets**: Keep existing `scene.blend`, `renders/frames/`, and Part 1 `output/*.mp4` untouched.
2. Save the extended scene as `scene_full.blend` and render new frames into a separate folder (e.g., `renders/frames_part2/`).
3. Always pass `--immutable-dir renders/frames` to `scripts/render_runner.py` so the runner refuses to write into protected frames.
4. Record SHA-256 hashes of all protected Part 1 files before starting and re-verify after delivery.

### Seam Continuity Verification (Mandatory Before Full Render!)
Before committing GPU hours to Part 2:
1. Render the **exact last frame of Part 1** (e.g., frame `240`) inside `scene_full.blend` with identical width, samples, threshold, shutter, and AgX settings.
2. Compare it against existing `renders/frames/0240.png` — target **SSIM ≥ 0.999** (within normal GPU floating-point variance) with zero lighting, fog, foliage, or exposure pop.
3. Verify first-order continuity into frame `241` (position, rotation angular velocity, DOF focus distance, ambient wind/drift) and render a short **seam clip** (e.g., frames `225–265`) to inspect playback across the splice.
4. **Audio Seam**: If Part 1's WAV had an ending fade-out, re-stitch only the final ~200 ms tail seamlessly into Part 2's ambience while keeping the earlier audio bit-exact, then verify 0-sample lag across all foley cues.

---

## 2. Directed Lighting / Look Reshoot (Zero Geometry Drift)

When the director asks to change mood, time of day, or lighting while keeping props, camera, and timing identical (e.g., *"Midnight neon → golden dawn sunlight through rain"*):

1. **Preserve the original scene**: Load `scene.blend` non-destructively (or rebuild with swapped `lighting.py`) and save to a new file (`scene_dawn.blend`) + separate output folder (`output_dawn/`).
2. **Prove Invariance Programmatically**: Hash all non-light objects (`name`, `type`, transforms at frame 1, every mesh vertex coordinate) AND camera/DOF poses across all 6 hero frames **before and after** applying the lighting swap. Assert **exact SHA-256 equality** (`geometry_identical: true`, `camera_and_dof_identical: true`).
3. **Fast Look-Dev Polish (20–30 seconds)**: Render 3 key frames (start, focus-pull mid, hero end) at `640×360`, 32 samples Cycles GPU. Inspect for washed-out shadows, blown highlights, or new glare reflections on glass/metal; polish in 1–2 fast rounds.
4. **Fast Review Delivery (~1–2 minutes)**:
   - Render the requested reshoot clip via EEVEE (`--preset draft-eevee`, 960×540, 16 samples) and mux the matching audio slice (`ffmpeg -ss <start> -t <dur> -i output/audio.wav`).
   - Render 6 Cycles hero stills at `960×540` (`--preset preview-cycles`) and generate a **Before vs After** stacked comparison sheet so the director verifies exact geometric lock alongside the new mood.
