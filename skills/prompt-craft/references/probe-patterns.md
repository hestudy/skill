# Anti-Fake Verification Probe Patterns

Pair each prompt with **1–2 one-sentence probes** chosen specifically to falsify the shortcut a model is most likely to take. Every probe must be testable live in a few seconds with real pointer, keyboard, or reload actions.

## 1. Physics & motion shortcuts

- **Canned `sin(t)` oscillation instead of real propagation**
  - *Probe pattern*: reverse the driving force abruptly and observe propagation order.
  - *Example*: *"Reverse the wind. The scarf tip should turn last."*
- **Canned orbits/loops instead of slope/gravity coupling**
  - *Probe pattern*: bias or tilt one side of the surface and verify elements accelerate specifically toward the depressed side, then reverse sides.
  - *Example*: *"Press one rim to tilt the leaf; droplets must accelerate toward that rim and coalesce on collision."*
- **Disconnected event bursts instead of cross-system causation**
  - *Probe pattern*: drive element A across a boundary into medium B and check exact contact-point response.
  - *Example*: *"Shake a droplet off the edge; a concentric ripple must start at the exact entry point and rock nearby fronds."*

## 2. Input & rendering shortcuts

- **Discrete `pointermove` dots instead of segment interpolation**
  - *Probe pattern*: swipe rapidly across the active field and check stroke continuity.
  - *Example*: *"Swipe fast across the frost. The green melted trail must stay unbroken."*
- **Static baked decals instead of height-coupled 3D lighting/shadows**
  - *Probe pattern*: lift, tilt, or displace a hero object and verify its shadow or caustic tracks dynamically over uneven underlying geometry.
  - *Example*: *"Lift a seed. Its shadow must move across the grass blades underneath."*
- **Unstable resting equilibrium (frame-0 collapse or explosion)**
  - *Probe pattern*: let the scene idle after load, then apply and release a sharp impulse.
  - *Example*: *"Wait two seconds with no input, then flick and release; resting elements must stay poised at load and recover cleanly without clipping."*

## 3. Interactive UI motion & state shortcuts

- **Locked/canned transitions instead of interruptible continuous motion**
  - *Probe pattern*: trigger a morph or expand, then reverse it ~120ms mid-flight and inspect intermediate frames.
  - *Example*: *"Click expand, then click collapse 120ms mid-flight; the shell must reverse smoothly from its current position without teleporting, slicing inner buttons, or letting flying elements collide over legible text."*
- **Threshold-only drags instead of gesture velocity handoff**
  - *Probe pattern*: flick a draggable sheet or carousel briefly and release before halfway, then contrast with a slow gentle tug.
  - *Example*: *"Flick the expanded card down quickly and release halfway; release velocity must carry it cleanly to collapse, whereas a slow shallow tug must spring back open."*
- **Decorative visuals disconnected from real controls**
  - *Probe pattern*: sweep a control across min, mid, and max and check 1:1 scale, curve, and output alignment.
  - *Example*: *"Drag the cutoff knob from min to max; the indicator arc, plotted response curve, and live audio spectrum must track 1:1."*
- **Memory-only or brittle state**
  - *Probe pattern*: mutate, submit an edge-case input (long string or rapid double-click), and reload.
  - *Example*: *"Edit an entry with a long title, reload the page, and confirm the full value persists without horizontal clipping or duplicates."*
