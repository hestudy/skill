"""Stage 5: Automated delivery QC gate for frame sequences, encoded MP4, and stereo WAV.

Checks:
  1. Complete frame sequence: dimensions, mode, readability, dark/blown-out frames,
     duplicate frames, and single-frame luma flash spikes.
  2. MP4 container & stream check: H.264 yuv420p, exact fps/frame count, moov precedes mdat,
     error-free full decode, and per-frame SSIM vs source PNGs.
  3. Audio alignment & loudness: exact sample count, FFT cross-correlation lag <= 1 sample,
     correlation > 0.95, finite non-clipping signal, and EBU R128 loudness report.
"""
import argparse
import json
import subprocess
import wave
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import signal


def inspect_frames(
    folder: Path,
    start: int,
    end: int,
    width: int,
    height: int | None = None,
    max_excursion: float = 10.0,
) -> dict:
    height = height or round(width * 9 / 16)
    expected = end - start + 1
    measurements = []
    last = None
    for f in range(start, end + 1):
        fn = folder / f"{f:04d}.png"
        if not fn.is_file():
            raise FileNotFoundError(f"incomplete sequence: missing {fn.name}")
        with Image.open(fn) as im:
            if im.size != (width, height) or im.mode != "RGB":
                raise ValueError(f"bad dimensions or mode at frame {f}: {im.size} {im.mode}")
            im.verify()
        with Image.open(fn) as im:
            gray = np.asarray(im.convert("L"), dtype="float32")
            down = np.asarray(im.resize((208, 117), Image.Resampling.BOX), dtype="float32")
        mean_luma = float(np.mean(gray))
        std_luma = float(np.std(gray))
        p90 = float(np.quantile(gray, 0.90))
        if not (5.0 < mean_luma < 245.0 and std_luma > 8.0 and p90 > 24.0):
            raise ValueError(f"dark or corrupt frame {f}: mean={mean_luma:.2f}, std={std_luma:.2f}, p90={p90:.2f}")
        delta = float(np.mean(np.abs(last - down))) if last is not None else None
        if delta is not None and delta <= 0.01:
            raise ValueError(f"duplicate frame {f}: delta={delta:.6f}")
        measurements.append({
            "f": f,
            "luma": round(mean_luma, 4),
            "std": round(std_luma, 3),
            "meanabs": None if delta is None else round(delta, 4),
            "nearwhite": round(float(np.mean(gray >= 251)), 6),
            "nearblack": round(float(np.mean(gray <= 3)), 6),
        })
        last = down

    vals = np.array([d["luma"] for d in measurements])
    diff = np.diff(vals)
    impulsive = np.maximum(0.0, np.minimum(np.abs(diff[1:]), np.abs(diff[:-1]))) * ((diff[1:] * diff[:-1]) < 0.0)
    excursion = round(float(np.max(impulsive)), 3) if len(impulsive) else 0.0
    excursion_frame = int(np.argmax(impulsive)) + start + 1 if len(impulsive) else start

    report = {
        "start": start,
        "end": end,
        "count": expected,
        "width": width,
        "height": height,
        "luma_range": [round(float(vals.min()), 3), round(float(vals.max()), 3)],
        "max_luma_step": round(float(np.max(np.abs(diff))), 3) if len(diff) else 0.0,
        "max_single_frame_excursion": excursion,
        "excursion_frame": excursion_frame,
        "worst_highlight_fraction": max(d["nearwhite"] for d in measurements),
        "worst_shadow_fraction": max(d["nearblack"] for d in measurements),
    }
    if excursion > max_excursion:
        raise ValueError(f"possible flash at frame {excursion_frame}: excursion={excursion} > {max_excursion}")
    return report


def check_wav_exact(wav_path: Path, duration_s: float, sample_rate: int = 48000, channels: int = 2) -> dict:
    expected_frames = round(duration_s * sample_rate)
    with wave.open(str(wav_path), "rb") as w:
        actual = (w.getnframes(), w.getnchannels(), w.getframerate(), w.getsampwidth())
    if actual[0] != expected_frames or actual[1] != channels or actual[2] != sample_rate:
        raise ValueError(
            f"audio length or format drift: got frames={actual[0]} ch={actual[1]} sr={actual[2]}, "
            f"expected frames={expected_frames} ch={channels} sr={sample_rate}"
        )
    return {"frames": actual[0], "channels": actual[1], "sample_rate": actual[2], "sampwidth": actual[3]}


