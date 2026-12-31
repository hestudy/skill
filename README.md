<img src="assets/icon.svg" width="64" height="64" alt="">

# Personal Agent Skills

A personal collection of reusable [Agent Skills](https://agentskills.io/) for coding and creative workflows.

## Skills

| Skill | Invocation | Description |
| :--- | :--- | :--- |
| [`prompt-craft`](skills/prompt-craft/SKILL.md) | Manual (`/prompt-craft`) | Distill vague ideas into compact, art-directed 3+1 prompts with architectural primitives, coupled dynamics, falsifiable anti-fake probes, and a zero-context lazy-implementer audit (`creative-scene`, `product-tool`, `probe-patterns`). |
| [`visual-craft`](skills/visual-craft/SKILL.md) | Manual (`/visual-craft`) | High-craft iterative build–inspect–critique loop for 3D scenes, procedural simulations, frontend UIs, interactive tools, real-time UI motion, and video work, with on-demand domain checklists (`3d-game`, `interactive-sim`, `frontend-ui`, `ui-motion`, `video-motion`). |
| [`ship-craft`](skills/ship-craft/SKILL.md) | Manual (`/ship-craft`) | End-to-end build, live execution, adversarial QA, and polish loop to bring web apps, native desktop/mobile apps, or compiled/CLI systems to ship-ready completeness (`web-app`, `native-app`, `cli-systems`). |
| [`verify-craft`](skills/verify-craft/SKILL.md) | Manual (`/verify-craft`) | Invariant-driven testing, stateful property/fuzzing, formal verification, and mutation-falsification loop to build durable, non-rubber-stamp test suites (`functional-e2e`, `property-fuzz`, `formal-methods`). |
| [`quant-craft`](skills/quant-craft/SKILL.md) | Manual (`/quant-craft`) | Out-of-sample numerical parameter tuning, global basin discovery, stress-regime ablation, boundary-aware plateau centering, and zero-context red-team audit loop (`trading-quant`, `ml-hyperparams`, `sim-balance`). |
| [`character-3d-craft`](skills/character-3d-craft/SKILL.md) | Manual (`/character-3d-craft`) | Tool-agnostic head-body split or multi-view 3D character reconstruction, headless DCC cleanup, seamless collar/bare-neck assembly, humanoid rigging, optional facial expressions, safe web decimation, stylized lookdev, and multi-view visual QA loop (`seam-and-rig`, `facial-expressions`, `qa-checklist`). |

## Repository Structure

```text
skills/
└── <skill-name>/
    ├── SKILL.md
    └── references/        # Optional domain-specific references loaded on demand
```

## Installation

Install all skills or a specific skill via `skills` CLI:

```bash
npx skills add hestudy/skill
# or install a single skill
npx skills add hestudy/skill --skill visual-craft
```

Or copy / symlink individual folders under `skills/<skill-name>` into your agent's global skills directory (`~/.agents/skills/`, `~/.claude/skills/`, `~/.gemini/config/skills/`).
