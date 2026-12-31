# Facial Expressions Reference (AI Single-Shell Heads)

Raw AI-reconstructed 3D character heads are **sealed single-shell meshes**: eyelids, irises, and sclera are fused on one continuous surface, and lips have no internal mouth cavity or teeth. Pulling raw lip vertices open stretches skin instead of opening a mouth, and dragging raw eyelid vertices warps irises.

Choose the facial expression strategy strictly by target use case rather than forcing one technique everywhere.

## 1. Scenario Selection Matrix

| Target Use Case | Recommended Route | Trade-Off |
| :--- | :--- | :--- |
| Web character showcases, interactive portraits, idle breathing & natural blinking | **Route A — Conformable Eyelid Flap + Procedural Shape Keys** | Preserves 100% of the original 4K AI face & art style; sealed single-shell mouth cannot genuinely open. |
| Talking avatars, lip-sync (A/I/U/E/O), ARKit/VRM face tracking, 3D close-up acting | **Route B — Standard Animatable Face Topology Wrap + Albedo/Iris Transfer** | True 3D blink, eyeballs, teeth, tongue, and 50+ native blendshapes; subtly shifts facial style toward the base template. |
| Comic panels, stylized anime mini-games, exaggerated 2D expressions (`^_^`, blush, comic mouths) | **Route C — Frontal-Projection `UV1` Expression Swap + Normal Attenuation** | Zero mesh clipping, unlimited stylized expressions; flat 2D mouth depth at steep close-up angles, and procedurally redrawn open eyes look flatter than original 4K painted eyes. |
| Preserve original 4K eyes **and** support clean speaking lip-sync | **Hybrid A + C** | Combine Route A's 3D sliding eyelid blink + brow/cheek morphs with Route C's mouth-only `UV1` viseme textures + normal attenuation. |

## 2. Route A: Conformable Eyelid Flaps + Procedural Shape Keys

- **Locate 3D landmarks from albedo pixels first**: sample iris hue, lash darkness, and lip color directly across front-facing head vertices so eye centers, lash arcs, brows, and mouth coordinates are measured to the millimeter (never guessed).
- **Use frontal `ray_cast`—never `closest_point_on_mesh`**: querying `closest_point_on_mesh` from in front of the face snaps sideways to the nose tip or upward to overhanging bangs. Cast straight frontal rays from `-Y` toward `+Y`, advance past protruding bang strands (`y` far in front of eye depth), and reject hits past the front facial plane so vertices never snap to the back of the head.
- **Hide cleanly in `Basis`**: recess the open-eye `Basis` eyelid flap `~3–4 mm` behind the upper eye crease so the neutral expression is 100% artifact-free; slide forward (`+2 mm` outside the eye socket) and downward along the curved eye surface for `Blink` and half-lidded `Serious`.
- **Blender `bmesh` UV trap**: newly added `bmesh` vertices default to `index == -1`—always call `bm.verts.index_update()` before indexing per-vertex UV tables, or every vertex maps to the transparent corner.
- **Smooth brow/cheek/lip morphs**: apply Gaussian-falloff front-masked (`y < face_plane`) Shape Keys on the head mesh for `Smile` (upturned corners + gentle cheek lift), `Surprised` (high brows + widened rim), and `Serious` (furrowed inner brows), keeping eyes unobstructed during open-eye `Smile`.

## 3. Route B: Standard Animatable Face Topology Wrap + Retargeting

- **Template selection**: start from an open standard animatable anime/humanoid face mesh (e.g., VRM/VRoid `Face` topology with separate `Face_00_SKIN`, `FaceMouth`, `EyeIris`, `EyeWhite`, `FaceEyeline`, `FaceBrow`, and native blendshapes).
- **Landmark-guided affine alignment**: align inter-pupillary distance (X), nose projection (Y), and eye-to-chin stature (Z) to the AI head's measured landmarks; adjust vertical eye height and brow elevation to match adult vs. youthful character proportions.
- **Non-rigid wrap preserving all native blendshapes**:
  1. Compute smooth outer-skin displacement deltas (`closest_point_on_mesh` + 2–3 Laplacian smoothing passes) on `Face_00_SKIN` **only**, masking eye openings, eyelids, nose ridge, and mouth seam rigid (`weight = 0`) so native blinks and open mouths stay functional.
  2. Apply the **exact same displacement vector** to `Basis` and every single native Shape Key so all 50+ relative deltas survive intact without explosion.
- **Material & palette transfer (do not assume `Principled BSDF`)**: VRM/glTF faces often import as Unlit/Emission/MToon node graphs without a `Principled BSDF`. Locate `TEX_IMAGE` nodes directly across all nodes, retint `Face_00_SKIN` to match the character's bare neck/cheek skin, recolor `EyeIris` to the concept eye hue, tint `FaceBrow` to hair/brow color and `FaceEyeline` to soft lash color, then rebuild clean matte `Principled BSDF` materials so offline DCC and WebGL match.
- **Surgical head cutout**: delete only the old front facial oval from the AI head while preserving 100% of overhanging forehead bangs, ears, hairpins, braided side hair, and the underside of the chin (`z` below chin line); tuck the remaining cut rim `~4–6 mm` behind the wrapped face perimeter and inspect at `30°` side angle for cheek/jaw slivers.

## 4. Route C (and Hybrid A+C): Frontal `UV1` Texture Swap + Normal Attenuation

- **Never paint onto auto-unwrapped `UV0`**: AI xatlas UV charts frequently split across the center of the mouth or eyes. Add a dedicated second UV map (`UV_FaceExpr` / `TEXCOORD_1`) using a clean orthographic front projection mapped strictly to front-facing skin triangles (`normal.y < -0.28`), sending all other faces to a transparent corner `(0.002, 0.002)`.
- **Capture a pure flat-albedo orthographic reference**: render the front face with an unlit emission shader using the exact same orthographic bounds so 2D expression overlays align pixel-for-pixel and sample exact skin colors.
- **Erase cleanly & attenuate the 4K Normal Map**:
  - Give skin-cover patches an opaque core spanning the entire original iris/mouth with a tight feather (`12–16 px` at 2K) so original pixels never bleed through.
  - **Critical shading rule**: multiply the head's original `Normal Map` strength by `(1.0 - expr_alpha)` (in both DCC and WebGL shaders). Otherwise, lighting catches the original 3D sculpted eyelids and smile dimple underneath, creating ghost lashes or a double mouth.
- **Scope 2D replacement wisely**: closed eyes (`Blink`), comic arcs (`^_^`), blush, and open speaking mouths (`Talk` / `:O` / `:D`) blend effortlessly; keep original 4K painted open eyes untouched whenever possible (hence **Hybrid A + C** for talking characters that must retain 100% original eye fidelity).