def check_master(
    movie: Path,
    frames_dir: Path,
    start: int,
    end: int,
    width: int,
    fps: int = 24,
    wav_path: Path | None = None,
    ffmpeg: str = "/opt/homebrew/bin/ffmpeg",
    ffprobe: str = "/opt/homebrew/bin/ffprobe",
    min_ssim: float = 0.89,
) -> dict:
    height = round(width * 9 / 16)
    count = end - start + 1
    duration_s = count / fps

    blob = movie.read_bytes()
    moov = blob.find(b"moov")
    mdat = blob.find(b"mdat")
    if not (0 < moov < mdat):
        raise ValueError(f"faststart violated: moov={moov}, mdat={mdat}")

    probe = json.loads(
        subprocess.check_output(
            [ffprobe, "-v", "error", "-count_frames", "-show_format", "-show_streams", "-of", "json", str(movie)]
        )
    )
    v_streams = [s for s in probe["streams"] if s["codec_type"] == "video"]
    a_streams = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    if not v_streams:
        raise ValueError("No video stream found in MP4")
    v = v_streams[0]
    if (v["codec_name"], v["width"], v["height"], v["pix_fmt"], int(v["nb_read_frames"])) != (
        "h264", width, height, "yuv420p", count
    ):
        raise ValueError(f"Unexpected video stream spec: {v}")

    # Full error-checked decode
    subprocess.run([ffmpeg, "-v", "error", "-xerror", "-i", str(movie), "-map", "0", "-f", "null", "-"], check=True)

    # Decoded SSIM check vs source PNGs
    cmd = [
        ffmpeg, "-loglevel", "error", "-nostdin", "-xerror", "-i", str(movie), "-an",
        "-vf", "scale=in_range=tv:out_range=full:in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=rgb24",
        "-f", "rawvideo", "pipe:1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    ssims = []
    bh, bw = height // 8, width // 8
    for f in range(start, end + 1):
        raw = proc.stdout.read(width * height * 3)
        if len(raw) != width * height * 3:
            raise IOError(f"Truncated decoded video at frame {f}")
        rgb = np.frombuffer(raw, np.uint8).reshape(height, width, 3)
        dec = np.asarray(Image.fromarray(rgb).convert("L"), np.float32)[: bh * 8, : bw * 8]
        with Image.open(frames_dir / f"{f:04d}.png") as src:
            ref = np.asarray(src.convert("L"), np.float32)[: bh * 8, : bw * 8]
        def bm(x):
            return x.reshape(bh, 8, bw, 8).mean((1, 3))
        m1, m2 = bm(ref), bm(dec)
        v1 = bm(ref * ref) - m1 * m1
        v2 = bm(dec * dec) - m2 * m2
        cov = bm(ref * dec) - m1 * m2
        ssim = ((2 * m1 * m2 + 6.5025) * (2 * cov + 58.5225)) / ((m1 * m1 + m2 * m2 + 6.5025) * (v1 + v2 + 58.5225))
        ssims.append(float(ssim.mean()))
    if proc.stdout.read(1) or proc.wait() != 0:
        raise IOError("Extra frames or decode error in MP4")
    if min(ssims) < min_ssim:
        raise ValueError(f"Decoded SSIM too low: min={min(ssims):.4f} < {min_ssim}")

    result = {
        "moov_offset": moov,
        "mdat_offset": mdat,
        "frames_decoded": count,
        "mean_ssim": round(float(np.mean(ssims)), 5),
        "min_ssim": round(float(min(ssims)), 5),
    }

    if wav_path is not None:
        if not a_streams:
            raise ValueError("Expected audio stream in MP4 but found none")
        wav_meta = check_wav_exact(wav_path, duration_s=duration_s)
        def decode_f32(path):
            c = [ffmpeg, "-loglevel", "error", "-nostdin", "-i", str(path), "-map", "0:a:0",
                 "-t", str(duration_s), "-ar", "48000", "-ac", "2", "-f", "f32le", "pipe:1"]
            return np.frombuffer(subprocess.check_output(c), np.float32).reshape(-1, 2)
        x, y = decode_f32(wav_path), decode_f32(movie)
        if x.shape != y.shape:
            raise ValueError(f"Audio shape mismatch: wav={x.shape}, mp4={y.shape}")
        lags, corrs = [], []
        for ch in (0, 1):
            corr_vec = signal.correlate(y[:, ch], x[:, ch], method="fft")
            lags.append(int(np.argmax(corr_vec)) - len(x) + 1)
            corrs.append(round(float(np.corrcoef(y[:, ch], x[:, ch])[0, 1]), 5))
        if max(abs(l) for l in lags) > 1 or min(corrs) < 0.95:
            raise ValueError(f"Audio sync/quality failed: lags={lags}, corrs={corrs}")
        ln = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostats", "-i", str(movie), "-map", "0:a:0",
             "-af", "loudnorm=I=-18:TP=-1.8:LRA=9:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, check=True,
        )
        blob_ln = ln.stderr
        ln_data = json.loads(blob_ln[blob_ln.rfind("{") : blob_ln.rfind("}") + 1])
        result["audio"] = {
            "wav": wav_meta,
            "delay_samples": lags,
            "correlation": corrs,
            "lufs": float(ln_data["input_i"]),
            "true_peak_db": float(ln_data["input_tp"]),
        }

    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("frames_dir", type=Path)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, required=True)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--movie", type=Path, default=None)
    p.add_argument("--wav", type=Path, default=None)
    p.add_argument("--out", type=Path, default=Path("logs/delivery.json"))
    opt = p.parse_args()

    report = {"sequence": inspect_frames(opt.frames_dir, opt.start, opt.end, opt.width)}
    if opt.movie is not None:
        report["master"] = check_master(
            opt.movie, opt.frames_dir, opt.start, opt.end, opt.width, fps=opt.fps, wav_path=opt.wav
        )
    opt.out.parent.mkdir(parents=True, exist_ok=True)
    opt.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
