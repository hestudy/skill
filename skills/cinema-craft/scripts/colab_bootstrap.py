"""Stage 4B (Colab Linux GPU side): Idempotent headless Cycles farm runner.

Intended to be executed inside a Google Colab runtime (via colab-mcp):
  1. Verifies NVIDIA GPU tier (L4 / A100 / H100 / L40S / RTX); warns/blocks on CPU or free T4.
  2. Downloads & caches official Linux x64 Blender (matching local version, e.g. 5.1.2).
  3. Probes OPTIX (with automatic fallback to CUDA) on headless Linux.
  4. Renders missing/corrupt frames atomically into persistent checkpoint dir (Google Drive if mounted).
  5. Muxes H.264 High +faststart MP4, runs verify_delivery.py + contact_sheet.py, and packs
     only lightweight deliverables into colab_result.tar.gz (~15-25 MB) for fast download.

Usage inside Colab:
  python scaffold/colab_bootstrap.py --bundle /content/colab_bundle.tar.gz \
      --work-dir /content/render_job --checkpoint-dir /content/drive/MyDrive/blender_jobs/job1
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path


def classify_gpu(gpu_name: str) -> dict:
    """Classify NVIDIA GPU for Cycles speedup vs Apple M1 Max (~1x baseline)."""
    name = gpu_name.strip()
    upper = name.upper()
    if any(k in upper for k in ("H100", "H200", "B100", "B200")):
        return {"gpu": name, "tier": "flagship", "backend": "OPTIX", "est_speedup_vs_m1max": "8-12x", "recommended": True}
    if any(k in upper for k in ("RTX PRO 6000", "BLACKWELL", "5090", "4090", "L40S", "L40", "RTX 6000")):
        return {"gpu": name, "tier": "rt_flagship", "backend": "OPTIX", "est_speedup_vs_m1max": "12-20x", "recommended": True}
    if "A100" in upper:
        return {"gpu": name, "tier": "datacenter_high", "backend": "OPTIX", "est_speedup_vs_m1max": "5-7x", "recommended": True}
    if any(k in upper for k in ("L4", "A10", "3090", "4080", "3080")):
        return {"gpu": name, "tier": "pro_fast", "backend": "OPTIX", "est_speedup_vs_m1max": "3-5x", "recommended": True}
    if "T4" in upper:
        return {"gpu": name, "tier": "free_entry", "backend": "OPTIX", "est_speedup_vs_m1max": "0.9-1.1x", "recommended": False}
    if not name:
        return {"gpu": "NONE", "tier": "cpu_only", "backend": "CPU", "est_speedup_vs_m1max": "<0.3x", "recommended": False}
    return {"gpu": name, "tier": "other_gpu", "backend": "OPTIX", "est_speedup_vs_m1max": "unknown", "recommended": True}


def blender_linux_url(version: str) -> str:
    m = re.match(r"^(\d+\.\d+)\.\d+$", version.strip())
    if not m:
        raise ValueError(f"Expected X.Y.Z Blender version, got: {version}")
    minor = m.group(1)
    return f"https://download.blender.org/release/Blender{minor}/blender-{version}-linux-x64.tar.xz"


def detect_nvidia_gpu() -> str:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out.splitlines()[0] if out else ""
    except Exception:
        return ""


def ensure_blender(version: str, install_root: Path, cache_dir: Path | None = None) -> Path:
    target_dir = install_root / f"blender-{version}-linux-x64"
    binary = target_dir / "blender"
    if binary.is_file():
        return binary

    install_root.mkdir(parents=True, exist_ok=True)
    archive_name = f"blender-{version}-linux-x64.tar.xz"
    cached_archive = (cache_dir / archive_name) if cache_dir else None
    local_archive = install_root / archive_name

    if cached_archive and cached_archive.is_file():
        archive = cached_archive
    else:
        url = blender_linux_url(version)
        print(f"Downloading Blender {version} from {url} ...", flush=True)
        urllib.request.urlretrieve(url, local_archive)
        if cached_archive:
            cached_archive.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(local_archive, cached_archive)
        archive = local_archive

    print(f"Extracting {archive} -> {install_root} ...", flush=True)
    subprocess.run(["tar", "-xf", str(archive), "-C", str(install_root)], check=True)
    if not binary.is_file():
        raise FileNotFoundError(f"Blender binary missing after extraction: {binary}")
    return binary


def select_working_backend(blender_bin: Path, probe_script: Path, work_dir: Path, preferred: str) -> str:
    candidates = [preferred, "CUDA"] if preferred == "OPTIX" else [preferred]
    for dev in candidates:
        res = subprocess.run(
            [
                str(blender_bin), "-b", "--factory-startup", "--python-exit-code", "1",
                "-P", str(probe_script), "--", "--device", dev,
                "--out", str(work_dir / f"renders/probe_{dev.lower()}.png"),
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            print(f"Cycles GPU probe succeeded with backend: {dev}", flush=True)
            return dev
        print(f"Cycles probe failed for {dev}: {res.stderr[-400:]}", flush=True)
    raise RuntimeError(f"No working Cycles GPU backend found among {candidates}")


def pack_results(work_dir: Path, frames_dir: Path, out_tar: Path) -> Path:
    out_tar.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(out_tar, "w:gz") as tf:
        for rel in [
            "output/master.mp4",
            "output/contact_sheet.png",
            "logs/delivery.json",
        ]:
            p = work_dir / rel
            if p.is_file():
                tf.add(p, arcname=rel)
        stills = work_dir / "output/stills"
        if stills.is_dir():
            for img in sorted(stills.glob("*.png")):
                tf.add(img, arcname=f"output/stills/{img.name}")
        timing = frames_dir / "timing.jsonl"
        if timing.is_file():
            tf.add(timing, arcname="logs/timing.jsonl")
    return out_tar


def parse_args(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--bundle", type=Path, required=True, help="Path to colab_bundle.tar.gz")
    p.add_argument("--work-dir", type=Path, default=Path("/content/render_job"))
    p.add_argument("--checkpoint-dir", type=Path, default=None, help="Persistent dir (e.g. Google Drive) for frames")
    p.add_argument("--cache-dir", type=Path, default=None, help="Persistent dir to cache Blender tarball")
    p.add_argument("--frames-override", default="", help="Override frame range for multi-Colab sharding (e.g. 1-120)")
    p.add_argument("--skip-master", action="store_true", help="Only render frames (for sharded workers)")
    p.add_argument("--allow-t4", action="store_true", help="Permit T4 GPU even though speedup vs M1 Max is ~1x")
    p.add_argument("--out-tar", type=Path, default=Path("/content/colab_result.tar.gz"))
    return p.parse_args(argv)


def main():
    opt = parse_args()
    gpu_raw = detect_nvidia_gpu()
    gpu_info = classify_gpu(gpu_raw)
    print("Detected GPU:", json.dumps(gpu_info), flush=True)
    if gpu_info["tier"] == "cpu_only":
        raise RuntimeError("No NVIDIA GPU attached! Switch Colab Runtime -> GPU (A100/L4) first.")
    if gpu_info["tier"] == "free_entry" and not opt.allow_t4:
        raise RuntimeError(
            "Free T4 detected (~1x Apple M1 Max). Switch Colab Runtime to L4 or A100 "
            "(Google AI Ultra) or pass --allow-t4 to proceed anyway."
        )

    work_dir = opt.work_dir.resolve()
    work_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(opt.bundle, "r:gz") as tf:
        tf.extractall(work_dir)

    job = json.loads((work_dir / "job.json").read_text(encoding="utf-8"))
    blender_bin = ensure_blender(job.get("blender_version", "5.1.2"), Path("/content/blender_install"), opt.cache_dir)
    backend = select_working_backend(blender_bin, work_dir / "scaffold/probe.py", work_dir, gpu_info["backend"])

    frames_dir = (opt.checkpoint_dir / "frames").resolve() if opt.checkpoint_dir else (work_dir / "renders/frames")
    frames_dir.mkdir(parents=True, exist_ok=True)
    frame_spec = opt.frames_override or job["frames"]

    subprocess.run(
        [
            str(blender_bin), "-b", "--factory-startup", str(work_dir / job["blend"]),
            "--python-exit-code", "1", "-P", str(work_dir / "scaffold/render_runner.py"), "--",
            "--preset", "master", "--device", backend,
            "--frames", frame_spec, "--out", str(frames_dir),
            "--width", str(job["width"]), "--fps", str(job["fps"]),
            "--samples", str(job["samples"]), "--threshold", str(job["threshold"]),
            "--shutter", str(job["shutter"]), "--only-missing",
        ],
        check=True,
    )

    if opt.skip_master:
        print(f"Sharded frames completed in {frames_dir}", flush=True)
        return

    out_mp4 = work_dir / "output/master.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    audio_wav = work_dir / "output/audio.wav"
    ffmpeg = shutil.which("ffmpeg") or "/usr/bin/ffmpeg"
    ffprobe = shutil.which("ffprobe") or "/usr/bin/ffprobe"

    ff_cmd = [
        ffmpeg, "-y", "-loglevel", "error",
        "-framerate", str(job["fps"]), "-start_number", str(job["start"]),
        "-i", str(frames_dir / "%04d.png"),
    ]
    if audio_wav.is_file():
        ff_cmd += ["-i", str(audio_wav)]
    ff_cmd += [
        "-c:v", "libx264", "-profile:v", "high", "-crf", "17", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
    ]
    if audio_wav.is_file():
        ff_cmd += ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-shortest"]
    ff_cmd += ["-movflags", "+faststart", str(out_mp4)]
    subprocess.run(ff_cmd, check=True)

    # Verify delivery & build hero contact sheet
    sys.path.insert(0, str(work_dir / "scaffold"))
    import contact_sheet
    import verify_delivery

    report = {
        "gpu": gpu_info,
        "backend": backend,
        "sequence": verify_delivery.inspect_frames(frames_dir, job["start"], job["end"], job["width"]),
        "master": verify_delivery.check_master(
            out_mp4, frames_dir, job["start"], job["end"], job["width"],
            fps=job["fps"], wav_path=audio_wav if audio_wav.is_file() else None,
            ffmpeg=ffmpeg, ffprobe=ffprobe,
        ),
    }
    (work_dir / "logs").mkdir(parents=True, exist_ok=True)
    (work_dir / "logs/delivery.json").write_text(json.dumps(report, indent=2))

    heroes = [int(x.strip()) for x in job["heroes"].split(",") if x.strip()]
    contact_sheet.build_hero_sheet(
        frames_dir, heroes, work_dir / "output/contact_sheet.png", work_dir / "output/stills"
    )

    result_tar = pack_results(work_dir, frames_dir, opt.out_tar)
    print(f"Colab master complete -> {result_tar} ({result_tar.stat().st_size / (1024 * 1024):.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
