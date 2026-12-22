# Frontend & Interactive UI Reference

Inspect every item below on real browser captures at 2× DPR—never rely on DOM inspection or code alone.

## 1. Viewport, DPR & layout precision

- **Multi-viewport fit**: capture at both desktop (`1440×900`) and compact laptop (`1280×720`) widths; verify clean framing with zero unintended scrollbars, clipped panels, or awkward dead space.
- **Crisp canvas & SVG rendering**: verify `<canvas>` backing stores scale cleanly with `devicePixelRatio` (no soft blur or aspect-ratio stretch) and SVG strokes/icons sit crisply on pixel boundaries.
- **Grid & typographic alignment**: zoom into column edges, multi-row grids, labels, and numeric readouts; verify consistent baselines, `tabular-nums` on live numbers, and zero column tear or wrap collision.

## 2. Aesthetic commitment (de-webify)

- **Coherent material/editorial system**: commit fully to the chosen visual language (physical hardware chassis, Swiss editorial layout, tactile instrument, etc.) with unified lighting direction, bevels, surface grain, and spacing rhythm.
- **Eliminate boilerplate tells**: remove browser-default artifacts that break immersion—no generic web tab bars inside hardware displays, no `<kbd>` keycap badges cluttering a physical chassis, no unstyled native inputs, and no gratuitous neon glow cards. Keep keyboard shortcuts or helper legends cleanly off the hero object.
- **Physical & visual logic**: button/LED/hover/active states should feel physically plausible (recessed travel, subtle subsurface glow, consistent shadow shift) rather than arbitrary color inversions.

## 3. Instrumentation & data visualization

- **Control-to-scale accuracy**: on rotary knobs, sliders, dials, or radial gauges, verify indicator arcs, pointer angles, and tick marks match 1:1 across minimum, midpoint, and maximum values.
- **Real data visuals over placeholders**: render accurate curves, labeled axes, and responsive live readouts (e.g., real filter Bode curves, true oscilloscope waveforms, dBFS-calibrated meters, clear axis ticks) instead of crude jagged polylines or decorative fake bars.
- **Quiet hierarchy**: keep secondary chrome subdued so primary focal points, live telemetry, and interactive affordances read in a single glance.

## 4. Real interaction & state coverage

- **Drive every control**: test real pointer clicks, press-and-drag gestures (knobs/faders), keyboard shortcuts, mode switches, and audio/playback triggers in a live browser.
- **Inspect live states, not just idle load**: capture screenshots *during* active playback, mid-drag feedback overlays, hover/focus states, and empty/edge states to verify feedback is immediate, legible, and overlap-free.
- **Clean runtime**: confirm zero console errors, zero uncaught page errors, and zero layout thrashing across state transitions.
