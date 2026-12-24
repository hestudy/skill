"""Stage 4B (Local side): Pack scene.blend (with packed images), scaffold scripts,
optional stereo audio, and job.json into a single compact tarball for Colab GPU rendering.

Usage:
  # Optional: pack textures into scene_packed.blend via Blender first:
  /Applications/Blender.app/Contents/MacOS/Blender -b scene.blend --python-expr \
      "import bpy; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath='scene_packed.blend')"

  python scaffold/pack_for_colab.py --blend scene_packed.blend \
      --frames 1-240 --width 1280 --fps 24 --samples 112 \
      --heroes 1,48,84,120,175,225 --audio output/audio.wav \
      --out colab_bundle.tar.gz
"""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path

REQUIRED_SCAFFOLD = [
    "probe.py",
    "render_runner.py",
    "contact_sheet.py",
    "verify_delivery.py",
    "colab_bootstrap.py",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_bundle(
    blend_path: Path,
    scaffold_dir: Path,
    out_tar: Path,
    job: dict,
    audio_path: Path | None = None,
) -> dict:
    if not blend_path.is_file():
        raise FileNotFoundError(f"Blend file not found: {blend_path}")
    for name in REQUIRED_SCAFFOLD:
        if not (scaffold_dir / name).is_file():
            raise FileNotFoundError(f"Missing required scaffold file: {scaffold_dir / name}")

    out_tar.parent.mkdir(parents=True, exist_ok=True)
    job_payload = dict(job)
    job_payload["blend"] = "scene.blend"
    job_payload["has_audio"] = bool(audio_path and audio_path.is_file())
    job_bytes = json.dumps(job_payload, indent=2).encode("utf-8")

    with tarfile.open(out_tar, "w:gz") as tf:
        tf.add(blend_path, arcname="scene.blend")
        for name in REQUIRED_SCAFFOLD:
            tf.add(scaffold_dir / name, arcname=f"scaffold/{name}")
        if audio_path and audio_path.is_file():
            tf.add(audio_path, arcname="output/audio.wav")
        import io

        info = tarfile.TarInfo(name="job.json")
        info.size = len(job_bytes)
        tf.addfile(info, io.BytesIO(job_bytes))

    return {
        "bundle": str(out_tar.resolve()),
        "size_mb": round(out_tar.stat().st_size / (1024 * 1024), 2),
        "sha256": sha256_file(out_tar),
        "job": job_payload,
    }


def parse_args(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--blend", type=Path, required=True)
    p.add_argument("--scaffold-dir", type=Path, default=Path(__file__).resolve().parent)
    p.add_argument("--frames", required=True, help="e.g. 1-240 or 1-120 for sharded workers")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, required=True)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--samples", type=int, default=96)
    p.add_argument("--threshold", type=float, default=0.018)
    p.add_argument("--shutter", type=float, default=0.22)
    p.add_argument("--heroes", default="1,20,38,58,78,96")
    p.add_argument("--blender-version", default="5.1.2")
    p.add_argument("--audio", type=Path, default=None)
    p.add_argument("--out", type=Path, default=Path("colab_bundle.tar.gz"))
    return p.parse_args(argv)


def main():
    opt = parse_args()
    job = {
        "frames": opt.frames,
        "start": opt.start,
        "end": opt.end,
        "width": opt.width,
        "fps": opt.fps,
        "samples": opt.samples,
        "threshold": opt.threshold,
        "shutter": opt.shutter,
        "heroes": opt.heroes,
        "blender_version": opt.blender_version,
    }
    meta = build_bundle(opt.blend, opt.scaffold_dir, opt.out, job, audio_path=opt.audio)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
