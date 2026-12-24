"""Single-process headless draft pipeline for cinema-craft.

Runs optional hot-patch scripts, camera clearance gate, motion draft (Workbench / EEVEE),
and Cycles GPU hero stills in ONE Blender invocation so scene.blend and GPU contexts are
loaded only once instead of 3 cold starts.

Modes:
  - previz    : playblast (Workbench 640x360, STRIDE=2, JPEG) + clearance ONLY
                (skips Cycles hero stills for ultra-fast blocking & Camera Lock)
  - fast      : draft-eevee-fast (640x360, STRIDE=2, 6spp, JPEG, no RT/MB/comp)
                + preview-cycles-fast (640x360, 16spp, FAST OIDN, persistent_data)
  - playblast : playblast (Workbench 640x360, STRIDE=2, JPEG)
                + preview-cycles-fast (640x360, 16spp, FAST OIDN, persistent_data)
  - animatic  : preview-cycles-fast on beat frames only (no full-sequence motion pass)
  - signoff   : draft-eevee (960x540, STRIDE=1, 16spp, PNG, RT+MB+comp)
                + preview-cycles (960x540, 32spp, HIGH OIDN)

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
      --python-exit-code 1 -P scaffold/draft_pipeline.py -- \
      --mode fast --start 1 --end 96 --fps 24 --heroes 1,20,38,58,78,96
"""
import argparse
import json
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import clearance_check
import render_runner

MODE_DEFAULTS = {
    "previz": {
        "draft_preset": "playblast",
        "draft_width": 640,
        "draft_samples": 8,
        "stride": 2,
        "hero_preset": None,
        "hero_width": 640,
        "hero_samples": 0,
        "skip_heroes": True,
    },
    "fast": {
        "draft_preset": "draft-eevee-fast",
        "draft_width": 640,
        "draft_samples": 6,
        "stride": 2,
        "hero_preset": "preview-cycles-fast",
        "hero_width": 640,
        "hero_samples": 16,
        "skip_heroes": False,
    },
    "playblast": {
        "draft_preset": "playblast",
        "draft_width": 640,
        "draft_samples": 8,
        "stride": 2,
        "hero_preset": "preview-cycles-fast",
        "hero_width": 640,
        "hero_samples": 16,
        "skip_heroes": False,
    },
    "animatic": {
        "draft_preset": None,
        "draft_width": 640,
        "draft_samples": 0,
        "stride": 1,
        "hero_preset": "preview-cycles-fast",
        "hero_width": 640,
        "hero_samples": 16,
        "skip_heroes": False,
    },
    "signoff": {
        "draft_preset": "draft-eevee",
        "draft_width": 960,
        "draft_samples": 16,
        "stride": 1,
        "hero_preset": "preview-cycles",
        "hero_width": 960,
        "hero_samples": 32,
        "skip_heroes": False,
    },
}


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=sorted(MODE_DEFAULTS.keys()), default="fast")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=96)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--stride", type=int, default=None)
    p.add_argument("--draft-preset", default=None)
    p.add_argument("--draft-width", type=int, default=None)
    p.add_argument("--draft-samples", type=int, default=None)
    p.add_argument("--draft-out", default="")
    p.add_argument("--heroes", default="1,20,38,58,78,96")
    p.add_argument("--hero-preset", default=None)
    p.add_argument("--hero-width", type=int, default=None)
    p.add_argument("--hero-samples", type=int, default=None)
    p.add_argument("--hero-out", default="renders/draft_cycles_heroes")
    p.add_argument("--device", default="METAL")
    p.add_argument("--look", default="AgX - Medium High Contrast")
    p.add_argument("--only-missing", action="store_true")
    p.add_argument("--skip-clearance", action="store_true")
    p.add_argument("--skip-heroes", action="store_true")
    p.add_argument("--clearance-out", default="logs/clearance_draft.json")
    p.add_argument("--timing-out", default="logs/draft_timing.json")
    p.add_argument("--border", default=None, help="Optional render border x0,y0,x1,y1 applied to hero stills")
    p.add_argument("--patch-script", action="append", default=[])
    opt = p.parse_args(argv)

    defaults = MODE_DEFAULTS[opt.mode]
    if opt.draft_preset is None:
        opt.draft_preset = defaults["draft_preset"]
    if opt.draft_width is None:
        opt.draft_width = defaults["draft_width"]
    if opt.draft_samples is None:
        opt.draft_samples = defaults["draft_samples"]
    if opt.stride is None:
        opt.stride = defaults["stride"]
    if opt.hero_preset is None:
        opt.hero_preset = defaults["hero_preset"]
    if opt.hero_width is None:
        opt.hero_width = defaults["hero_width"]
    if opt.hero_samples is None:
        opt.hero_samples = defaults["hero_samples"]
    if defaults.get("skip_heroes", False):
        opt.skip_heroes = True
    if not opt.draft_out and opt.draft_preset:
        opt.draft_out = f"renders/draft_{opt.draft_preset}"
    return opt


