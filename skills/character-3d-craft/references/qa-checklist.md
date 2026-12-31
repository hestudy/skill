# 3D Character Craft — Defects & Visual QA Checklist

## Common Defects & Proven Fixes

| Defect | Root Cause | Fix |
| --- | --- | --- |
| Blurry eyes or stray forehead streaks on full-body model | Single-view full-body reconstruction allocates too few UV texels and polygons to the face. | Generate a dedicated high-res head crop separately and swap it onto the body. |
| Fuzzy floating rim under head bust | Soft white or alpha gradient fade at the bottom of the head crop. | Terminate the head crop cleanly at a crisp anatomical/collar edge on solid `#FFFFFF`. |
| Diagonal bar bridging across inner legs or arms | Auto-retopology created stretched glitch polygons spanning across limb gaps. | Delete **only faces** whose max edge length exceeds `~3–4%` of body height (`FACES` mode). Never box-delete vertices. |
| Detached hairpin or earring disappears during cleanup | Small-island vertex threshold was set too high. | Inspect connected component counts first and keep the debris filter low (`~100–150` verts). |
| Jagged step or shading ring at collar, bare neck, or back hair join | Planar cut protrudes outside target mesh, or normal transfer sampled an already-cut edge. | Tuck cut rims inward (`10–15 mm`); on bare necks, snap via `closest_point_on_mesh` and transfer `CUSTOM_NORMAL` from an **intact uncut reference copy** (`DATA_TRANSFER`, distance-limited). |
| Back hair detaches behind ears during head-turn animation | Body mesh's tucked upper back hair was auto-weighted to `Chest` while the swapped head rotates with `Head`. | Override the body's tucked upper back-hair weights above mid-neck with a smooth `Neck → Head` blend. |
| Forehead/jaw blotches, zebra stripes, or stray dark strap triangles in WebGL after decimation | `DECIMATE (COLLAPSE)` collapsed UV-seam vertices across packed UV islands and left stale/inverted imported custom split normals on collapsed faces. | Clear imported custom split normals (`customdata_custom_splitnormals_clear`), lock all UV-seam + boundary + neck-seam vertices (`invert_vertex_group = True`) before decimation, then re-transfer seam normals from the intact reference copy. |
| Jagged gray shadow blotches on forehead/cheeks or dark ring on bare neck in Three.js | `receiveShadow = true` on character with oversized default shadow frustum, or unmasked `BackSide` outline poking through tucked neck overlap. | Set `receiveShadow = false` on stylized character meshes (ground plane only), tighten key-light shadow frustum, add clip-space Z push to outline, and attenuate outline thickness to `0` across bare-neck seams. |
| Shiny plastic skin/hair in real-time rendering | Raw PBR roughness too low and specular too high for anime/stylized shading. | Clamp roughness to `[0.60, 0.94]`, lower specular intensity, soften normal strength, and add cool/warm rim light. |
| 3D model looks tiny next to 2D concept art in comparison sheets | Excessive empty camera margin or different A-pose vs 3/4 widths. | Auto-trim empty borders using corner-background color delta and scale all full-body panels to an identical vertical figure height. |
| Headless preview crashes on WebGL creation | Preview sandbox disables GPU (`GL_VENDOR = Disabled`). | Probe `webgl2`/`webgl` context before creating the renderer; mount a pre-captured real-GPU turntable/preset fallback when unavailable. |
| Sliding eyelid flap invisible or snapped to bangs/nose (Route A) | `closest_point_on_mesh` snapped to protruding bangs/nose, or missing `bm.verts.index_update()` mapped all UVs to transparent corner `(-1)`. | Use frontal `ray_cast` skipping overhanging bangs and back-of-head hits, recess `Basis` `~4 mm` behind upper crease, and call `bm.verts.index_update()` before assigning UVs. |
| Wrapped VRM face retains default brown eyes/black brows or leaves cheek/chin sliver (Route B) | VRM materials import as Unlit/MToon (skipping `Principled BSDF` lookup), or head cutout removed chin underside. | Find `TEX_IMAGE` nodes regardless of shader type, retint and rebuild matte `Principled BSDF`, keep chin underside intact, and tuck cut rim `~4–6 mm` behind wrapped perimeter. |
| Ghost eyelashes or double mouth visible under 2D expression overlay (Route C) | Underlying 4K `Normal Map` still shades sculpted original lashes/lips, or erase feather is too wide. | Use a tight opaque skin-cover core and multiply original `Normal Map` strength by `(1 - expr_alpha)` across the overlay region. |

## Multi-View Visual Sign-Off Checklist

Inspect every item on actual rendered images (both offline DCC renders and real-time WebGL frames):

- [ ] Standard forward orientation, real-world height (`~1.65–1.78 m`), soles grounded cleanly at `0`.
- [ ] Zero floating debris islands, zero stretched inter-limb bridge faces, zero chipped hems, all intended accessories intact.
- [ ] Seamless neck/collar and back-hair join verified at `0°`, `30°`, `85°`, and `180°` (zero chin nubs, zero dangling hair tabs, zero shading ring).
- [ ] Crisp 4K-derived facial detail verified side-by-side against the concept art at equal figure height.
- [ ] Posed skeletal test frame confirms natural torso/head/arm motion with zero face warping and zero behind-the-ear hair detachment.
- [ ] Lightweight real-time WebGL close-ups (`face` + `side`) match offline face cleanliness with zero UV smears, normal blotches, or console errors.
- [ ] If facial expressions were added, verify `Neutral`, `Blink`, `Smile`, `Surprised`, `Serious`, and `Talk` at both `0°` front and `30°` 3/4 angles (confirming zero eyelid clipping, zero normal-map ghosting, and clean jaw/cheek seams).
- [ ] Preview fallback verified in headless preview with zero runtime errors and clean layout.
