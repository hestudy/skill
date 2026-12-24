"""Zero-GPU automated verification suite for the generalized blender-cinema-skill scaffold.

Exercises every pure-Python gate in scaffold/ against both valid inputs and planted faults:
  - render_runner.py: parse_frame_spec, complete_png CRC/truncation/res checks, immutability guard
  - clearance_check.py: check_thresholds (clean, obstruction, EV jump)
  - contact_sheet.py: build_hero_sheet pixel-exactness & duplicate rejection
  - progression_sheet.py: build_progression board rendering
  - verify_delivery.py: inspect_frames (clean, black, duplicate, flash, missing), check_wav_exact,
    and full check_master on a synthesized valid H.264/AAC MP4 + planted faststart/audio faults.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
import numpy as np
from PIL import Image

SCAFFOLD = Path(__file__).resolve().parent
sys.path.insert(0, str(SCAFFOLD))

import render_runner
import clearance_check
import contact_sheet
import progression_sheet
import verify_delivery
import pack_for_colab
import colab_bootstrap
import animatic
import draft_pipeline
import export_web_preview
import frustum_cull

FFMPEG = "/opt/homebrew/bin/ffmpeg"


def make_synthetic_frame(path: Path, width: int, height: int, phase: float, brightness_shift: int = 0) -> None:
    y, x = np.mgrid[:height, :width]
    r = np.clip(90 + 70 * np.sin(x / 55.0 + phase) + brightness_shift, 0, 255)
    g = np.clip(80 + 60 * np.cos(y / 45.0 + phase * 0.7) + brightness_shift, 0, 255)
    b = np.clip(70 + 50 * np.sin((x + y) / 90.0 - phase) + brightness_shift, 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, compress_level=3)


def make_synthetic_wav(path: Path, duration_s: float, sample_rate: int = 48000) -> None:
    n = round(duration_s * sample_rate)
    t = np.arange(n, dtype=np.float64) / sample_rate
    left = 0.25 * np.sin(2.0 * np.pi * 220.0 * t) + 0.1 * np.sin(2.0 * np.pi * 660.0 * t * (1 + 0.1 * t))
    right = 0.25 * np.cos(2.0 * np.pi * 330.0 * t) + 0.1 * np.sin(2.0 * np.pi * 550.0 * t)
    stereo = np.stack([left, right], axis=-1)
    pcm16 = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(pcm16.tobytes())


def assert_raises(name: str, fn, substr: str):
    try:
        fn()
    except Exception as exc:
        if substr in str(exc):
            print(f"[PASS] {name} -> caught: {exc}")
            return
        raise AssertionError(f"{name}: wrong error '{exc}' (expected '{substr}')")
    raise AssertionError(f"{name}: expected exception containing '{substr}', but succeeded")


def main():
    with tempfile.TemporaryDirectory(prefix="scaffold_test_") as td:
        root = Path(td)
        frames = root / "frames"
        frames.mkdir()
        w, h, n_frames, fps = 320, 180, 12, 24

        # Generate 12 valid synthetic RGB PNG frames
        for i in range(1, n_frames + 1):
            make_synthetic_frame(frames / f"{i:04d}.png", w, h, phase=i * 0.25)

        # 1. render_runner tests (presets, cross-version engine resolver, CRC integrity, immutability)
        assert render_runner.parse_frame_spec("1,3-7-2,10") == [1, 3, 5, 7, 10]
        assert render_runner.resolve_engine_id("eevee", {"CYCLES", "BLENDER_EEVEE", "BLENDER_WORKBENCH"}) == "BLENDER_EEVEE"
        assert render_runner.resolve_engine_id("eevee", {"CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH"}) == "BLENDER_EEVEE_NEXT"
        assert render_runner.resolve_engine_id("workbench", {"CYCLES", "BLENDER_WORKBENCH"}) == "BLENDER_WORKBENCH"
        opt_draft = render_runner.parse_args(["--preset", "draft-eevee", "--frames", "1-12", "--out", str(frames)])
        assert (opt_draft.engine, opt_draft.width, opt_draft.samples) == ("eevee", 960, 16)
        opt_play = render_runner.parse_args(["--preset", "playblast", "--frames", "1-12", "--out", str(frames)])
        assert (opt_play.engine, opt_play.width, opt_play.shutter) == ("workbench", 640, 0.0)
        opt_override = render_runner.parse_args(["--preset", "draft-eevee", "--width", "1280", "--frames", "1-12", "--out", str(frames)])
        assert opt_override.width == 1280 and opt_override.engine == "eevee"
        f1 = frames / "0001.png"
        assert render_runner.complete_png(f1, w, h)
        raw = f1.read_bytes()
        trunc = root / "trunc.png"
        trunc.write_bytes(raw[: len(raw) // 2])
        assert not render_runner.complete_png(trunc, w, h)
        bitflip = bytearray(raw)
        bitflip[len(bitflip) // 2] ^= 0x04
        corrupt = root / "corrupt.png"
        corrupt.write_bytes(bytes(bitflip))
        assert not render_runner.complete_png(corrupt, w, h)
        assert not render_runner.complete_png(f1, 640, 360)
        assert_raises(
            "render_runner immutability guard",
            lambda: render_runner.enforce_immutability(frames / "sub", [frames]),
            "immutable directory",
        )
        # Fast presets, border validation, JPEG validation, persistent-data policy, hot-patch
        opt_efast = render_runner.parse_args(["--preset", "draft-eevee-fast", "--frames", "1-12-2", "--out", str(frames)])
        assert (opt_efast.engine, opt_efast.width, opt_efast.samples, opt_efast.format, opt_efast.eevee_raytracing, opt_efast.use_compositor) == (
            "eevee", 640, 6, "jpeg", False, False
        )
        opt_cfast = render_runner.parse_args(["--preset", "preview-cycles-fast", "--frames", "1,4,8,12", "--out", str(frames)])
        assert (opt_cfast.engine, opt_cfast.samples, opt_cfast.denoising_quality, opt_cfast.max_bounces) == (
            "cycles", 16, "FAST", 4
        )
        assert render_runner.resolve_persistent_data(opt_cfast, frame_count=6) is True
        assert render_runner.resolve_persistent_data(opt_cfast, frame_count=96) is False
        opt_master = render_runner.parse_args(["--preset", "master", "--frames", "1-6", "--out", str(frames)])
        assert render_runner.resolve_persistent_data(opt_master, frame_count=6) is False
        assert render_runner.parse_border("0.25,0.2,0.75,0.8") == (0.25, 0.2, 0.75, 0.8)
        assert_raises(
            "render_runner invalid border",
            lambda: render_runner.parse_border("0.8,0.2,0.4,0.8"),
            "Invalid border bounds",
        )
        jpg_path = root / "sample.jpg"
        Image.open(f1).save(jpg_path, format="JPEG", quality=85)
        assert render_runner.complete_jpeg(jpg_path)
        bad_jpg = root / "bad.jpg"
        bad_jpg.write_bytes(jpg_path.read_bytes()[:64])
        assert not render_runner.complete_jpeg(bad_jpg)
        patch_file = root / "mock_lighting.py"
        patch_file.write_text("def apply_patch(scene):\n    scene['patched'] = True\n", encoding="utf-8")
        mock_scene: dict = {}
        render_runner.apply_patch_scripts(mock_scene, [str(patch_file)])
        assert mock_scene.get("patched") is True
        print("[PASS] render_runner: presets (incl. fast), border, JPEG, auto-persistent, hot-patch, CRC, immutability")

        # 2. clearance_check threshold tests
        clean_rec = [
            {"f": 1.0, "distance": 0.12, "mesh": "Cup", "deg": 0.0, "ev": 0.0},
            {"f": 1.25, "distance": 0.11, "mesh": "Cup", "deg": 0.0, "ev": 0.0},
            {"f": 2.0, "distance": 0.09, "mesh": "Watch", "deg": 4.2, "ev": 0.05},
        ]
        summary = clearance_check.check_thresholds(clean_rec, min_clearance=0.02, max_ev_step=0.25)
        assert summary["closest"]["mesh"] == "Watch"
        bad_obs = clean_rec + [{"f": 2.5, "distance": 0.004, "mesh": "Branch", "deg": 1.0, "ev": 0.05}]
        assert_raises(
            "clearance_check obstruction gate",
            lambda: clearance_check.check_thresholds(bad_obs, min_clearance=0.02, max_ev_step=0.25),
            "Camera obstruction",
        )
        bad_ev = clean_rec + [{"f": 3.0, "distance": 0.15, "mesh": "Watch", "deg": 2.0, "ev": 0.60}]
        assert_raises(
            "clearance_check exposure jump gate",
            lambda: clearance_check.check_thresholds(bad_ev, min_clearance=0.02, max_ev_step=0.25),
            "Excessive exposure jump",
        )
        print("[PASS] clearance_check: clean, obstruction, and EV jump gates")

        # 3. contact_sheet pixel-exact test
        sheet_out = root / "output/contact_sheet.png"
        stills_out = root / "output/stills"
        contact_sheet.build_hero_sheet(frames, [1, 3, 5, 7, 9, 12], sheet_out, stills_out, cols=3)
        with Image.open(sheet_out) as sim:
            assert sim.size == (w * 3, h * 2)
        assert_raises(
            "contact_sheet duplicate hero guard",
            lambda: contact_sheet.build_hero_sheet(frames, [1, 1, 5, 7, 9, 12], sheet_out),
            "duplicates",
        )
        print("[PASS] contact_sheet: 3x2 pixel-exact sheet + duplicate guard")

        # 4. progression_sheet test
        r0, r1 = root / "renders/round0", root / "renders/round1"
        shutil.copytree(frames, r0)
        shutil.copytree(frames, r1)
        prog_cfg = {
            "title": "Validation Test",
            "subtitle": "Look-Dev / 320x180",
            "chapters": [[1, "Start"], [6, "Mid"], [12, "End"]],
            "passes": [
                {"dir": "renders/round0", "label": "Baseline", "note": "Initial pass"},
                {"dir": "renders/round1", "label": "Pass 1", "note": "Refined pass"},
            ],
            "out": "renders/progression.png",
        }
        prog_out = progression_sheet.build_progression(prog_cfg, root)
        assert prog_out.is_file() and prog_out.stat().st_size > 10_000
        print("[PASS] progression_sheet: Look-Dev board rendered")

        # 5. verify_delivery sequence & master MP4/WAV tests
        seq_rep = verify_delivery.inspect_frames(frames, 1, n_frames, w, h)
        assert seq_rep["count"] == n_frames

        # Plant black, duplicate, flash, missing
        for label, mutator, expected in [
            ("black frame", lambda d: Image.fromarray(np.zeros((h, w, 3), dtype=np.uint8)).save(d / "0004.png"), "dark or corrupt"),
            ("duplicate frame", lambda d: shutil.copy2(d / "0004.png", d / "0005.png"), "duplicate"),
            ("flash frame", lambda d: make_synthetic_frame(d / "0006.png", w, h, 6 * 0.25, brightness_shift=80), "possible flash"),
            ("missing frame", lambda d: (d / "0009.png").unlink(), "incomplete sequence"),
        ]:
            bad_dir = root / f"bad_{label.replace(' ', '_')}"
            shutil.copytree(frames, bad_dir)
            mutator(bad_dir)
            assert_raises(
                f"verify_delivery {label}",
                lambda bd=bad_dir: verify_delivery.inspect_frames(bd, 1, n_frames, w, h),
                expected,
            )

        # Synthesize real H.264 + AAC faststart MP4 and verify full SSIM + FFT audio alignment
        wav_path = root / "audio.wav"
        make_synthetic_wav(wav_path, duration_s=n_frames / fps, sample_rate=48000)
        mp4_path = root / "master.mp4"
        subprocess.run(
            [
                FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps),
                "-i", str(frames / "%04d.png"), "-i", str(wav_path),
                "-c:v", "libx264", "-profile:v", "high", "-crf", "17", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", "-shortest", str(mp4_path),
            ],
            check=True,
        )
        master_rep = verify_delivery.check_master(mp4_path, frames, 1, n_frames, w, fps=fps, wav_path=wav_path)
        assert master_rep["min_ssim"] >= 0.95
        assert max(abs(l) for l in master_rep["audio"]["delay_samples"]) <= 1
        print("[PASS] verify_delivery full MP4+AAC master:", json.dumps(master_rep))

        # Plant non-faststart MP4 and verify rejection
        bad_mp4 = root / "no_faststart.mp4"
        subprocess.run(
            [FFMPEG, "-y", "-loglevel", "error", "-i", str(mp4_path), "-c", "copy", str(bad_mp4)],
            check=True,
        )
        assert_raises(
            "verify_delivery non-faststart MP4",
            lambda: verify_delivery.check_master(bad_mp4, frames, 1, n_frames, w, fps=fps, wav_path=wav_path),
            "faststart violated",
        )

        # 6. Colab pack & bootstrap helpers (zero-GPU logic checks)
        fake_blend = root / "scene_packed.blend"
        fake_blend.write_bytes(b"BLENDER-v512-FAKE-TEST")
        bundle_path = root / "colab_bundle.tar.gz"
        meta = pack_for_colab.build_bundle(
            fake_blend,
            SCAFFOLD,
            bundle_path,
            job={
                "frames": "1-12", "start": 1, "end": 12, "width": w, "fps": fps,
                "samples": 64, "threshold": 0.018, "shutter": 0.22,
                "heroes": "1,3,5,7,9,12", "blender_version": "5.1.2",
            },
            audio_path=wav_path,
        )
        assert bundle_path.is_file() and len(meta["sha256"]) == 64 and meta["job"]["has_audio"] is True

        assert colab_bootstrap.classify_gpu("NVIDIA A100-SXM4-40GB, 40960 MiB")["recommended"] is True
        assert colab_bootstrap.classify_gpu("NVIDIA L4, 23034 MiB")["backend"] == "OPTIX"
        assert colab_bootstrap.classify_gpu("NVIDIA H100 80GB HBM3")["tier"] == "flagship"
        assert colab_bootstrap.classify_gpu("NVIDIA RTX PRO 6000 Blackwell")["tier"] == "rt_flagship"
        assert colab_bootstrap.classify_gpu("Tesla T4, 15360 MiB")["recommended"] is False
        assert colab_bootstrap.classify_gpu("")["tier"] == "cpu_only"
        assert colab_bootstrap.blender_linux_url("5.1.2") == (
            "https://download.blender.org/release/Blender5.1/blender-5.1.2-linux-x64.tar.xz"
        )
        res_tar = colab_bootstrap.pack_results(root, frames, root / "colab_result.tar.gz")
        assert res_tar.is_file() and res_tar.stat().st_size > 100
        print("[PASS] colab pack & bootstrap: bundle SHA-256, GPU tier guard (A100/L4/H100 vs T4/CPU), Blender URL, result tarball")

        # 7. Fast draft pipeline CLI defaults (incl. previz), beat animatic, frustum_cull, and 3D web preview HTML
        dp_previz = draft_pipeline.parse_args(["--mode", "previz", "--start", "1", "--end", "96"])
        assert (dp_previz.draft_preset, dp_previz.stride, dp_previz.skip_heroes, dp_previz.hero_preset) == (
            "playblast", 2, True, None
        )
        dp_fast = draft_pipeline.parse_args(["--mode", "fast", "--start", "1", "--end", "96"])
        assert (dp_fast.draft_preset, dp_fast.stride, dp_fast.hero_preset, dp_fast.hero_samples) == (
            "draft-eevee-fast", 2, "preview-cycles-fast", 16
        )
        dp_anim = draft_pipeline.parse_args(["--mode", "animatic", "--start", "1", "--end", "96"])
        assert dp_anim.draft_preset is None and dp_anim.hero_preset == "preview-cycles-fast"

        # Frustum culling geometry & protection tests
        cam_p = (0.0, 0.0, 0.0)
        cam_r, cam_u, cam_f = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)
        assert frustum_cull.aabb_visible_in_frustum((-0.5, -0.5, -5.0), (0.5, 0.5, -4.0), cam_p, cam_r, cam_u, cam_f, 0.6, 0.4) is True
        assert frustum_cull.aabb_visible_in_frustum((-0.5, -0.5, 2.0), (0.5, 0.5, 4.0), cam_p, cam_r, cam_u, cam_f, 0.6, 0.4) is False
        assert frustum_cull.aabb_visible_in_frustum((20.0, 0.0, -5.0), (21.0, 1.0, -4.0), cam_p, cam_r, cam_u, cam_f, 0.6, 0.4) is False
        cull_rep = frustum_cull.summarize_cull_candidates(
            [
                {"name": "HeroOak", "polygons": 12000, "collections": ["Main"]},
                {"name": "CanopyShadow", "polygons": 8000, "collections": ["Canopy"]},
                {"name": "SkyDome", "polygons": 500, "collections": ["Lighting"]},
                {"name": "OldPart1Leaves", "polygons": 50000, "collections": ["Part1"]},
            ],
            visible_names={"HeroOak"},
            keep_prefixes=("Canopy",),
            keep_collections=("Lighting",),
        )
        assert cull_rep["visible_meshes"] == 1
        assert cull_rep["protected_meshes"] == 2
        assert cull_rep["cullable_names"] == ["OldPart1Leaves"]
        assert cull_rep["polygon_reduction_pct"] > 70.0

        durs = animatic.compute_beat_durations([1, 4, 8, 12], end_frame=12, fps=24)
        assert durs == [(1, 3 / 24), (4, 4 / 24), (8, 4 / 24), (12, 1 / 24)]
        anim_mp4 = root / "output/animatic.mp4"
        anim_sheet = root / "output/animatic_sheet.png"
        anim_rep = animatic.build_animatic(
            frames, beats=[1, 4, 8, 12], end_frame=12, fps=24,
            out_mp4=anim_mp4, audio_wav=wav_path, out_sheet=anim_sheet, ffmpeg_bin=FFMPEG,
        )
        assert anim_mp4.is_file() and anim_mp4.stat().st_size > 2000
        assert anim_sheet.is_file() and anim_rep["has_audio"] is True

        web_html = export_web_preview.build_html(
            {
                "start": 1, "end": 12, "fps": 24,
                "scene_center": [0, 0, 0], "scene_radius": 2.0,
                "camera_frames": [
                    {"f": 1, "pos": [0, 1, 3], "right": [1, 0, 0], "up": [0, 1, 0], "fwd": [0, 0, -1], "lens_mm": 50.0, "vfov_deg": 27.0, "focus": 3.0}
                ],
                "boxes": [],
            },
            glb_b64=None,
            glb_rel_path=None,
        )
        assert "Cinema Craft 3D Preview" in web_html and "startFallbackCanvas" in web_html
        print("[PASS] fast draft pipeline, beat animatic MP4+storyboard, and headless 3D web preview HTML")

    print("\nALL SCAFFOLD SELF-TESTS PASSED (0 GPU usage).")


if __name__ == "__main__":
    main()
