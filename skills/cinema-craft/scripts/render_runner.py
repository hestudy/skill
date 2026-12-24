"""Stage 2/3/4: Topic-agnostic Blender renderer supporting ultra-fast headless drafts,
Cycles GPU Look-Dev stills, render-region macro crops, hot-patch lighting/look reloads,
and atomic CRC-verified Cycles GPU master renders.

Presets:
  - playblast           : Workbench 640x360 JPEG, no raytracing/comp (~5-12s for 96-240 frames)
  - draft-eevee-fast    : EEVEE 640x360 JPEG, 6 spp, raytracing/MB/comp OFF (~10-30s)
  - draft-eevee         : EEVEE 960x540 PNG, 16 spp, raytracing ON (sign-off motion draft)
  - preview-cycles-fast : Cycles GPU 640x360 PNG, 16 spp, FAST OIDN, low bounces, auto persistent
  - preview-cycles      : Cycles GPU 640x360 PNG, 32 spp, HIGH OIDN (sign-off stills)
  - master              : Cycles GPU 1280x720 PNG, 96 spp, HIGH OIDN, fixed seed, CRC32

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
      --python-exit-code 1 -P scaffold/render_runner.py -- \
      --preset draft-eevee-fast --frames 1-96-2 --out renders/draft_fast --only-missing
"""
import argparse
import importlib.util
import json
import os
import struct
import sys
import time
import zlib
from pathlib import Path

PRESETS = {
    "playblast": {
        "engine": "workbench",
        "width": 640,
        "samples": 8,
        "threshold": 0.05,
        "shutter": 0.0,
        "format": "jpeg",
        "use_compositor": False,
        "eevee_raytracing": False,
        "volumetric_tile_size": "16",
        "denoising_quality": "FAST",
        "denoising_prefilter": "FAST",
        "max_bounces": 4,
        "diffuse_bounces": 2,
        "glossy_bounces": 2,
        "transmission_bounces": 4,
        "volume_bounces": 0,
        "transparent_bounces": 4,
        "auto_persistent_max": 0,
    },
    "draft-eevee-fast": {
        "engine": "eevee",
        "width": 640,
        "samples": 6,
        "threshold": 0.05,
        "shutter": 0.0,
        "format": "jpeg",
        "use_compositor": False,
        "eevee_raytracing": False,
        "volumetric_tile_size": "16",
        "denoising_quality": "FAST",
        "denoising_prefilter": "FAST",
        "max_bounces": 4,
        "diffuse_bounces": 2,
        "glossy_bounces": 2,
        "transmission_bounces": 4,
        "volume_bounces": 0,
        "transparent_bounces": 4,
        "auto_persistent_max": 0,
    },
    "draft-eevee": {
        "engine": "eevee",
        "width": 960,
        "samples": 16,
        "threshold": 0.03,
        "shutter": 0.20,
        "format": "png",
        "use_compositor": True,
        "eevee_raytracing": True,
        "volumetric_tile_size": "4",
        "denoising_quality": "HIGH",
        "denoising_prefilter": "ACCURATE",
        "max_bounces": 8,
        "diffuse_bounces": 3,
        "glossy_bounces": 4,
        "transmission_bounces": 8,
        "volume_bounces": 1,
        "transparent_bounces": 6,
        "auto_persistent_max": 0,
    },
    "preview-cycles-fast": {
        "engine": "cycles",
        "width": 640,
        "samples": 16,
        "threshold": 0.06,
        "shutter": 0.0,
        "format": "png",
        "use_compositor": True,
        "eevee_raytracing": False,
        "volumetric_tile_size": "8",
        "denoising_quality": "FAST",
        "denoising_prefilter": "FAST",
        "max_bounces": 4,
        "diffuse_bounces": 2,
        "glossy_bounces": 2,
        "transmission_bounces": 4,
        "volume_bounces": 0,
        "transparent_bounces": 4,
        "auto_persistent_max": 16,
    },
    "preview-cycles": {
        "engine": "cycles",
        "width": 640,
        "samples": 32,
        "threshold": 0.025,
        "shutter": 0.22,
        "format": "png",
        "use_compositor": True,
        "eevee_raytracing": False,
        "volumetric_tile_size": "4",
        "denoising_quality": "HIGH",
        "denoising_prefilter": "ACCURATE",
        "max_bounces": 8,
        "diffuse_bounces": 3,
        "glossy_bounces": 4,
        "transmission_bounces": 8,
        "volume_bounces": 1,
        "transparent_bounces": 6,
        "auto_persistent_max": 12,
    },
    "master": {
        "engine": "cycles",
        "width": 1280,
        "samples": 96,
        "threshold": 0.018,
        "shutter": 0.22,
        "format": "png",
        "use_compositor": True,
        "eevee_raytracing": True,
        "volumetric_tile_size": "4",
        "denoising_quality": "HIGH",
        "denoising_prefilter": "ACCURATE",
        "max_bounces": 8,
        "diffuse_bounces": 3,
        "glossy_bounces": 4,
        "transmission_bounces": 8,
        "volume_bounces": 1,
        "transparent_bounces": 6,
        "auto_persistent_max": 0,
    },
}


