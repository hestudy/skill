"""Stage 2: Generate a side-by-side Look-Dev progression board across refinement rounds.

Config JSON format:
{
  "title": "Rainy Night Watch",
  "subtitle": "Look development / 640 x 360 / Cycles Metal / 32 samples",
  "chapters": [[1, "Establishing"], [32, "Dial Macro"], [64, "Rain Streak"], [96, "Final Pull"]],
  "passes": [
    {"dir": "renders/round0", "label": "Baseline", "note": "Initial lighting & glass"},
    {"dir": "renders/round1", "label": "Pass 1", "note": "Brushed metal & raindrops"}
  ],
  "out": "renders/progression.png"
}
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def load_font(size: int, bold: bool = False):
    name = "Arial Bold.ttf" if bold else "Arial.ttf"
    candidate = Path("/System/Library/Fonts/Supplemental") / name
    if candidate.exists():
        return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default(size=size)


def build_progression(config: dict, base_dir: Path) -> Path:
    chapters = config["chapters"]
    passes = config["passes"]
    tile_w, tile_h = 480, 270
    label_w, margin, gutter, top = 240, 26, 6, 100
    cols = len(chapters)
    rows = len(passes)
    canvas = Image.new(
        "RGB",
        (label_w + 2 * margin + cols * tile_w + (cols - 1) * gutter, top + rows * (tile_h + gutter) + margin - gutter),
        "#191918",
    )
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 20), config.get("title", "Look-Dev Progression"), font=load_font(30, True), fill="#faf2e0")
    draw.text((label_w + margin, 29), config.get("subtitle", ""), font=load_font(17), fill="#e2d6c7")

    for col, (frame, name) in enumerate(chapters):
        x = label_w + margin + col * (tile_w + gutter)
        draw.text((x, top - 28), f"{name} · {int(frame):04d}", font=load_font(16, True), fill="#deb47e")
        for row, info in enumerate(passes):
            y = top + row * (tile_h + gutter)
            if col == 0:
                draw.text((margin, y + tile_h // 2 - 22), info["label"], font=load_font(16, True), fill="#deb47e")
                draw.text((margin, y + tile_h // 2 + 6), info["note"], font=load_font(15), fill="#f7ebdc")
            img_path = base_dir / info["dir"] / f"{int(frame):04d}.png"
            with Image.open(img_path) as im:
                canvas.paste(im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS), (x, y))

    out_path = base_dir / config.get("out", "renders/progression.png")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, compress_level=5)
    return out_path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("config", type=Path)
    opt = p.parse_args()
    cfg = json.loads(opt.config.read_text(encoding="utf-8"))
    out = build_progression(cfg, opt.config.resolve().parent)
    print(f"Wrote progression board -> {out}")


if __name__ == "__main__":
    main()
