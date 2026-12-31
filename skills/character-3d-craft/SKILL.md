---
name: character-3d-craft
description: Tool-agnostic head-body split or multi-view 3D character reconstruction, headless DCC cleanup, seamless seam assembly, humanoid rigging, stylized lookdev, and multi-view visual QA loop from 2D concept art or 3-view turnarounds.
disable-model-invocation: true
---

# Character 3D Craft

Turn a 2D character concept sheet or 3-view turnaround into a clean, poseable, real-time-ready 3D character without blurry faces, inter-limb glitch bridges, visible neck seams, or corrupted web exports. Combine dedicated high-detail facial geometry with deterministic headless DCC cleanup, surface-snapped seam blending, layered humanoid rigging, and real multi-view visual QA before handoff.

## 1. Load references & discover capabilities

Read the matching references before generating or editing meshes:

- **Head-body alignment, collar/bare-neck blending, hair-rig sync, safe decimation & stylized lookdev** → [`references/seam-and-rig.md`](references/seam-and-rig.md)
- **Optional facial expressions (scenario matrix: eyelid flap, VRM wrap, frontal `UV1` swap & A+C hybrid)** → [`references/facial-expressions.md`](references/facial-expressions.md)
- **Defect fixes & multi-view visual sign-off checklist** → [`references/qa-checklist.md`](references/qa-checklist.md)

Discover what is available in the current environment—never hardcode a single vendor or GUI:
- Check available Image-to-3D generators (multi-view or single-view, quad-dominant retopology, original-image texture alignment, de-lighting/shading removal).
- Check available headless DCC scripting CLIs (prefer deterministic headless batch scripts over fragile GUI or MCP loops when both exist).
- If 3D generation is billable, quote estimated cost before submitting jobs.

**Done when:** available 3D generator and headless DCC paths are verified and any billable generation cost is confirmed.

## 2. Prepare clean references & head-body split inputs

- **Full-body reference standard**: clean solid `#FFFFFF` background, neutral symmetrical A-pose or T-pose, head-to-toe uncropped with comfortable margin, zero text/watermarks, and no heavy foreground props blocking the face or torso.
- **Optional 3-view turnaround**: when strict side/back fidelity is required and a multi-view 3D generator is available, prepare a horizontally aligned `0° / 90° / 180°` turnaround sharing matching crown, eye, shoulder, waist, knee, and sole heights.
- **Dedicated head split crop (required for single-view 3D generators)**: full-body single-view reconstruction starves the face of geometry and UV texels. Crop a second high-resolution close-up of **head + neck + upper collar/collarbone** centered on solid `#FFFFFF`, recording the exact 2D ratio (`cropped_head_height / full_figure_height`).
- **Hard crop rule**: terminate the bottom of the head crop on a crisp anatomical or collar line—**never apply a soft white or alpha gradient fade**, which produces fuzzy floating geometry.

**Done when:** both full-body and crisp head-crop inputs are saved and visually inspected on clean `#FFFFFF`.

## 3. Generate high-detail geometry & run raw diagnostics

- Generate the full-body model and dedicated head model (or multi-view model), enabling high-detail geometry, high-detail textures, quad-dominant topology, original-image texture alignment, and shading removal when supported.
- Import each raw mesh into the headless DCC environment, normalize forward orientation, and render a **4-angle diagnostic sheet (`0° / 90° / 180° / 270°`) plus a close-up of the body mesh's raw face**.
- Log vertex/polygon/quad counts, world bounding boxes, connected components, and texture dimensions. Never guess axes, scale ratios, or cut planes blindly.

**Done when:** raw geometry diagnostics and renders are inspected so every cleanup threshold and cut height is data-driven.

## 4. Clean, align & assemble seamlessly headlessly

