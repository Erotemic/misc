#!/usr/bin/env python3
"""Make a four-panel Sleeping Shaq meme from downloaded, uncaptioned images.

Dependencies:
    python -m pip install Pillow

Examples:
    python make_shaq_4panel_meme.py
    python make_shaq_4panel_meme.py --layout grid --output shaq_grid.png
    python make_shaq_4panel_meme.py --download-only
    python make_shaq_4panel_meme.py --refresh --last-reaction 'REAL FUCKING SHIT'

Sources:
    Sleep: original 600x450 photograph archived by Know Your Meme.
    Awake: bottom-right crop of Imgflip's text-free, three-row template.

Downloaded source files are cached under --assets-dir. No copy/paste of URLs
or manual image cropping is required.
"""
from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont, ImageOps

SLEEP_URL = "https://i.kym-cdn.com/photos/images/original/001/225/928/a11.jpg"
AWAKE_TEMPLATE_URL = "https://i.imgflip.com/1y12di.jpg"

DEFAULT_CAPTIONS = (
    "Erdős unit distance conjecture disproved",
    "Navier–Stokes solved",
    "Exponential Time Hypothesis is false",
    "The 17-square packing was optimal all along",
)
DEFAULT_REACTIONS = ("i sleep", "i sleep", "i sleep", "REAL SHIT")

RESAMPLE = Image.Resampling.LANCZOS


def load_image(src: str, *, assets_dir: Path, refresh: bool) -> Image.Image:
    """Read a local image or download/cache an image URL."""
    parsed = urlparse(src)
    if parsed.scheme in ("http", "https"):
        if parsed.scheme != "https":
            raise ValueError("Use HTTPS image URLs")
        fingerprint = hashlib.sha256(src.encode()).hexdigest()[:12]
        extension = Path(parsed.path).suffix.lower()
        if extension not in (".jpg", ".jpeg", ".png", ".webp"):
            extension = ".img"
        path = assets_dir / f"source_{fingerprint}{extension}"
        if refresh or not path.is_file():
            request = Request(
                src,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; ShaqMemeMaker/1.0)",
                    "Accept": "image/avif,image/webp,image/png,image/jpeg,*/*",
                },
            )
            with urlopen(request, timeout=30) as response:
                data = response.read()
            # Detect HTML / error responses masquerading as images.
            with Image.open(io.BytesIO(data)) as candidate:
                candidate.verify()
            assets_dir.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_bytes(data)
            temporary.replace(path)
            print(f"Downloaded {src} -> {path}")
        else:
            print(f"Using cached image: {path}")
    else:
        path = Path(src).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Image not found: {path}")

    with Image.open(path) as source:
        result = ImageOps.exif_transpose(source).convert("RGB")
        result.load()
    return result


def crop_awake_from_template(template: Image.Image) -> Image.Image:
    """Extract text-free awake Shaq from the 500x499 Imgflip 3-row template.

    Source layout: left half is blank; the right half has three vertical rows.
    The awake image occupies x=250..500, y=327..499 in the original image.
    Work in relative coordinates to tolerate proportional rescaling.
    """
    w, h = template.size
    if w < 300 or h < 300 or not 0.9 < w / h < 1.1:
        raise ValueError(
            f"Expected approximately square Imgflip three-row template, got {w}x{h}. "
            "Use --awake-crop none if --awake-src is already a standalone image."
        )
    box = (round(w * 0.5), round(h * 327 / 499), w, h)
    return template.crop(box)


