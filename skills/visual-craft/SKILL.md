---
name: visual-craft
description: High-craft iterative build-inspect-critique loop for 3D scenes, frontend UIs, interactive tools, and motion/video work.
disable-model-invocation: true
---

# Visual Craft

Build something that genuinely impresses. Override the default rush to a first working draft: study real references, inspect rendered pixels and real interactions repeatedly, discard weak approaches early, and bring in a blind critic before handing back.

## 1. Load the domain reference

Identify what you are building and read its reference file before designing or coding. Load only the branch(es) that apply; for hybrid work (such as a 3D-rendered video), load both.

- **3D scenes, WebGL/Three.js, shaders, games** → [`references/3d-game.md`](references/3d-game.md)
- **Procedural shaders, micro-dioramas & physics/field simulations** → [`references/interactive-sim.md`](references/interactive-sim.md)
- **Frontend UI, interactive web apps, hardware/tool interfaces, dashboards** → [`references/frontend-ui.md`](references/frontend-ui.md)
- **Real-time UI motion, springs, shared-element morphs & gesture micro-interactions** → [`references/ui-motion.md`](references/ui-motion.md)
- **Video, motion graphics, title sequences, linear animations** → [`references/video-motion.md`](references/video-motion.md)
- **Other visual media** (illustrations, decks, print/SVG) → load the closest reference above and write down 4–6 concrete failure modes specific to the medium before building.

## 2. Ground the visual direction

Before writing production code, establish a concrete target look:
- Define the specific visual reference (materials, lighting palette, typography, camera/framing, motion feel) and name what makes it unmistakable.
- Identify the 3 hardest visual or interaction risks where default AI output looks fake or generic, plus 1–2 falsifiable interactive probes (inherit any anti-fake probes already in the user's prompt).

**Done when:** you have a concrete aesthetic target, a short list of failure modes, and 1–2 live probes to verify, anchored to the loaded domain reference.

## 3. Build a runnable rough pass early

Get an end-to-end version running and rendering as soon as possible so visual feedback starts early.
- Keep iteration renders fast (preview resolution, sampled frames, or quick capture scripts) and reserve full-resolution/full-framerate renders for final output.
- Verify zero runtime errors on load before moving into aesthetic polish.

**Done when:** the artifact runs end-to-end and you have an automated way to capture screenshots or frames from the actual output.

## 4. Inspect, fix worst-first, and discard dead ends

Run **2–4 focused iteration passes** against the actual rendered output—never judge visual quality from code alone.

In every pass:
1. **Inspect for real**: render or screenshot the real build, zoom into secondary details, scrub consecutive frames for motion/flicker issues, and interact with controls the way a user actually would.
2. **Apply the domain reference**: check every item in the loaded `references/*.md` against what is on screen.
3. **Fix the single worst flaw first**: rank defects by visual/UX impact and resolve the biggest one before polishing minor details.
4. **Discard weak foundations**: if a layout, lighting rig, geometry strategy, or art direction hits a ceiling, throw that piece away and rebuild it cleanly instead of patching around it.

**Done when:** every major item in the domain reference passes visual inspection and no obvious eyesore or broken interaction remains.

## 5. Run a blind critic pass

Once you believe the artifact is ready, spawn a **fresh-context subagent** (with no build history) to critique it cold.

Give the critic:
- The user's original goal and the loaded domain reference checklist (`references/*.md`).
- Fresh full-resolution captures of all key views, states, close-ups, and/or rendered video frames (plus the entry file and any interactive probes from Step 2 to test live rather than from static stills alone).
- Explicit instructions to act as a demanding domain art director / QA reviewer: skip praise, rank the worst concrete defects with exact locations, and call out anything that looks generic, misaligned, flickering, or fake.

Treat valid defects as blocking: execute **1 targeted final polish pass** fixing them, re-render/re-verify the affected captures, and confirm zero regressions. Only run a second critic pass if you had to perform a major structural rebuild.

**Done when:** every valid critic defect is fixed and visually verified in updated captures (or explicitly documented as an intentional trade-off).

## 6. Deliver an honest handoff

Before finishing, render the final artifact at full delivery quality and inspect it once more. Summarize concisely:
- **What changed**: the key iterations, any scrapped approaches, and what the blind critic caught.
- **How to view/run**: exact local paths or commands to open the deliverable.
- **Honest weak spots**: what still feels weakest, any known geometric/visual limits, and anything you could not verify directly (such as real-GPU feel vs headless software rendering).
