"""Stage 2/3/4: Topic-agnostic Blender renderer supporting fast pre-production drafts
(Workbench playblast, EEVEE real-time draft, Cycles preview) and Cycles GPU master renders,
with atomic PNG CRC integrity checks, safe --only-missing resume, and immutability guards.

Presets:
  - playblast      : Workbench 640x360, no raytracing (~5-15s for 240 frames)
  - draft-eevee    : EEVEE 960x540, 16 samples (~30s-2m for 240 frames)
  - preview-cycles : Cycles GPU 640x360, 32 samples, OIDN (~1-3m for 6 hero frames)
  - master         : Cycles GPU 1280x720, 96 samples, OIDN High, fixed seed

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
      --python-exit-code 1 -P scaffold/render_runner.py -- \
      --preset draft-eevee --frames 1-240 --out renders/draft_eevee --only-missing
"""
import argparse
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
    },
    "draft-eevee": {
        "engine": "eevee",
        "width": 960,
        "samples": 16,
        "threshold": 0.03,
        "shutter": 0.20,
    },
    "preview-cycles": {
        "engine": "cycles",
        "width": 640,
        "samples": 32,
        "threshold": 0.025,
        "shutter": 0.22,
    },
    "master": {
        "engine": "cycles",
        "width": 1280,
        "samples": 96,
        "threshold": 0.018,
        "shutter": 0.22,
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


def apply_preset_defaults(opt) -> None:
    preset = PRESETS[opt.preset]
    if opt.engine is None:
        opt.engine = preset["engine"]
    if opt.width is None:
        opt.width = preset["width"]
    if opt.samples is None:
        opt.samples = preset["samples"]
    if opt.threshold is None:
        opt.threshold = preset["threshold"]
    if opt.shutter is None:
        opt.shutter = preset["shutter"]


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


def enforce_immutability(out_dir: Path, immutable_dirs: list[Path]) -> None:
    resolved_out = out_dir.resolve()
    for protected in immutable_dirs:
        resolved_prot = protected.resolve()
        if resolved_out == resolved_prot or resolved_prot in resolved_out.parents:
            raise ValueError(f"Refusing to write into immutable directory: {resolved_prot}")


def configure_render(scene, opt) -> str:
    import bpy

    available = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    # Blender 5.1 ignores dynamically registered Cycles in static RNA enum_items.
    if opt.engine.lower() == "cycles" and "CYCLES" not in available:
        scene.render.engine = "CYCLES"
        available.add(scene.render.engine)
    engine_id = resolve_engine_id(opt.engine, available)
    scene.render.engine = engine_id

    r = scene.render
    r.use_sequencer = False
    r.resolution_percentage = 100
    r.resolution_x = opt.width
    r.resolution_y = opt.height or round(opt.width * 9 / 16)
    r.fps = opt.fps
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 22
    r.use_motion_blur = opt.shutter > 0
    r.motion_blur_shutter = opt.shutter
    r.compositor_device = "GPU" if opt.device != "CPU" else "CPU"
    r.compositor_precision = "FULL"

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

        r.use_persistent_data = bool(opt.persistent_data)
        c = scene.cycles
        c.samples = opt.samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = opt.threshold
        c.adaptive_min_samples = min(24, max(4, int(opt.samples * 0.35)))
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = opt.device != "CPU"
        c.denoising_quality = "HIGH"
        c.denoising_prefilter = "ACCURATE"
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
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = opt.samples
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = True
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True
        if hasattr(eevee, "volumetric_tile_size"):
            eevee.volumetric_tile_size = "4"
    elif engine_id == "BLENDER_WORKBENCH":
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
    p.add_argument("--out", required=True, help="Output directory for PNG frames")
    p.add_argument("--width", type=int, default=None)
    p.add_argument("--height", type=int, default=0, help="0 = auto 16:9")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--samples", type=int, default=None)
    p.add_argument("--threshold", type=float, default=None)
    p.add_argument("--shutter", type=float, default=None)
    p.add_argument("--device", default="METAL")
    p.add_argument("--look", default="AgX - Medium High Contrast")
    p.add_argument("--persistent-data", action="store_true", help="Off by default for multi-hundred-frame stability")
    p.add_argument("--only-missing", action="store_true")
    p.add_argument("--immutable-dir", action="append", default=[], help="Directories forbidden to overwrite")
    p.add_argument("--max-bounces", type=int, default=8)
    p.add_argument("--diffuse-bounces", type=int, default=3)
    p.add_argument("--glossy-bounces", type=int, default=4)
    p.add_argument("--transmission-bounces", type=int, default=8)
    p.add_argument("--volume-bounces", type=int, default=1)
    p.add_argument("--transparent-bounces", type=int, default=6)
    opt = p.parse_args(argv)
    apply_preset_defaults(opt)
    return opt


def main():
    import bpy

    opt = parse_args()
    out = Path(opt.out).resolve()
    height = opt.height or round(opt.width * 9 / 16)
    enforce_immutability(out, [Path(d) for d in opt.immutable_dir])
    out.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    engine_id = configure_render(scene, opt)
    frames = parse_frame_spec(opt.frames)

    for f in frames:
        dest = out / f"{f:04d}.png"
        if opt.only_missing and complete_png(dest, opt.width, height):
            continue
        t0 = time.time()
        scene.frame_set(f)
        pending = out / f".{f:04d}.partial.png"
        scene.render.filepath = str(pending)
        bpy.ops.render.render(write_still=True)
        if not complete_png(pending, opt.width, height):
            raise IOError(f"Incomplete or corrupt PNG produced for frame {f}")
        os.replace(pending, dest)
        elapsed = round(time.time() - t0, 3)
        rec = {
            "frame": f,
            "preset": opt.preset,
            "engine": engine_id,
            "start": round(t0, 3),
            "seconds": elapsed,
            "width": opt.width,
            "height": height,
            "samples": opt.samples,
            "threshold": opt.threshold,
            "shutter": opt.shutter,
        }
        with open(out / "timing.jsonl", "a", encoding="utf-8") as log:
            log.write(json.dumps(rec) + "\n")
        print(f"COMPLETED [{opt.preset}/{engine_id}] frame {f:04d} in {elapsed:.2f}s -> {dest}", flush=True)


if __name__ == "__main__":
    main()
