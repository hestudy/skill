# Real-Time UI Motion & Micro-Interaction Reference

Inspect every item below across live non-blocking consecutive-frame captures (such as CDP screencast filmstrips) AND active pointer/gesture interrupts—never judge interactive motion from idle start/end stills alone.

## 1. Continuous physics & mid-flight interruptibility

- **Continuous spring state, zero locks**: drive container morphs, shared elements, swipe offsets, and tactile detents with continuous position + velocity springs (`requestAnimationFrame`) rather than CSS keyframes or `isAnimating` locks that drop clicks or snap on reversal.
- **120ms mid-flight reversal**: interrupt an open/expand transition ~120ms mid-flight with a real pointer click or drag; verify the shell and shared elements reverse smoothly from their instantaneous position and velocity with zero teleport jump, zero ignored clicks, and zero ghost double-vision.
- **Physical mass & asymmetric timing**: differentiate mass across layers (cohesive outer shell vs crisp lightweight controls/scrubbers) and keep exit/collapse slightly tighter and faster than enter/expand.

## 2. Choreography, pre-shrink veil & zero-reflow morphs

- **Zero mid-morph collisions or sliced elements**: inspect every intermediate frame of expand and collapse; clear inner text and lists with a fast pre-shrink fade veil *before* the shell shrinks past them so buttons or rows are never sliced in half by `overflow: hidden` and flying covers never crash over legible labels.
- **Compositor-friendly layout isolation**: pin inner content layers at fixed widths (`position: absolute` + `contain: layout style`) and animate via `transform`, `opacity`, and `clip-path` so text never line-wraps or jitters during container morphs.
- **Stable hit boxes & shared continuity**: apply press-detent scaling to inner visual wrappers so outer `<button>` hit boxes stay steady under rapid double-clicks; keep shared controls (cover, play/next, rotating chevron) continuous across states.

## 3. Gesture velocity handoff & rubber-band feel

- **1:1 tracking & velocity projection**: track drag-to-dismiss and horizontal swipe gestures 1:1 with subtle overscroll rubber-banding, compute release velocity over a short recent sample window, and inject it into the spring so quick flicks complete cleanly while gentle tugs spring back.
- **Unobstructed hit layers**: verify decorative labels or metadata overlays above swipe zones use `pointer-events: none` (preserving interactive child buttons) so drags register reliably anywhere on the card.

## 4. Accessibility & runtime hygiene

- **Reduced-motion support**: honor `prefers-reduced-motion: reduce` with clean instant or gentle crossfade transitions and calmed ambient motion.
- **Clean 60fps execution**: verify smooth frame pacing under rapid consecutive clicks/swipes with zero console errors, zero stuck transient clones, and zero scrollbars.
