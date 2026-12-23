---
name: prompt-craft
description: Distill vague ideas into compact, art-directed 3+1 prompts with architectural primitives, coupled dynamics, and falsifiable anti-fake probes.
disable-model-invocation: true
---

# Prompt Craft

Turn a loose idea into a tight, high-leverage build prompt that raises the output ceiling without burying the implementer in spec bloat. Keep the prompt compact enough that the builder spends its budget on craft rather than checkbox compliance—anchoring contrast, one load-bearing primitive, one coupled loop, and a falsifiable probe that defeats shortcuts, then stress-testing it through a zero-context lazy-implementer audit before handoff.

## 1. Load the domain reference(s)

Identify what the prompt is commissioning and load the matching branch plus the probe catalog before drafting:

- **3D scenes, WebGL/Three.js, shaders, generative art & physical toys** → [`references/creative-scene.md`](references/creative-scene.md)
- **Interactive web tools, tactile UIs, micro-apps & visual utilities** → [`references/product-tool.md`](references/product-tool.md)
- **Always load for probe authoring** → [`references/probe-patterns.md`](references/probe-patterns.md)

## 2. Lock sensory contrast and hero cold-start

Replace abstract adjectives ("cinematic", "realistic", "clean", "smooth") with concrete visual and state commitments:
- **Framing & chromatic contrast**: specify viewpoint, subject proportion, directional lighting, figure-ground separation, and one unmistakable focal accent so the palette has punch rather than monochrome mud.
- **Hero cold-start**: define an active, visually composed frame-0 state so the deliverable opens alive rather than waiting blankly for user input.
- **Tactile macro anchors**: name 1–2 procedural micro-details (stitched hems, dew refraction, veined leaves, hairline ticks) that reward close inspection.

**Done when:** every vague adjective is replaced by a concrete visual, spatial, or material commitment, and frame 0 has clear contrast and focal composition.

## 3. Lock one primitive and one coupled loop—stay tight

Prevent naive implementations while leaving room for craft:
- **Primitive lock**: name the single load-bearing architecture the task requires (e.g., GPU instancing at target density, a 2D simulation grid, Verlet cloth, real local persistence) while leaving exact algorithms open.
- **Coupled dynamics**: define one closed loop—`input gesture → shared field/state → distinct multi-element response → natural decay/recovery`—rather than isolated one-off animations.
- **Compression budget**: target **90–140 English words** (or equivalent density in the user's language) for a creative scene, and **120–220 words** for an interactive tool. Express constraints in plain sensory and behavioral language—omit hex-code soup, inline equations, and sprawling checklists.

**Done when:** the 3-paragraph body fits inside its compression budget with one named primitive, one coupled loop, and zero redundant rules.

## 4. Attach 1–2 falsifiable anti-fake probes

Consult [`references/probe-patterns.md`](references/probe-patterns.md) and append **1–2 one-sentence behavioral probes** targeting the exact shortcuts a model is most tempted to fake:
- Phrase each probe as `extreme user action → observable consequence` that only a genuine simulation, interpolation, projection, or state path can pass (e.g., *"Reverse the wind. The scarf tip should turn last."*).

**Done when:** every probe can be executed by a user or headless test in seconds and fails cleanly against canned or mocked shortcuts.

## 5. Run a zero-context lazy-implementer audit

Spawn a **fresh-context read-only subagent** (with no drafting history) to attack the draft prompt cold as a clever-but-lazy implementer:
- **Cheat hunt**: list the easiest ways to satisfy every word literally while still shipping something visually flat, sparse, or faked (canned motion, disconnected dots, static shadows, monochrome framing, fake state).
- **Bloat cut**: flag the weakest 20% of words whose removal leaves the intended build unchanged or sharper.

Execute **1 tightening pass** plugging every valid loophole and trimming dead weight so the final prompt stays inside its compression budget.

**Done when:** every high-leverage cheat path is closed and every remaining sentence changes what gets built.

## 6. Deliver the prompt and downstream handoff

Output the ready-to-paste compiled prompt cleanly (in the user's requested language; default to concise English when targeting coding models unless asked otherwise), followed by a brief 3-bullet handoff:
- **Loopholes closed**: what the lazy-implementer audit caught and tightened.
- **Shortcut blocked**: what each anti-fake probe falsifies.
- **Suggested executor**: which downstream loop pairs best (`/visual-craft` for scenes/UIs, `/ship-craft` for full apps, `/verify-craft` for invariant suites).
