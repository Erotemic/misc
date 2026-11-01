#!/usr/bin/env python3
"""Build a four-row, eight-square Sleeping Shaq meme.

Each row consists of a square caption cell and a square reaction cell.
Reactions are cropped directly from the ORIGINAL two-row Sleeping Shaq meme,
including its built-in "i sleep" and "real shit?" subtitles. No text is
redrawn on the faces, and no blurred padding or zoom crop is applied.

The source is cached after the first download:
    https://imgflip.com/s/meme/Sleeping-Shaq.jpg

Requirements:
    python -m pip install pillow

Examples:
    python make_shaq_4panel_meme.py
    python make_shaq_4panel_meme.py --cell-size 600 --output meme.png
    python make_shaq_4panel_meme.py --download-only
    python make_shaq_4panel_meme.py --refresh
    python make_shaq_4panel_meme.py --template-src original-shaq.jpg

If the remote URL fails, save the Imgflip image locally and supply its path
with --template-src. Both reaction crops are extracted automatically.
"""

from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont, ImageOps

SOURCE_URL = "https://imgflip.com/s/meme/Sleeping-Shaq.jpg"
REFERENCE_WIDTH = 640
REFERENCE_HEIGHT = 631
# These coordinates refer to the original two-panel image, not the alternate
# three-row blank template. The right column contains both labeled reactions.
PHOTO_LEFT = 317
AWAKE_START = 339

DEFAULT_CAPTIONS = (
    "Erdős unit distance conjecture disproved",
    "Navier–Stokes solved",
    "Exponential Time Hypothesis is false",
    "The 17-square packing was optimal all along",
)
RESAMPLE = Image.Resampling.LANCZOS


def get_image(source: str, *, cache_dir: Path, refresh: bool = False) -> Image.Image:
    """Open a local image or download/cache a verified image from HTTPS.

    The cached filename is derived from the URL so --refresh can safely
    replace it. Images are loaded into memory before the file is closed.
    """
    parsed = urlparse(source)
    if parsed.scheme in ("http", "https"):
        if parsed.scheme != "https":
            raise ValueError("Remote image sources must use HTTPS")
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
        suffix = Path(parsed.path).suffix.lower()
        if suffix not in (".jpg", ".jpeg", ".png", ".webp"):
            suffix = ".img"
        path = cache_dir / f"template_{digest}{suffix}"
        if refresh or not path.exists():
            request = Request(
                source,
                headers={"User-Agent": "Mozilla/5.0", "Accept": "image/jpeg,image/png,*/*"},
            )
            try:
                with urlopen(request, timeout=30) as response:
                    content = response.read()
            except Exception as exc:
                raise RuntimeError(
                    f"Cannot download {source}. Save the original Imgflip "
                    "template locally and pass --template-src /path/to/image.jpg"
                ) from exc
            with Image.open(io.BytesIO(content)) as im:
                im.verify()
            cache_dir.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(content)
            tmp.replace(path)
            print(f"Downloaded template: {path}")
        else:
            print(f"Using cached template: {path}")
    else:
        path = Path(source).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Template not found: {path}")
    with Image.open(path) as im:
        result = ImageOps.exif_transpose(im).convert("RGB")
        result.load()
    return result


def split_original_template(template: Image.Image) -> tuple[Image.Image, Image.Image]:
    """Extract the two reactions from the original Imgflip meme.

    Preserve the embedded serif subtitles, surrounding face, and pillow.
    The regions are approximately square; any difference in aspect ratio is
    handled at final resize, without cropping a single additional pixel.

    The split is expressed as a ratio to accommodate resized copies of the
    standard 640x631 template (including the user's 524x500 reference).

    >>> im = Image.new("RGB", (640, 631), "white")
    >>> im.paste("red", (317, 0, 640, 339))
    >>> im.paste("blue", (317, 339, 640, 631))
    >>> sleep, awake = split_original_template(im)
    >>> sleep.size, awake.size
    ((323, 339), (323, 292))
    >>> sleep.getpixel((1, 1)), awake.getpixel((1, 1))
    ((255, 0, 0), (0, 0, 255))
    """
    w, h = template.size
    if min(w, h) < 350 or not 0.85 <= (w / h) <= 1.15:
        raise ValueError(
            f"Expected the original, roughly square two-row template, got {w}x{h}. "
            "Use https://imgflip.com/s/meme/Sleeping-Shaq.jpg"
        )
    x0 = round(w * PHOTO_LEFT / REFERENCE_WIDTH)
    split_y = round(h * AWAKE_START / REFERENCE_HEIGHT)
    return (
        template.crop((x0, 0, w, split_y)),
        template.crop((x0, split_y, w, h)),
    )


def caption_font(size: int) -> ImageFont.ImageFont:
    for candidate in (
        "DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    raise RuntimeError("Need a TrueType bold font (e.g. DejaVu Sans)")


def wrap_by_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int) -> str:
    """Wrap text using the actual glyph widths, preserving newlines."""
    paragraphs = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            paragraphs.append("")
            continue
        lines = []
        current = words[0]
        for word in words[1:]:
            trial = current + " " + word
            bbox = draw.textbbox((0, 0), trial, font=font)
            if bbox[2] - bbox[0] <= width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
        paragraphs.append("\n".join(lines))
    return "\n".join(paragraphs)