def load_font(size: int) -> ImageFont.ImageFont:
    for path in (
        "DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise RuntimeError("No suitable TrueType font found; install DejaVu Sans")


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> str:
    """Wrap by actual font metrics, preserving explicit line breaks."""
    paragraphs = []
    for paragraph in text.split("\n"):
        line = ""
        lines = []
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if draw.textbbox((0, 0), candidate, font=font)[2] <= max_w or not line:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
        paragraphs.append("\n".join(lines))
    return "\n".join(paragraphs)


def fit_multiline(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_w: int,
    max_h: int,
    max_font: int,
    min_font: int = 12,
) -> tuple[str, ImageFont.ImageFont, tuple[int, int, int, int], int]:
    """Shrink font until the wrapped caption fits both bounds."""
    for size in range(max_font, min_font - 1, -1):
        font = load_font(size)
        lines = wrap_text(draw, text, font, max_w)
        spacing = max(2, round(size * 0.16))
        bbox = draw.multiline_textbbox((0, 0), lines, font=font, spacing=spacing, align="center")
        if bbox[2] - bbox[0] <= max_w and bbox[3] - bbox[1] <= max_h:
            return lines, font, bbox, spacing
    raise ValueError(f"Caption is too long for the chosen panel size: {text!r}")


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    *,
    max_font: int,
    fill: str = "black",
    stroke_width: int = 0,
    stroke_fill: str = "black",
) -> None:
    x0, y0, x1, y1 = box
    max_w, max_h = x1 - x0, y1 - y0
    lines, font, bbox, spacing = fit_multiline(draw, text, max_w, max_h, max_font)
    x = x0 + (max_w - (bbox[2] - bbox[0])) / 2 - bbox[0]
    y = y0 + (max_h - (bbox[3] - bbox[1])) / 2 - bbox[1]
    draw.multiline_text(
        (round(x), round(y)),
        lines,
        font=font,
        spacing=spacing,
        align="center",
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def render_panel(
    photo: Image.Image,
    caption: str,
    reaction: str,
    *,
    width: int,
    height: int,
) -> Image.Image:
    """Render one classic Shaq row: left caption, right reaction photo."""
    if width < 440 or height < 140:
        raise ValueError("Panels must be at least 440x140 pixels")
    panel = Image.new("RGB", (width, height), "white")
    photo_width = round(width * 0.43)
    left_width = width - photo_width
    picture = ImageOps.fit(photo, (photo_width, height), method=RESAMPLE)
    panel.paste(picture, (left_width, 0))
    draw = ImageDraw.Draw(panel)
    draw_centered_text(
        draw,
        (round(width * 0.035), round(height * 0.07), left_width - round(width * 0.035), round(height * 0.93)),
        caption,
        max_font=round(height * 0.17),
    )
    if reaction:
        # Subtitle at the bottom of the photo. White letters with black outline.
        draw_centered_text(
            draw,
            (left_width + 8, round(height * 0.79), width - 8, height - 5),
            reaction,
            max_font=round(height * 0.17),
            fill="white",
            stroke_width=max(1, round(height * 0.009)),
            stroke_fill="black",
        )
    return panel


def assemble(panels: list[Image.Image], layout: str, gutter: int = 3) -> Image.Image:
    if len(panels) != 4:
        raise ValueError("Expected exactly four panels")
    if layout == "stack":
        cols, rows = 1, 4
    elif layout == "grid":
        cols, rows = 2, 2
    elif layout == "row":
        cols, rows = 4, 1
    else:
        raise ValueError(f"Unknown layout: {layout}")
    w, h = panels[0].size
    output = Image.new("RGB", (cols * w + (cols - 1) * gutter, rows * h + (rows - 1) * gutter), "black")
    for i, panel in enumerate(panels):
        r, c = divmod(i, cols)
        output.paste(panel, (c * (w + gutter), r * (h + gutter)))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sleep-src", default=SLEEP_URL, help="Sleeping photo URL or local path")
    parser.add_argument("--awake-src", default=AWAKE_TEMPLATE_URL, help="Awake template URL or local path")
    parser.add_argument(
        "--awake-crop", choices=("template", "none"), default="template",
        help="Extract bottom-right photo from the three-row template, or use full image",
    )
    parser.add_argument("--assets-dir", type=Path, default=Path("shaq_assets"), help="Download cache and extracted frames")
    parser.add_argument("--refresh", action="store_true", help="Re-download sources even when already cached")
    parser.add_argument("--download-only", action="store_true", help="Only download and extract images")
    parser.add_argument("--captions", nargs=4, default=DEFAULT_CAPTIONS, metavar="TEXT", help="Four panel captions")
    parser.add_argument("--reactions", nargs=4, default=None, metavar="TEXT", help="Four reaction labels")
    parser.add_argument("--last-reaction", default="REAL SHIT", help="Reaction label on final panel")
    parser.add_argument("--no-reactions", action="store_true", help="Do not overlay reaction labels")
    parser.add_argument("--layout", choices=("stack", "grid", "row"), default="stack")
    parser.add_argument("--panel-width", type=int, default=1100)
    parser.add_argument("--panel-height", type=int, default=270)
    parser.add_argument("--output", type=Path, default=Path("shaq_17_squares.png"))
    args = parser.parse_args()

    args.assets_dir.mkdir(parents=True, exist_ok=True)
    sleep = load_image(args.sleep_src, assets_dir=args.assets_dir, refresh=args.refresh)
    awake_source = load_image(args.awake_src, assets_dir=args.assets_dir, refresh=args.refresh)
    awake = crop_awake_from_template(awake_source) if args.awake_crop == "template" else awake_source
    sleep.save(args.assets_dir / "sleep_raw.png")
    awake.save(args.assets_dir / "awake_cropped.png")
    print(f"Extracted assets: {args.assets_dir / 'sleep_raw.png'}, {args.assets_dir / 'awake_cropped.png'}")

    if args.download_only:
        return

    reactions = args.reactions or ("i sleep", "i sleep", "i sleep", args.last_reaction)
    if args.no_reactions:
        reactions = ("", "", "", "")
    frames = [sleep, sleep, sleep, awake]
    panels = [
        render_panel(photo, caption, reaction, width=args.panel_width, height=args.panel_height)
        for photo, caption, reaction in zip(frames, args.captions, reactions)
    ]
    result = assemble(panels, layout=args.layout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.save(args.output)
    print(f"Created {args.output} ({result.width}x{result.height})")


if __name__ == "__main__":
    main()