Apply [`references/seam-and-rig.md`](references/seam-and-rig.md) in a deterministic headless script:
- **Remove floating debris**: delete tiny disconnected islands below a safe vertex floor (e.g., `< 120–200` vertices, verifying detached hairpins/accessories stay above the threshold).
- **Delete stretched glitch faces only**: auto-retopology often creates stray long polygons bridging gaps between legs or arms. Delete **only polygons containing abnormally long edges** (`> 3–4%` of body height) in `FACES` mode—never box-delete vertices across limb gaps.
- **Mathematical 2D-to-3D head alignment**: initialize head scale from the recorded 2D crop ratio, then fine-tune against 3D neck/collar height, nose depth, and centerline.
- **Seamless seam blend**: keep an intact temporary copy of the body mesh before trimming; preserve the body's flowing side/back hair and clothing; trim the blurry old head and the head mesh's flat bottom cap; tuck cut rims smoothly inward (or surface-snap bare necks onto the intact body copy and transfer smooth boundary `CUSTOM_NORMAL` within `~5–9 mm`).
- **Normalize world space**: scale to target human stature (`~1.65–1.78 m`), ground soles cleanly at `0`, centered on X/Y, facing standard forward.

**Done when:** close-up inspection confirms zero glitch bridges, zero chin/hair stubs, and an invisible neck/hair join at `0° / 30° / 85° / 180°`.

## 5. Rig, de-plasticize & export dual assets

- **Layered humanoid rigging**: fit a clean humanoid armature (`Hips` → `Head`, arms, legs) to the A-pose joint centers. Auto-weight the body, bind the swapped head strictly to `Head`/`Neck` with a smooth neck blend, and sync the body's tucked upper back-hair weights to `Head`/`Neck` so head turns never split hair behind the ears.
- **Optional facial expressions**: if expressions or lip-sync are requested, consult [`references/facial-expressions.md`](references/facial-expressions.md) and select the route matching the goal—**Route A** (ray-cast sliding eyelid flaps + brow/cheek morphs) to preserve 100% original 4K face fidelity, **Route B** (standard VRM/ARKit face topology wrap + retargeted textures) for real 3D open-mouth lip-sync/tracking, **Route C** (frontal `UV1` 2D expression overlays + normal-map attenuation) for comic/stylized swaps, or **Hybrid A+C** (3D eyelid blink + `UV1` mouth visemes).
- **Stylized material tuning**: raise roughness floor (`~0.58–0.94`), lower specular intensity, and temper normal-map strength to eliminate plastic sheen. In real-time viewers, disable character `receiveShadow` (cast shadow onto the ground plane only) to prevent face shadow acne, and mask inverted-hull outlines inside tucked bare-neck seams.
- **Dual delivery & safe web decimation**: keep full-resolution master files (DCC project + high-res `.glb`) alongside a lightweight real-time `.glb` (`~35K–70K` tris, `1K–1.5K` compressed textures). Before running collapse decimation on auto-unwrapped AI meshes, **clear imported custom split normals and lock all UV-seam, mesh-boundary, and neck-seam vertices**, then re-transfer smooth seam normals from an intact reference surface afterward.
- **Preview resilience**: in web showcases, probe WebGL context availability before creating the renderer and mount a pre-rendered interactive fallback when GPU is disabled in preview sandboxes.

**Done when:** both full-resolution master and lightweight web assets export cleanly, and real-time renders match offline face cleanliness with zero console errors.

## 6. Run multi-view visual QA & deliver an honest handoff

Never sign off from logs alone. Inspect every item in [`references/qa-checklist.md`](references/qa-checklist.md) on actual renders:
- Equal-height concept-vs-3D comparison (auto-trimmed using corner-background delta so figures share identical vertical height).
- 4-angle `360°` turnaround (`0° / 36° / 90° / 180°`) and `0° / 30° / 85°` face + seam close-ups.
- Before/after head-swap proof, at least one posed skeletal test frame, and actual real-time viewer captures.
- Report honestly what was verified and what remains out of scope (e.g., single-view inferred back geometry, missing facial expression blendshapes, or rigid weapon separation for extreme combat swings).
