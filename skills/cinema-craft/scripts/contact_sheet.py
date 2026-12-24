"""Stage 2 & 5: Assemble lossless hero contact sheets (pixel-verified) and review grids.

Usage:
  python scaffold/contact_sheet.py renders/frames --heroes 1,20,40,60,80,96 \
      --out output/contact_sheet.png --stills-dir output/stills
"""
import argparse
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def make_sheet(paths: list[Path], out: Path, cols: int = 3, tile_width: int | None = None, tags: bool = False) -> None:
    with Image.open(paths[0]) as src:
        w, h = src.size
    tile_w = tile_width or w
    tile_h = round(tile_w * h / w)
    rows = (len(paths) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * tile_w, rows * tile_h), "#110e0d")
    for i, path in enumerate(paths):
        with Image.open(path) as original:
            im = original.convert("RGB")
            if (tile_w, tile_h) != im.size:
                im = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            if tags:
                draw = ImageDraw.Draw(im)
                draw.rectangle((0, 0, 48, 18), (12, 11, 9))
                draw.text((4, 2), path.stem, font=ImageFont.load_default(size=12), fill=(255, 242, 223))
            canvas.paste(im, ((i % cols) * tile_w, (i // cols) * tile_h))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, compress_level=4)


def resolve_frame_path(frames_dir: Path, frame: int) -> Path:
    for ext in ("png", "jpg", "jpeg"):
        cand = frames_dir / f"{frame:04d}.{ext}"
        if cand.is_file():
            return cand
    return frames_dir / f"{frame:04d}.png"


def build_hero_sheet(frames_dir: Path, heroes: list[int], out: Path, stills_dir: Path | None = None, cols: int = 3) -> None:
    paths = [resolve_frame_path(frames_dir, f) for f in heroes]
    if len(paths) != len(set(paths)):
        raise ValueError("Hero frame list contains duplicates.")
    missing = [p for p in paths if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Missing hero frames: {missing}")

    if stills_dir is not None:
        stills_dir.mkdir(parents=True, exist_ok=True)
        for p in paths:
            shutil.copy2(p, stills_dir / p.name)

    make_sheet(paths, out, cols=cols, tile_width=None, tags=False)

    # Pixel-for-pixel verification of native hero tiles
    with Image.open(paths[0]) as ref0:
        w, h = ref0.size
    with Image.open(out) as sheet_im:
        for i, p in enumerate(paths):
            x, y = w * (i % cols), h * (i // cols)
            tile = sheet_im.crop((x, y, x + w, y + h))
            with Image.open(p) as src:
                if tile.tobytes() != src.convert("RGB").tobytes():
                    raise AssertionError(f"Contact sheet tile mismatch for {p.name}")
            if stills_dir is not None and (stills_dir / p.name).read_bytes() != p.read_bytes():
                raise AssertionError(f"Copied still mismatch for {p.name}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("frames_dir", type=Path)
    p.add_argument("--heroes", type=str, default="")
    p.add_argument("--out", type=Path, default=Path("output/contact_sheet.png"))
    p.add_argument("--stills-dir", type=Path, default=None)
    p.add_argument("--cols", type=int, default=3)
    p.add_argument("--tile-width", type=int, default=256)
    p.add_argument("--stride", type=int, default=1)
    p.add_argument("--group", type=int, default=30)
    opt = p.parse_args()

    if opt.heroes:
        heroes = [int(x.strip()) for x in opt.heroes.split(",") if x.strip()]
        build_hero_sheet(opt.frames_dir, heroes, opt.out, opt.stills_dir, cols=opt.cols)
        print(f"Verified {len(heroes)} hero stills and contact sheet -> {opt.out}")
    else:
        paths = sorted(opt.frames_dir.glob("[0-9][0-9][0-9][0-9].png"))[:: opt.stride]
        for idx in range(0, len(paths), opt.group):
            grp = paths[idx : idx + opt.group]
            dest = opt.frames_dir / f"sheet_{grp[0].stem}_{grp[-1].stem}.png"
            make_sheet(grp, dest, cols=opt.cols, tile_width=opt.tile_width, tags=True)
            print(dest)


if __name__ == "__main__":
    main()