def make_caption_cell(text: str, cell_size: int) -> Image.Image:
    canvas = Image.new("RGB", (cell_size, cell_size), "white")
    draw = ImageDraw.Draw(canvas)
    margin = max(8, round(cell_size * 0.07))
    max_w = max_h = cell_size - margin * 2
    for pt in range(round(cell_size * 0.126), 12, -1):
        font = caption_font(pt)
        lines = wrap_by_width(draw, text, font, max_w)
        spacing = max(2, round(pt * 0.12))
        bbox = draw.multiline_textbbox(
            (0, 0), lines, font=font, spacing=spacing, align="center",
        )
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        if width <= max_w and height <= max_h:
            break
    else:
        raise ValueError(f"Caption cannot fit into {cell_size}px square: {text!r}")
    x = (cell_size - width) / 2 - bbox[0]
    y = (cell_size - height) / 2 - bbox[1]
    draw.multiline_text(
        (round(x), round(y)), lines, font=font, spacing=spacing,
        fill="black", align="center",
    )
    return canvas


def make_reaction_cell(cropped: Image.Image, cell_size: int) -> Image.Image:
    """Use the whole labeled source crop, with no blur, extra crop or text.

    The source frames are near-square, but not identically proportioned; a
    small nonuniform resize fills an exact square and retains every pixel.
    """
    return cropped.resize((cell_size, cell_size), RESAMPLE)


def build_meme(
    sleep: Image.Image,
    awake: Image.Image,
    captions: tuple[str, str, str, str],
    *,
    cell_size: int = 512,
    separator: int = 3,
) -> Image.Image:
    """Assemble four [square caption | square labeled reaction] rows.

    >>> im = Image.new("RGB", (40, 40), "navy")
    >>> meme = build_meme(im, im, ("a", "b", "c", "d"), cell_size=128)
    >>> meme.size
    (256, 521)
    """
    if cell_size < 128:
        raise ValueError("--cell-size must be >= 128")
    if separator < 0:
        raise ValueError("--separator must be >= 0")
    if len(captions) != 4:
        raise ValueError("Expected four captions")
    output = Image.new("RGB", (2 * cell_size, 4 * cell_size + 3 * separator), "black")
    sleep_square = make_reaction_cell(sleep, cell_size)
    awake_square = make_reaction_cell(awake, cell_size)
    for index, (caption, reaction) in enumerate(zip(captions, (sleep_square,) * 3 + (awake_square,))):
        y = index * (cell_size + separator)
        output.paste(make_caption_cell(caption, cell_size), (0, y))
        output.paste(reaction, (cell_size, y))
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--template-src", default=SOURCE_URL,
                        help="Original two-panel Imgflip template URL or local path")
    parser.add_argument("--sleep-src", default=None,
                        help="Optional already-cropped sleeping image override (with embedded subtitle)")
    parser.add_argument("--awake-src", default=None,
                        help="Optional already-cropped awake image override (with embedded subtitle)")
    parser.add_argument("--assets-dir", type=Path, default=Path("shaq_assets"),
                        help="Source download cache and extracted reaction crops")
    parser.add_argument("--refresh", action="store_true", help="Force re-download the source")
    parser.add_argument("--download-only", action="store_true", help="Extract crops and exit")
    parser.add_argument("--captions", nargs=4, default=DEFAULT_CAPTIONS, metavar="TEXT")
    parser.add_argument("--cell-size", type=int, default=512, help="Side length of each square cell")
    parser.add_argument("--separator", type=int, default=3, help="Black row separator in pixels")
    parser.add_argument("--output", type=Path, default=Path("shaq_17_squares.png"))
    args = parser.parse_args()

    args.assets_dir.mkdir(parents=True, exist_ok=True)
    if args.sleep_src is None or args.awake_src is None:
        template = get_image(args.template_src, cache_dir=args.assets_dir, refresh=args.refresh)
        template_sleep, template_awake = split_original_template(template)
    sleep = (
        template_sleep if args.sleep_src is None
        else get_image(args.sleep_src, cache_dir=args.assets_dir, refresh=args.refresh)
    )
    awake = (
        template_awake if args.awake_src is None
        else get_image(args.awake_src, cache_dir=args.assets_dir, refresh=args.refresh)
    )

    sleep_path = args.assets_dir / "sleep_embedded_label.png"
    awake_path = args.assets_dir / "awake_embedded_label.png"
    sleep.save(sleep_path)
    awake.save(awake_path)
    print(f"Extracted {sleep_path} ({sleep.width}x{sleep.height})")
    print(f"Extracted {awake_path} ({awake.width}x{awake.height})")
    if args.download_only:
        return

    meme = build_meme(
        sleep, awake, tuple(args.captions), cell_size=args.cell_size, separator=args.separator,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    meme.save(args.output)
    print(f"Created {args.output} ({meme.width}x{meme.height})")


if __name__ == "__main__":
    main()