def resolve_engine_id(requested: str, available_engine_ids: set[str]) -> str:
    """Resolve logical engine ('workbench', 'eevee', 'cycles') across Blender 4.x / 5.x."""
    req = requested.lower()
    if req == "cycles":
        if "CYCLES" in available_engine_ids:
            return "CYCLES"
        raise RuntimeError(f"CYCLES unavailable in {sorted(available_engine_ids)}")
    if req == "workbench":
        if "BLENDER_WORKBENCH" in available_engine_ids:
            return "BLENDER_WORKBENCH"
        raise RuntimeError(f"BLENDER_WORKBENCH unavailable in {sorted(available_engine_ids)}")
    if req == "eevee":
        for cand in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
            if cand in available_engine_ids:
                return cand
        raise RuntimeError(f"No EEVEE engine found in {sorted(available_engine_ids)}")
    raise ValueError(f"Unknown logical engine: {requested}")


def parse_border(spec: str | None) -> tuple[float, float, float, float] | None:
    """Parse normalized render border 'x0,y0,x1,y1' where 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1."""
    if not spec:
        return None
    parts = [float(x.strip()) for x in spec.split(",")]
    if len(parts) != 4:
        raise ValueError(f"Border must have 4 comma-separated floats (x0,y0,x1,y1): {spec}")
    x0, y0, x1, y1 = parts
    if not (0.0 <= x0 < x1 <= 1.0 and 0.0 <= y0 < y1 <= 1.0):
        raise ValueError(f"Invalid border bounds (need 0<=x0<x1<=1 and 0<=y0<y1<=1): {spec}")
    return (x0, y0, x1, y1)


def apply_preset_defaults(opt) -> None:
    preset = PRESETS[opt.preset]
    for key in (
        "engine",
        "width",
        "samples",
        "threshold",
        "shutter",
        "format",
        "use_compositor",
        "eevee_raytracing",
        "volumetric_tile_size",
        "denoising_quality",
        "denoising_prefilter",
        "max_bounces",
        "diffuse_bounces",
        "glossy_bounces",
        "transmission_bounces",
        "volume_bounces",
        "transparent_bounces",
        "auto_persistent_max",
    ):
        if getattr(opt, key, None) is None:
            setattr(opt, key, preset[key])
    if opt.preset == "master" and opt.format != "png":
        raise ValueError("Master preset requires lossless PNG output for CRC32 verification.")


def parse_frame_spec(spec: str) -> list[int]:
    frames: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            pieces = [int(x) for x in part.split("-")]
            if len(pieces) == 2:
                lo, hi, step = pieces[0], pieces[1], 1
            elif len(pieces) == 3:
                lo, hi, step = pieces
            else:
                raise ValueError(f"Invalid frame range: {part}")
            frames.extend(range(lo, hi + 1, step))
        else:
            frames.append(int(part))
    return frames


