# Creative Scene & Interactive Visual Reference

Apply every rule below when compiling prompts for 3D dioramas, WebGL/Three.js scenes, GLSL shaders, generative art, or physical toys.

## 1. Chromatic contrast & framing punch

- **Three-tier palette contrast**: pair a soft muted backdrop, a richly textured base medium, and **one bold contrasting focal accent** (e.g., vermilion cloth and off-white linen over emerald turf on olive; coral translucent wings over honey-gold grass on soft plum). Ensure clear luminance and hue separation so subject, surface, and backdrop never merge into dark monochrome mud.
- **Tight diorama framing**: specify an intentional camera angle (such as `44°–48°` isometric/elevated pitch) and directional lighting ("warm side backlight", "peach sunrise rim") so the hero fills the viewport comfortably rather than shrinking into empty void.

## 2. Tactile density & macro anchors

- **One dense procedural surface**: anchor physical scale with a single GPU-friendly dense primitive (e.g., tens of thousands of instanced grass blades, a fine frost field, or a grid-driven wave surface) rather than a handful of sparse standalone props.
- **Two close-up craft anchors**: name 1–2 shader or geometric details that survive zoom-in (stitched hems, subsurface translucency, leaf veins, dew refraction, weighted tips, soil cutaway roots) plus one active frame-0 focal element (an already-melted S-curve, a floating pair, billowing laundry).

## 3. Delivery boundary clarity

- State the delivery format explicitly (e.g., responsive single-file HTML, all geometry and textures generated in code).
- Resolve library vs offline tension upfront: either specify a pinned ES module CDN importmap (e.g., Three.js via CDN) or specify zero-dependency native WebGL2/Canvas 2D, so the implementer never silently breaks an "offline" requirement.

## 4. Compression discipline (~90–140 words)

- Structure the prompt in the compact **`3 + 1` cadence**:
  1. **Stage & lighting** (delivery boundary, camera angle, contrast palette, light direction).
  2. **Primitive & macro anchors** (one load-bearing GPU/grid primitive, 1–2 shader micro-details, frame-0 composition).
  3. **Coupled dynamics** (gesture → shared field → multi-element response → decay/recovery).
  4. **Probe line** (one surgical falsifiable interaction check).
- Prefer tactile material words ("tapered blades", "warm backlight", "weighted tips") over hex codes, exact constants, or inline math formulas so the builder invests its attention in visual polish.
