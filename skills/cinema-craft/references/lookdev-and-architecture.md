# Look-Dev, Architecture & Blender 5.x Optics

## 1. Modular Scene Architecture (Why Reshoots Take 2 Minutes Instead of 2 Hours)

Never dump geometry, lighting, camera, and rendering into a single giant script. Split every project into clean, single-responsibility modules under `scripts/`:

| Module | Responsibility | Must NOT Contain |
| :--- | :--- | :--- |
| `scripts/pace.py` | Single master clock: frame count, FPS, beat timings, camera pose, DOF focus targets, exposure curve, prop animation curves | Blender scene mutation |
| `scripts/surfaces.py` | Seeded procedural maps & reusable physically based materials | Lights or world background |
| `scripts/scene_*.py` | Hero models, secondary props, environment geometry | Lights, sky backdrops, or emissive bokeh light shaders |
| `scripts/lighting.py` | **ALL illumination**: world sky, sun/area/spot rigs, **AND all exterior emissive sky planes / bokeh light shaders** | Prop geometry or camera motion |
| `scripts/look.py` | Camera creation, keyframing from `pace.py`, `AgX` color management, motion blur shutter, compositor tree | Prop meshes |
| `scripts/sound.py` | 48 kHz 24-bit stereo foley & ambience driven by exact timestamps from `pace.py` | Hardcoded mismatched timestamps |
| `scripts/build.py` | Deterministic assembly calling each layer in fixed order and saving `scene.blend` | Rendering logic |

> **Empirical Rule (Lighting Boundary)**: Keep exterior emissive backdrop planes (`Far wall`, dawn/night sky gradients) and out-of-focus bokeh light shaders inside `lighting.py` (or expose clean shader hooks invoked by `lighting.py`). That way a "midnight neon → golden dawn" reshoot touches ONLY `lighting.py` with zero geometry edits.

## 1.5 Blocking-First & Frustum-Only Detailing (Studio Order)

Never sculpt 40,000 procedural leaves, 400 individual feathers, or dense displaced ground scatter BEFORE the camera path and beat timing are approved:
1. **Stage 1 Proxy Previz (`MODE=previz`)**: Build clean silhouette-accurate proxies (simple trunks, terrain elevation, bounding-volume hero rigs, rough arches) driven by `pace.py` + `sound.py`. Render `output/previz.mp4` via Workbench 12fps in seconds so the director locks **story beats, speed, framing, and clearance** before any heavy geometry exists.
2. **Stage 2 Frustum-Only Detailing**: Once the camera path is locked, sample the camera's sightline corridor across `[start, end]` and put high-density procedural foliage, multi-scale bark displacement, and hero micro-detail **strictly inside the camera frustum + shadow-caster strip**. Keep unseen slopes and behind-camera zones low-poly (or instanced) so `.blend` files stay under ~200–300 MB and EEVEE/Cycles startup stays fast.
3. **Cap Exploratory Look-Dev**: Aim for **3 focused Look-Dev passes** (`round0` → `round3`) using `preview-cycles-fast` (16spp + FAST OIDN) + `--patch-script` + `--border`. Stop and show the director rather than burning 60+ minutes on unrequested `round6`–`round8` micro-polish or custom interactive HTML players during draft review.

## 2. Anti-Plastic Photorealism Checklist

Inspect every Look-Dev still against these concrete failure modes:
- **Geometry & Silhouettes**: Real bevels, multi-scale procedural bark/wood/metal displacement, micro-imperfections, and grounded contact shadows. Never leave floating handles, disconnected straps, or bare smooth cylinders.
- **Optics & Color Management**:
  - Use `AgX` with `AgX - Medium High Contrast` or `AgX - Punchy`.
  - Keep motion blur subtle and filmic (`motion_blur_shutter` ~ `0.18–0.24`).
  - Use intentional Depth of Field (`aperture_blades = 9`, smooth rack focus tied to `pace.py`).
- **Lighting & Reflections**:
  - Pair a motivated directional key with restrained cool/warm shadow contrast—never wash out shadows with high flat world ambient.
  - Check domed glass, watch crystals, and wet surfaces for accidental white rectangular area-light reflections blocking hero readability; reposition fill/bounce lights off the reflection angle.
  - Keep volumetrics **bounded** to a localized domain box around the active sightline rather than an infinite world volume that turns distant backgrounds muddy and noisy.
- **Camera-Projection-Aware Detail**: Check the closest camera approach to every asset along the full timeline (especially during quick head turns or dollies) so no distant low-poly mesh is exposed up close.
- **Organic Kinetic Pacing**: Real animals, hands, and handheld cameras have crisp accelerations, brief holds, and micro-settles—never robotic constant-velocity drone gliding.

## 3. Blender 5.x `bpy` Compatibility Notes

Verified on Blender 5.1.2 (Apple Silicon Metal & Linux):
- **Compositor API**: Blender 5.x replaces `scene.use_nodes` / `scene.node_tree` with `scene.compositing_node_group` (`bpy.data.node_groups.new(..., 'CompositorNodeTree')`) and an explicit `OUTPUT` color socket (`tree.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')`). Always verify with `scripts/probe.py`.
- **Dynamic Cycles Registration**: Under `--factory-startup`, Blender 5.1 registers `CYCLES` dynamically, so static `scene.render.bl_rna.properties["engine"].enum_items` may omit `"CYCLES"` until assigned. `scripts/render_runner.py` handles this automatically while keeping strict GPU activation checks.
- **Long-Sequence Stability**: Keep `scene.render.use_persistent_data = False` on multi-hundred-frame Cycles runs with dense animated foliage/close-up shaders to avoid sporadic material/cache dropouts mid-sequence.
- **RGB Output Mode**: Always set `scene.render.image_settings.color_mode = 'RGB'` (unless compositing alpha is explicitly required) so rendered PNGs match `verify_delivery.py` and avoid accidental RGBA overhead.