def complete_png(path: Path, width: int, height: int | None = None) -> bool:
    """Verify full PNG structure & CRC32 of every chunk (IHDR, IDAT, IEND).
    Rejects truncated files, wrong dimensions, or single-bit IDAT corruptions.
    """
    if height is None:
        height = round(width * 9 / 16)
    if not path.is_file() or path.stat().st_size < 48:
        return False
    data = memoryview(path.read_bytes())
    if data[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        return False
    if struct.unpack_from(">IIBB", data, 16) != (width, height, 8, 2):
        return False
    off = 8
    idat_bytes = 0
    while off + 12 <= len(data):
        length = struct.unpack_from(">I", data, off)[0]
        end = off + 8 + length
        if end + 4 > len(data):
            return False
        if zlib.crc32(data[off + 4 : end]) != struct.unpack_from(">I", data, end)[0]:
            return False
        tag = data[off + 4 : off + 8]
        if tag == b"IDAT":
            idat_bytes += length
        if tag == b"IEND":
            return idat_bytes > 0 and length == 0 and end + 4 == len(data)
        off = end + 4
    return False


def complete_jpeg(path: Path) -> bool:
    """Fast structural validation for draft JPEGs (SOI + EOI markers, non-empty)."""
    if not path.is_file() or path.stat().st_size < 128:
        return False
    data = path.read_bytes()
    return data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9"


def complete_image(path: Path, width: int, height: int, fmt: str, cropped: bool = False) -> bool:
    if fmt == "jpeg":
        return complete_jpeg(path)
    if cropped:
        # When crop_to_border is enabled, dimensions are smaller than full width/height.
        if not path.is_file() or path.stat().st_size < 48:
            return False
        raw = path.read_bytes()
        if raw[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
            return False
        cw, ch = struct.unpack_from(">II", raw, 16)
        return complete_png(path, cw, ch)
    return complete_png(path, width, height)


def enforce_immutability(out_dir: Path, immutable_dirs: list[Path]) -> None:
    resolved_out = out_dir.resolve()
    for protected in immutable_dirs:
        resolved_prot = protected.resolve()
        if resolved_out == resolved_prot or resolved_prot in resolved_out.parents:
            raise ValueError(f"Refusing to write into immutable directory: {resolved_prot}")


def apply_patch_scripts(scene, patch_scripts: list[str]) -> list[str]:
    """Hot-reload lighting/look Python modules in-memory without rebuilding scene.blend.

    Dispatch order per script:
      1. If module defines `apply_patch(scene)` -> call it.
      2. Else if module defines `build_lighting(scene)` -> call it.
      3. Else if module defines `setup_lighting(scene)` -> call it.
      4. Else execute top-level module code via runpy.run_path.
    """
    applied: list[str] = []
    for raw_path in patch_scripts:
        p = Path(raw_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Patch script not found: {p}")
        parent_str = str(p.parent)
        if parent_str not in sys.path:
            sys.path.insert(0, parent_str)
        spec = importlib.util.spec_from_file_location(f"_cinema_patch_{len(applied)}", str(p))
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not load patch script: {p}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if callable(getattr(mod, "apply_patch", None)):
            mod.apply_patch(scene)
        elif callable(getattr(mod, "build_lighting", None)):
            mod.build_lighting(scene)
        elif callable(getattr(mod, "setup_lighting", None)):
            mod.setup_lighting(scene)
        elif not any(callable(getattr(mod, fn, None)) for fn in ("apply_patch", "build_lighting", "setup_lighting")):
            # Top-level side effects already ran during exec_module; allow explicit main() if present.
            if callable(getattr(mod, "main", None)):
                mod.main()
        applied.append(str(p))
    return applied


def resolve_persistent_data(opt, frame_count: int) -> bool:
    """Resolve persistent_data policy: explicit flag wins, else auto-enable for short Cycles previews."""
    if getattr(opt, "persistent_data", False):
        return True
    if getattr(opt, "no_persistent_data", False):
        return False
    auto_max = getattr(opt, "auto_persistent_max", 0) or 0
    return opt.engine.lower() == "cycles" and auto_max > 0 and frame_count <= auto_max


def configure_render(scene, opt, frame_count: int = 1) -> str:
    import bpy

    available = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    # Blender 5.1 omits dynamically registered engines (CYCLES, BLENDER_WORKBENCH) from static enum_items.
    probe_map = {
        "cycles": ("CYCLES",),
        "workbench": ("BLENDER_WORKBENCH",),
        "eevee": ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"),
    }
    for cand in probe_map.get(opt.engine.lower(), ()):
        if cand not in available:
            try:
                scene.render.engine = cand
                available.add(scene.render.engine)
            except Exception:
                pass
    engine_id = resolve_engine_id(opt.engine, available)
    scene.render.engine = engine_id

    r = scene.render
    r.use_sequencer = False
    r.use_compositing = bool(opt.use_compositor)
    r.resolution_percentage = 100
    r.resolution_x = opt.width
    r.resolution_y = opt.height or round(opt.width * 9 / 16)
    r.fps = opt.fps
    r.film_transparent = False
    if opt.format == "jpeg":
        r.image_settings.file_format = "JPEG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.quality = opt.jpeg_quality
    else:
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "8"
        r.image_settings.compression = 0 if opt.preset != "master" else 22
    r.use_motion_blur = opt.shutter > 0
    r.motion_blur_shutter = opt.shutter
    r.compositor_device = "GPU" if opt.device != "CPU" else "CPU"
    r.compositor_precision = "FULL" if opt.preset == "master" else "AUTO"

    border = parse_border(getattr(opt, "border", None))
    if border is not None:
        r.use_border = True
        r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = border
        r.use_crop_to_border = bool(getattr(opt, "crop_to_border", False))
    else:
        r.use_border = False
        r.use_crop_to_border = False

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = opt.look
    scene.view_settings.gamma = 1.0

    if engine_id == "CYCLES":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        if opt.device != "CPU":
            prefs.compute_device_type = opt.device
            prefs.refresh_devices()
            for dev in prefs.devices:
                dev.use = dev.type == opt.device
            if not any(d.use and d.type == opt.device for d in prefs.devices):
                raise RuntimeError(f"No active {opt.device} device found for Cycles.")
            scene.cycles.device = "GPU"
        else:
            scene.cycles.device = "CPU"

        r.use_persistent_data = resolve_persistent_data(opt, frame_count)
        c = scene.cycles
        c.samples = opt.samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = opt.threshold
        c.adaptive_min_samples = min(24, max(4, int(opt.samples * 0.35)))
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = opt.device != "CPU"
        if hasattr(c, "denoising_quality"):
            c.denoising_quality = opt.denoising_quality
        c.denoising_prefilter = opt.denoising_prefilter
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        c.use_animated_seed = False
        c.max_bounces = opt.max_bounces
        c.diffuse_bounces = opt.diffuse_bounces
        c.glossy_bounces = opt.glossy_bounces
        c.transmission_bounces = opt.transmission_bounces
        c.volume_bounces = opt.volume_bounces
        c.transparent_max_bounces = opt.transparent_bounces
        c.sample_clamp_direct = 24.0
        c.sample_clamp_indirect = 4.0
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.blur_glossy = 0.8
        c.use_light_tree = True
    elif engine_id in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        r.use_persistent_data = False
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = opt.samples
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = bool(opt.eevee_raytracing)
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True
        if hasattr(eevee, "volumetric_tile_size"):
            eevee.volumetric_tile_size = str(opt.volumetric_tile_size)
        if not opt.eevee_raytracing:
            if hasattr(eevee, "use_fast_gi"):
                eevee.use_fast_gi = False
            if hasattr(eevee, "shadow_resolution_scale"):
                eevee.shadow_resolution_scale = 0.5
            if hasattr(eevee, "shadow_ray_count"):
                eevee.shadow_ray_count = 1
            if hasattr(eevee, "shadow_step_count"):
                eevee.shadow_step_count = 3
            if hasattr(eevee, "volumetric_samples"):
                eevee.volumetric_samples = 16
            if hasattr(eevee, "use_volumetric_shadows"):
                eevee.use_volumetric_shadows = False
            if hasattr(eevee, "use_bokeh_jittered"):
                eevee.use_bokeh_jittered = False
    elif engine_id == "BLENDER_WORKBENCH":
        r.use_persistent_data = False
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_cavity = True

    return engine_id


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--preset", choices=sorted(PRESETS.keys()), default="master")
    p.add_argument("--engine", choices=["workbench", "eevee", "cycles"], default=None)
    p.add_argument("--frames", required=True, help="e.g. 1,24,48,72 or 1-96 or 1-96-2")
    p.add_argument("--out", required=True, help="Output directory for rendered frames")
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--height", type=int, default=0, help="0 = auto 16:9")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--threshold", type=float, default=None)
    p.add_argument("--shutter", type=float, default=None)
    p.add_argument("--format", choices=["png", "jpeg"], default=None)
    p.add_argument("--jpeg-quality", type=int, default=85)
    p.add_argument("--device", default="METAL")
    p.add_argument("--look", default="AgX - Medium High Contrast")
    p.add_argument("--persistent-data", action="store_true", help="Force persistent data ON")
    p.add_argument("--no-persistent-data", action="store_true", help="Force persistent data OFF")
    p.add_argument("--auto-persistent-max", type=int, default=None, help="Auto-enable persistent data for <= N Cycles frames")
    p.add_argument("--use-compositor", dest="use_compositor", action="store_true", default=None)
    p.add_argument("--no-compositor", dest="use_compositor", action="store_false", default=None)
    p.add_argument("--raytracing", dest="eevee_raytracing", action="store_true", default=None)
    p.add_argument("--no-raytracing", dest="eevee_raytracing", action="store_false", default=None)
    p.add_argument("--volumetric-tile-size", choices=["2", "4", "8", "16"], default=None)
    p.add_argument("--denoising-quality", choices=["FAST", "BALANCED", "HIGH"], default=None)
    p.add_argument("--denoising-prefilter", choices=["NONE", "FAST", "ACCURATE"], default=None)
    p.add_argument("--border", default=None, help="Render region x0,y0,x1,y1 in [0,1] (e.g. 0.25,0.25,0.75,0.75)")
    p.add_argument("--crop-to-border", action="store_true", help="Crop output image to border dimensions")
    p.add_argument("--patch-script", action="append", default=[], help="Hot-reload Python script before rendering (e.g. scripts/lighting.py)")
    p.add_argument("--only-missing", action="store_true")
    p.add_argument("--immutable-dir", action="append", default=[], help="Directories forbidden to overwrite")
    p.add_argument("--max-bounces", type=int, default=None)
    p.add_argument("--diffuse-bounces", type=int, default=None)
    p.add_argument("--glossy-bounces", type=int, default=None)
    p.add_argument("--transmission-bounces", type=int, default=None)
    p.add_argument("--volume-bounces", type=int, default=None)
    p.add_argument("--transparent-bounces", type=int, default=None)
    opt = p.parse_args(argv)
    apply_preset_defaults(opt)
    return opt


def render_frames(scene, opt) -> dict:
    """Execute a full render pass against an already-loaded Blender scene."""
    import bpy

    out = Path(opt.out).resolve()
    height = opt.height or round(opt.width * 9 / 16)
    enforce_immutability(out, [Path(d) for d in opt.immutable_dir])
    out.mkdir(parents=True, exist_ok=True)

    if getattr(opt, "patch_script", None):
        applied = apply_patch_scripts(scene, opt.patch_script)
        print(f"HOT-PATCHED scene with: {applied}", flush=True)

    frames = parse_frame_spec(opt.frames)
    engine_id = configure_render(scene, opt, frame_count=len(frames))
    ext = "jpg" if opt.format == "jpeg" else "png"
    cropped = bool(getattr(opt, "border", None) and getattr(opt, "crop_to_border", False))

    t_pass = time.time()
    rendered = 0
    skipped = 0
    for f in frames:
        dest = out / f"{f:04d}.{ext}"
        if opt.only_missing and complete_image(dest, opt.width, height, opt.format, cropped=cropped):
            skipped += 1
            continue
        t0 = time.time()
        scene.frame_set(f)
        pending = out / f".{f:04d}.partial.{ext}"
        scene.render.filepath = str(pending)
        bpy.ops.render.render(write_still=True)
        if not complete_image(pending, opt.width, height, opt.format, cropped=cropped):
            raise IOError(f"Incomplete or corrupt {ext.upper()} produced for frame {f}")
        os.replace(pending, dest)
        elapsed = round(time.time() - t0, 3)
        rendered += 1
        rec = {
            "frame": f,
            "preset": opt.preset,
            "engine": engine_id,
            "format": opt.format,
            "start": round(t0, 3),
            "seconds": elapsed,
            "width": opt.width,
            "height": height,
            "samples": opt.samples,
            "threshold": opt.threshold,
            "shutter": opt.shutter,
            "persistent_data": bool(scene.render.use_persistent_data),
            "border": getattr(opt, "border", None),
        }
        with open(out / "timing.jsonl", "a", encoding="utf-8") as log:
            log.write(json.dumps(rec) + "\n")
        print(f"COMPLETED [{opt.preset}/{engine_id}] frame {f:04d} in {elapsed:.2f}s -> {dest}", flush=True)

    return {
        "preset": opt.preset,
        "engine": engine_id,
        "format": opt.format,
        "frames_total": len(frames),
        "frames_rendered": rendered,
        "frames_skipped": skipped,
        "seconds": round(time.time() - t_pass, 3),
        "out": str(out),
    }


def main():
    import bpy

    opt = parse_args()
    render_frames(bpy.context.scene, opt)


if __name__ == "__main__":
    main()
