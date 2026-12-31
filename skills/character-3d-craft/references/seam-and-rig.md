# Seam Assembly, Rigging & Real-Time Lookdev Reference

Apply these exact geometric and rendering rules during headless DCC assembly and web viewer integration.

## 1. 2D-to-3D head alignment & safe cleanup

- **Preserve detached accessories**: inspect connected components before choosing `min_verts` for island removal. Hairpins, earrings, or floating emblems often sit around `300–1,000` vertices; keep the debris threshold low (`~100–150` vertices) so accessories survive intact.
- **Face-only bridge removal**: remove auto-retopology bridges between inner thighs, arms, or sleeves by deleting polygons with `max(edge.calc_length()) > 0.035 * body_height` in `FACES` mode. Never box-select and delete vertices across limb gaps, which notches cuffs and hems.
- **Scale & position anchor**: compute `initial_head_scale = crop_head_px / full_figure_px`, then align the head centerline on X, match nose-tip depth on Y, and align crown/collar height on Z against the raw body mesh.

## 2. Collared vs. bare-neck seamless blending

Keep an intact hidden copy (`RefBodyTemp`) of the full body mesh **before** deleting any vertices—you need its uncut surface for both snapping and normal transfer.

- **Collared / scarf / high-neck outfits**:
  - Trim the body's blurry original head cleanly above the collar while keeping flowing lower back hair intact.
  - Trim the head mesh's flat bottom cap and flared shoulder slivers.
  - Apply a smooth inward taper (`ease = t * t`) to the bottom `10–15 mm` of the head neck and the top `20–30 mm` of the body's remaining back hair so cut edges nest cleanly inside the receiving volume.
- **Open-neck / camisole / bare-collarbone outfits**:
  - Keep the body's intact bare neck, collarbone/necklace, and continuous side+back hair curtain behind the ears; trim the old chin cleanly down to mid-neck.
  - Tuck the top `6 mm` of the body's bare neck gently inward (`5–8%` radial + slight backward offset).
  - Trim the head's bare neck cleanly above the collarbone/necklace, and trim straight side-hair tabs right below the earlobes so zero blunt stubs dangle beside the neck.
  - Snap the lower `15–18 mm` bare-neck band and lower hair fringe of the head onto `RefBodyTemp` via `closest_point_on_mesh` with smoothstep easing (`w = t*t*(3 - 2*t)`).
  - Transfer boundary `CUSTOM_NORMAL` from `RefBodyTemp` (`DATA_TRANSFER`, `POLYINTERP_NEAREST`, `use_max_distance = True`, `max_distance ≈ 0.005–0.009 m`) so bare skin shading transitions invisibly across `0° / 30° / 85°`.

## 3. Back-hair continuity & layered rigging

- **Behind-the-ear hair tuck**: when tucking the body's remaining rear hair under the swapped head's bun/crown, restrict forward tuck (`-Y` / `-Z` toward skull center) strictly to vertices behind the ears so hair never pushes forward into the earlobes.
- **Head-turn hair weight sync**: after auto-weighting the body mesh to the humanoid armature, override the body's tucked upper back-hair vertices above the mid-neck line with a smooth `Neck → Head` weight blend. Otherwise rotating `Head` leaves the body's upper hair frozen behind the ears.
- **Rigid facial preservation**: bind the swapped head mesh exclusively to `Head` (above chin) and `Neck` (smooth ramp across the neck band) so spine/chest breathing or shoulder twists never warp eyes or lips.

## 4. Safe collapse decimation for lightweight web GLBs

Auto-unwrapped AI meshes (e.g., xatlas UV charts) carry dense UV seams across skin and imported custom split normals. Running naive collapse decimation creates forehead/jaw/strap texture smudges and dark normal stripes in WebGL.

Always run web decimation in this exact sequence:
1. **Clear imported custom split normals** (`customdata_custom_splitnormals_clear`) and apply smooth shading on both body and head **before** decimating—otherwise collapse decimation leaves stale/inverted split normals on merged faces.
2. **Build a `SeamLock` vertex group** containing:
   - Every mesh boundary vertex (`v.is_boundary`);
   - Every UV-seam vertex (vertices whose linked face loops hold `> 1` distinct rounded `(u, v)` coordinate);
   - Every vertex inside the bare-neck / collar seam height band.
3. Run `DECIMATE (COLLAPSE)` with `vertex_group = 'SeamLock'` and `invert_vertex_group = True`, then remove the temporary group and re-apply smooth shading.
4. **Re-transfer seam normals from `RefBodyTemp`** (intact, uncut, smooth-shaded) onto the decimated head/body seam—never transfer normals from an already-cut/tucked edge, which creates a faint horizontal shading ring on bare necks.
5. Export explicitly selected `[Armature, Body, Head]` only (`use_selection = True`) so hidden reference copies or stray helper meshes never bloat the GLB.

## 5. Stylized real-time lookdev & WebGL hygiene

- **Matte anime shading**: clamp roughness to `0.60–0.92`, keep metalness low (`~0.02–0.06` outside metallic accents), lower specular intensity, and dial normal-map scale to `~0.5–0.65`.
- **Zero face shadow acne**: set `castShadow = true` and **`receiveShadow = false`** on stylized character meshes so only the ground shadow plane receives the character's shadow; tighten the directional key light's shadow camera frustum snugly around the character (`±1.3 m`).
- **Clean inverted-hull outlines**: use a skeleton-bound `BackSide` outline extruded along `objectNormal` (`~0.0006 m` on head, `~0.0014 m` on body) with a small clip-space depth push (`gl_Position.z += 0.0005 * gl_Position.w`) and smooth thickness attenuation to `0` across tucked bare-neck seam cylinders.
- **Graceful preview fallback**: probe `canvas.getContext('webgl2') || canvas.getContext('webgl')` before instantiating `WebGLRenderer`; when headless sandboxes disable GPU WebGL, mount a clean pre-captured multi-angle interactive turntable + preset viewer with zero console errors.
