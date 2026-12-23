# Video & Motion Graphics Reference

Inspect every item below on both extracted keyframe strips and consecutive-frame sequences from the actual encoded video file.

## 1. Art direction & anti-template discipline

- **Studio-grade staging**: commit to intentional lighting, materials, camera lenses, and palette (e.g., controlled dark-stage reflections, crisp physical shaders, restrained accent light) rather than default "sci-fi wireframe + glowing equalizer bars + corner HUD brackets + random starfield" tropes.
- **Seamless world continuity**: keep every beat inside one cohesive visual world; ensure title lockups and end-cards evolve organically from the scene's geometry, camera move, or lighting instead of hard-cutting to a disconnected 2D slide.
- **Typography & safe zones**: pair restrained typography with generous negative space; keep background motion and bright speculars clear of text zones so every word remains effortlessly legible throughout its hold.

## 2. Color pipeline, lighting & surface quality

- **Clean blacks & color management**: verify linear vs sRGB color conversion so dark backgrounds stay rich and clean rather than washed-out milky grey or crushed into harsh banding.
- **Material & UV scrutiny**: zoom into hero surfaces, refractive/metallic highlights, and rotating geometry; hunt for visible UV seams, faceted silhouettes, harsh specular aliasing, or flat unlit patches.
- **Contrast & focal hierarchy**: confirm each shot has one unmistakable focal subject with clear foreground/midground/background separation.

## 3. Temporal continuity, pacing & flicker hunt

- **Consecutive-frame inspection**: do not judge motion from isolated hero stills alone—inspect frame-by-frame strips (e.g., 5–10 consecutive frames) across every transition, impact peak, particle burst, and rapid camera move.
- **Eliminate motion defects**: hunt for single-frame pops, strobing highlights, jittering thin lines, abrupt easing kinks, or accidental dead holds where motion stalls without intent.
- **Rhythm, mass & choreography**: verify clear beat progression (opening hook → build/reveal → peak → settled brand/end hold), calibrated physical mass (heavy structural elements lead while secondary details follow with crisp stagger and asymmetric enter/exit energy), and tight audio/beat lock whenever a soundtrack or SFX track is present.

## 4. Two-tier render & encoded output check

- **Iterate fast, deliver high**: use fast preview renders (lower resolution, lower FPS, or key beat strips) while refining staging, lighting, and timing; switch to full delivery resolution, framerate, and high bitrate for the final render.
- **Verify the final encoded file**: inspect frames extracted directly from the final encoded `output.mp4` / `output.webm` (not only pre-encode raw PNGs) and check continuous playback to ensure encoder compression did not introduce macroblocking, gradient banding, or dropped frames.
