# Procedural Shaders & Interactive Simulation Reference

Inspect every item below on rendered frames AND during live pointer/keyboard sequences—never trust static idle screenshots or syntax checks alone.

## 1. Framing fullness & chromatic punch

- **Subject scale & margins**: verify the diorama or focal field fills the viewport comfortably with clean margins on all corners—avoid tiny subjects stranded in empty backdrop void or front cutaway corners clipped by the viewport edge or HUD pills.
- **Figure-ground & focal contrast**: confirm clear luminance separation between backdrop, base surface, and focal accents so dark surfaces, foliage, or water never collapse into low-contrast monochrome mud.
- **Tactile density**: inspect close-ups of procedural surfaces (instanced blades, stitched hems, veins, refractive beads, soil cutaways) for crisp organic scale rather than sparse blotches, moiré shadow acne, or flat uniform shading.

## 2. Numerical & simulation stability

- **Frame-1 timestep & `NaN` guards**: clamp initial and per-frame `dt` cleanly (avoid negative or huge first-frame deltas from mixed clocks) and verify zero `NaN` bounding-sphere or geometry blowups across Verlet, spring, particle, and fluid solvers.
- **Resolution-independent forces**: normalize aerodynamic, drag, and field forces by vertex tributary area or mass so cloth, ribbons, and particles stay lively across mesh densities rather than stiffening or exploding.
- **Resting equilibrium**: capture frame 0 after 1–2 seconds with zero input to verify resting elements (droplets, floating seeds, poised cloth) stay gracefully distributed via realistic static hysteresis instead of immediately collapsing into one lump or flying off.

## 3. Dynamic intersections & cutaway boundaries

- **Max-deflection clearance**: capture frames under peak tilt, drag, or gust to verify bent or tilted hero meshes never slice through water planes or ground surfaces.
- **Bed & plinth grounding**: inspect oblique close-ups to confirm base plinths stay strictly below sculpted terrain/pond bed valleys (no dark poke-through patches) and stems/stakes seat solidly.
- **Bounded wave & shadow containment**: confirm expanding ripples, splash rings, and dynamic cast shadows stay cleanly confined inside cutaway slab borders without leaking outside or self-shadow striping thin double-sided cloth.

## 4. Live anti-fake probe verification

- **Exercise probes programmatically**: run real pointer drags, rapid swipes, force reversals, and grabs/releases against the prompt's anti-fake probes (or 1–2 probes defined in Step 2), capturing multi-frame sequences across the transition.
- **Verify genuine causation**: confirm propagation lag on reversals (e.g., tip turns last), unbroken segment-interpolated strokes on rapid swipes, exact impact-origin ripples/response on cross-system collisions, and unobstructed left-drag interaction (avoiding accidental camera orbit hijacking an interactive surface).