def main():
    import bpy

    t_total = time.time()
    opt = parse_args()
    scene = bpy.context.scene
    report: dict = {
        "mode": opt.mode,
        "single_process": True,
        "steps": {},
    }

    # 0. Optional hot-patch scripts (e.g., lighting.py / look.py without rebuilding scene.blend)
    if opt.patch_script:
        t0 = time.time()
        applied = render_runner.apply_patch_scripts(scene, opt.patch_script)
        report["steps"]["patch"] = {"seconds": round(time.time() - t0, 3), "scripts": applied}
        print(f"HOT-PATCHED scene in {report['steps']['patch']['seconds']:.2f}s: {applied}", flush=True)

    # 1. Camera clearance safety gate (in-process, zero extra startup)
    if not opt.skip_clearance:
        t0 = time.time()
        c_opt = clearance_check.parse_args([
            "--start", str(opt.start),
            "--end", str(opt.end),
            "--out", opt.clearance_out,
        ])
        c_summary = clearance_check.run_clearance(scene, c_opt)
        report["steps"]["clearance"] = {
            "seconds": round(time.time() - t0, 3),
            "summary": c_summary,
        }
        print(f"CLEARANCE passed in {report['steps']['clearance']['seconds']:.2f}s", flush=True)

    # 2. Motion draft pass (skipped for animatic mode)
    if opt.draft_preset:
        frame_spec = f"{opt.start}-{opt.end}-{opt.stride}"
        d_argv = [
            "--preset", opt.draft_preset,
            "--frames", frame_spec,
            "--out", opt.draft_out,
            "--width", str(opt.draft_width),
            "--fps", str(opt.fps),
            "--samples", str(opt.draft_samples),
            "--device", opt.device,
            "--look", opt.look,
        ]
        if opt.only_missing:
            d_argv.append("--only-missing")
        d_opt = render_runner.parse_args(d_argv)
        report["steps"]["motion_draft"] = render_runner.render_frames(scene, d_opt)

    # 3. Cycles hero / beat stills pass
    if not opt.skip_heroes and opt.hero_preset and opt.heroes.strip():
        h_argv = [
            "--preset", opt.hero_preset,
            "--frames", opt.heroes,
            "--out", opt.hero_out,
            "--width", str(opt.hero_width),
            "--fps", str(opt.fps),
            "--samples", str(opt.hero_samples),
            "--device", opt.device,
            "--look", opt.look,
        ]
        if opt.only_missing:
            h_argv.append("--only-missing")
        if opt.border:
            h_argv.extend(["--border", opt.border])
        h_opt = render_runner.parse_args(h_argv)
        report["steps"]["hero_stills"] = render_runner.render_frames(scene, h_opt)

    report["total_seconds"] = round(time.time() - t_total, 3)
    timing_path = Path(opt.timing_out).resolve()
    timing_path.parent.mkdir(parents=True, exist_ok=True)
    timing_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
