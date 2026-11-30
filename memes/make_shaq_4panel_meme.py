#!/usr/bin/env python3
"""Make Shaq memes using Bidwell's 17-square packing construction.

The default stack has four [caption | reaction] rows with square cells; only
its FINAL caption uses the subtle packing watermark. The optional mosaic puts
seven AI-assisted NEW mathematics results and the 17-square punchline into
all 17 of the construction's squares: eight caption/photo pairs plus one extra
"i sleep" reaction. Unlike the old experimental version, this is oriented
as in the commonly reproduced Bidwell diagram (four axis-aligned squares at
the top, three at the bottom), and the final caption/photo are in the lower
right. The stacked meme draws the packing watermark flush to the caption
border, and ONLY behind its final caption. The other backgrounds remain blank.
The mosaic includes only newly proved or newly claimed mathematical results,
not new formalizations of long-known theorems. Optional Yang-Mills existence
is labeled as a claim pending publication and specialist verification.

Reactions come from the original two-panel Sleeping Shaq template including
its built-in subtitles. The sleeping frame's source-image X is locally
repaired; the awake image is not changed. No source photo blurring.

Packing geometry derived (rounded for visualization) from:
https://github.com/Kleddamag/the-seventeenth-square-candidate/blob/main/upper-packing-certificate.json
Geometry credit: Bidwell (1998), as reconstructed by Overbeck (2026); CC BY 4.0.
The arrangement is a certified feasible construction; global optimality is
reported but not yet independently accepted by The Squares Project.

The source is cached after the first download:
    https://imgflip.com/s/meme/Sleeping-Shaq.jpg

Requirements:
    python -m pip install pillow

The left captions use the Latin Modern Roman typeface from LaTeX / Manim
when installed. Without it, use STIX, then DejaVu Serif. Choose
--caption-weight regular for the classic LaTeX text appearance or bold for
stronger readability; override with --caption-font /path/to/font.otf.

Examples:
    python make_shaq_4panel_meme.py
    python make_shaq_4panel_meme.py --cell-size 600 --output meme.png
    python make_shaq_4panel_meme.py --download-only
    python make_shaq_4panel_meme.py --refresh
    python make_shaq_4panel_meme.py --template-src original-shaq.jpg
    python make_shaq_4panel_meme.py --caption-weight regular
    python make_shaq_4panel_meme.py --packing-opacity 0.10
    python make_shaq_4panel_meme.py --layout packing-experiment --cell-size 1000 --output packing.png
    python make_shaq_4panel_meme.py --layout packing-experiment --include-yang-mills
    python make_shaq_4panel_meme.py --keep-sleep-x --packing-opacity 0

If the remote URL fails, save the Imgflip image locally and supply its path
with --template-src. Both reaction crops are extracted automatically.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import math
import shutil
import subprocess
from functools import lru_cache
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

# Restore the original three captions; qualifications belong in the
# accompanying research notes, not the joke. The last caption is exact.
DEFAULT_CAPTIONS = (
    "Erdős unit distance conjecture disproved",
    "Navier–Stokes solved",
    "Exponential Time Hypothesis is false",
    "Bidwell's packing is globally optimal",
)

# Only genuinely new mathematical results or counterexamples are permitted
# here, never simply formalizations of old proofs. The existence of individual
# proof *claims* does not imply community acceptance. The first three phrases
# are deliberately restored to the wording of the original meme; details and
# caveats are in shaq_ai_math_sources.md.
DEFAULT_PACKING_CAPTIONS = (
    "Erdős unit distance conjecture disproved",
    "Navier–Stokes solved",
    "Exponential Time Hypothesis is false",
    "Jacobian conjecture disproved in 3D",
    "Sendov's conjecture proved",
    "Crouzeix's conjecture proved",
    "Köthe's conjecture disproved",
    "Bidwell's packing is globally optimal",
)

# An alternative seventh tile. Announced October 26, 2026: a claim that a
# rigorous 4D Yang-Mills *existence* proof was found. The mathematical artifacts
# have not been released, external verification is pending, and no mass gap was
# established. Never label this "Yang-Mills solved".
YANG_MILLS_CAPTION = "Yang–Mills existence proof claimed"
RESAMPLE = Image.Resampling.LANCZOS

# Seventeen unit-square centres and their tan(angle/2) parameters.
# Rounded to ~12 significant digits from the upper-packing certificate linked
# in the module docstring. This avoids requiring another remote asset/download.
# See vertex convention in _square_vertices(). The y-axis points upward here.
BIDWELL_SIDE = 4.675530093604551
A, B = 0.5, BIDWELL_SIDE - 0.5
T_POS, T_NEG = 0.3620438933143234, -0.3309486747227399
BIDWELL_SQUARES = (
    (A, A, 0.0), (B, A, 0.0), (1.5, A, 0.0), (B - 1.0, A, 0.0),
    (A, 1.5, 0.0), (B, 1.5, 0.0), (A, B, 0.0), (B, B, 0.0),
    (0.704202155658, 2.704202155658, T_POS),
    (1.436043493998, 3.388043433263, T_POS),
    (1.556737163171, 2.112935871840, T_POS),
    (2.288578501512, 2.796777149446, T_POS),
    (2.295286446182, 1.426683547667, T_POS),
    (3.027127784522, 2.110524825273, T_POS),
    (2.347324826510, B, 0.0),
    (3.245073712657, 3.372493861494, T_NEG),
    (B, 2.613460132513, 0.0),
)


def _square_vertices(cx: float, cy: float, t: float) -> list[tuple[float, float]]:
    """Corners of one unit square in packing coordinates.

    From the certificate's parameterization: t = tan(angle/2),
    u = ((1-t*t)/(1+t*t), 2*t/(1+t*t)), v = (-u_y, u_x).

    >>> len(_square_vertices(*BIDWELL_SQUARES[9]))
    4
    >>> len(BIDWELL_SQUARES)
    17
    """
    ux = (1 - t * t) / (1 + t * t)
    uy = 2 * t / (1 + t * t)
    vx, vy = -uy, ux
    return [
        (cx + (sx * ux + sy * vx) / 2, cy + (sx * uy + sy * vy) / 2)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def _packing_points(x: float, y: float, t: float, scale: float,
                    offset_x: float, offset_y: float) -> list[tuple[float, float]]:
    """Convert y-up packing vertices to y-down canvas pixels."""
    return [
        (offset_x + px * scale, offset_y + (BIDWELL_SIDE - py) * scale)
        for px, py in _square_vertices(x, y, t)
    ]


@lru_cache(maxsize=24)
def packing_watermark(cell_size: int, opacity: float = 0.22) -> Image.Image:
    """Render the *actual* 17-square construction as a light caption backdrop.

    opacity=0 disables the watermark; 1 shows a prominent diagram. The
    default is intentionally light enough for black serif text on top.

    >>> packing_watermark(128, 0).size
    (128, 128)
    >>> packing_watermark(128, 0).getpixel((64, 64))
    (255, 255, 255)
    >>> packing_watermark(128, 0.22).getpixel((0, 0)) != (255, 255, 255)
    True
    >>> packing_watermark(128, 0.22).getpixel((127, 127)) != (255, 255, 255)
    True
    """
    if not 0 <= opacity <= 1:
        raise ValueError('--packing-opacity must be between 0 and 1')
    background = Image.new('RGBA', (cell_size, cell_size), (255, 255, 255, 255))
    if opacity == 0:
        return background.convert('RGB')
    layer = Image.new('RGBA', (cell_size, cell_size))
    draw = ImageDraw.Draw(layer)
    # Flush to the actual square-cell edges, with no inset/margin.
    # Pixel centers range from 0 to cell_size-1, so the outer packing border
    # reaches the edge without drawing outside the image.
    margin = 0.0
    scale = (cell_size - 1) / BIDWELL_SIDE
    for orig_x, orig_y, t in BIDWELL_SQUARES:
        x, y = canonical_packing_position(orig_x, orig_y)
        points = _packing_points(x, y, t, scale, margin, margin)
        fill_alpha = round((80 if t else 56) * opacity)
        draw.polygon(points, fill=(135, 153, 182, fill_alpha))
        draw.line(points + [points[0]], fill=(71, 89, 124, round(230 * opacity)),
                  width=max(1, round(cell_size / 350)), joint='curve')
    draw.rectangle(
        (0, 0, cell_size - 1, cell_size - 1),
        outline=(71, 89, 124, round(240 * opacity)),
        width=max(1, round(cell_size / 300)),
    )
    return Image.alpha_composite(background, layer).convert('RGB')


def remove_sleep_x(image: Image.Image) -> Image.Image:
    """Remove the dark X badge baked into the original sleeping frame.

    This is a tiny, local harmonic interpolation across the circular UI badge;
    it changes no pixels outside the small top-left patch, keeps the embedded
    'i sleep' text and does not blur/crop the original photograph. It is tuned
    for the standard Imgflip two-reaction frame; don't use on arbitrary photos.

    >>> solid = Image.new('RGB', (323, 339), (15, 25, 35))
    >>> remove_sleep_x(solid).getpixel((200, 250))
    (15, 25, 35)
    """
    img = image.convert('RGB').copy()
    width, height = img.size
    cx = round(width * 0.110)
    cy = round(height * 0.068)
    rx = max(4, round(width * 0.080))
    ry = max(4, round(height * 0.092))
    pad = 3
    left = max(0, cx - rx - pad)
    top = max(0, cy - ry - pad)
    right = min(width, cx + rx + pad + 1)
    bottom = min(height, cy + ry + pad + 1)
    w, h = right - left, bottom - top
    pixels = [[img.getpixel((left + x, top + y)) for x in range(w)] for y in range(h)]
    masked = [[((left + x - cx) / rx) ** 2 + ((top + y - cy) / ry) ** 2 < 1
               for x in range(w)] for y in range(h)]
    # Initialize to intact pixels just right of the badge. Iterations then
    # reconstruct the entire area from its boundary, with zero changes outside.
    for y in range(h):
        for x in range(w):
            if masked[y][x]:
                pixels[y][x] = pixels[y][w - 1]
    for _ in range(185):
        for y in range(h):
            for x in range(w):
                if not masked[y][x]:
                    continue
                neighbors = [pixels[ny][nx] for nx, ny in
                             ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                             if 0 <= nx < w and 0 <= ny < h]
                pixels[y][x] = tuple(
                    round(sum(v[c] for v in neighbors) / len(neighbors)) for c in range(3)
                )
    for y in range(h):
        for x in range(w):
            if masked[y][x]:
                img.putpixel((left + x, top + y), pixels[y][x])
    return img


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


@lru_cache(maxsize=None)
def find_caption_font(weight: str = "bold", override: str | None = None) -> str:
    """Find a LaTeX-style font, preferring the actual Latin Modern Roman face.

    Latin Modern is a Unicode-capable Computer Modern successor, including
    the double-acute accent in Erdős and the en dash in Navier–Stokes.
    STIX and DejaVu Serif are bundled with many Python/Linux environments.

    No font files are bundled or downloaded by this generator.
    """
    if weight not in ("regular", "bold"):
        raise ValueError(f"Unknown caption weight: {weight}")
    if override is not None:
        font_file = Path(override).expanduser()
        if not font_file.is_file():
            raise FileNotFoundError(f"Caption font not found: {font_file}")
        return str(font_file)

    latin_modern = f"lmroman10-{'bold' if weight == 'bold' else 'regular'}.otf"
    # Standard TeX Live directories on Linux and Mac. Also use kpsewhich for
    # nonstandard TeX installations (without requiring LaTeX for rendering).
    candidates = [
        Path('/usr/share/texmf/fonts/opentype/public/lm') / latin_modern,
        Path('/usr/share/texlive/texmf-dist/fonts/opentype/public/lm') / latin_modern,
        Path('/usr/local/share/fonts') / latin_modern,
        Path.home() / '.local/share/fonts' / latin_modern,
    ]
    if shutil.which('kpsewhich'):
        try:
            result = subprocess.run(
                ['kpsewhich', latin_modern],
                check=False, capture_output=True, text=True, timeout=3,
            )
            if result.returncode == 0 and result.stdout.strip():
                candidates.insert(0, Path(result.stdout.strip()))
        except (OSError, subprocess.TimeoutExpired):
            pass
    texlive_root = Path('/usr/local/texlive')
    if texlive_root.is_dir():
        candidates.extend(texlive_root.glob(f'*/texmf-dist/fonts/opentype/public/lm/{latin_modern}'))

    # STIX was designed to support technical/scientific typesetting and has
    # the Unicode glyphs used here. Final fallback is a standard serif font.
    if weight == 'bold':
        fallback_names = (
            'STIXGeneral-Bold.otf',
            '/usr/share/fonts/opentype/stix/STIXGeneral-Bold.otf',
            'STIXGeneralBol.ttf',
            'DejaVuSerif-Bold.ttf',
        )
    else:
        fallback_names = (
            'STIXGeneral-Regular.otf',
            '/usr/share/fonts/opentype/stix/STIXGeneral-Regular.otf',
            'STIXGeneral.ttf',
            'DejaVuSerif.ttf',
        )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    # ImageFont.truetype() searches some platform font directories by name.
    for name in fallback_names:
        try:
            ImageFont.truetype(name, 24)
            return name
        except OSError:
            continue
    raise RuntimeError(
        'No LaTeX-style serif font available. Install Latin Modern or '
        'STIX, or pass --caption-font /path/to/font.otf.'
    )


def caption_font(size: int, *, font_file: str) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_file, size)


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


def make_caption_cell(text: str, cell_size: int, *, font_file: str | None = None,
                      packing_opacity: float = 0.22) -> Image.Image:
    canvas = packing_watermark(cell_size, packing_opacity).copy()
    draw = ImageDraw.Draw(canvas)
    margin = max(8, round(cell_size * 0.07))
    max_w = max_h = cell_size - margin * 2
    if font_file is None:
        font_file = find_caption_font()
    for pt in range(round(cell_size * 0.142), 12, -1):
        font = caption_font(pt, font_file=font_file)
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
    font_file: str | None = None,
    packing_opacity: float = 0.22,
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
    if font_file is None:
        font_file = find_caption_font()
    output = Image.new("RGB", (2 * cell_size, 4 * cell_size + 3 * separator), "black")
    sleep_square = make_reaction_cell(sleep, cell_size)
    awake_square = make_reaction_cell(awake, cell_size)
    for index, (caption, reaction) in enumerate(zip(captions, (sleep_square,) * 3 + (awake_square,))):
        y = index * (cell_size + separator)
        caption_bg_opacity = packing_opacity if index == 3 else 0.0
        output.paste(make_caption_cell(caption, cell_size, font_file=font_file,
                                       packing_opacity=caption_bg_opacity), (0, y))
        output.paste(reaction, (cell_size, y))
    return output



def canonical_packing_position(x: float, y: float) -> tuple[float, float]:
    """Rotate the certificate pose 180 degrees into the standard pictured pose.

    This gives four axis-aligned top tiles and three along the bottom.
    Angles of squares are unchanged modulo 180 degrees.

    >>> canonical_packing_position(0.5, 0.5)
    (4.175530093604551, 4.175530093604551)
    """
    return BIDWELL_SIDE - x, BIDWELL_SIDE - y


def packing_tile_assignments() -> dict[int, tuple[str, int | None]]:
    """Assign exactly 8 captions, 8 reactions, and one extra reaction.

    The final caption is tilted square 9 (bottom right in canonical pose),
    and the awake reaction is square 6 (bottom-right axis-aligned tile).

    >>> a = packing_tile_assignments()
    >>> len(a), a[9], a[6], a[7]
    (17, ('caption', 7), ('awake', 7), ('sleep-extra', None))
    >>> sorted(a) == list(range(17))
    True
    """
    # Layout order: top row -> central cluster -> lower right punchline.
    pairs = [
        (1, 3),    # upper-left first pair
        (2, 0),    # upper-right second pair
        (5, 13),   # upper left / central tilted
        (12, 4),   # upper middle / right edge
        (16, 15),  # mid-left / lower-left tilted
        (10, 8),   # central / right tilted
        (11, 14),  # lower middle / bottom middle
        (9, 6),    # FINAL: bottom-right tilted caption + axis photo
    ]
    assignments: dict[int, tuple[str, int | None]] = {}
    for panel, (caption_tile, reaction_tile) in enumerate(pairs):
        assignments[caption_tile] = ('caption', panel)
        assignments[reaction_tile] = ('awake' if panel == 7 else 'sleep', panel)
    assignments[7] = ('sleep-extra', None)  # 17th odd-one-out
    assert len(assignments) == len(BIDWELL_SQUARES) == 17
    return assignments


def build_packing_experiment(sleep: Image.Image, awake: Image.Image,
                             captions: tuple[str, ...], *,
                             cell_size: int = 512, font_file: str | None = None) -> Image.Image:
    """Draw all 17 tiles in their commonly pictured (180-degree rotated) pose.

    Tile images, including the embedded original meme subtitles, are left
    unchanged. Their *placements* and the tilted tile orientations follow the
    original geometry; no fake grid, discarded tiles, or invented results.
    """
    if font_file is None:
        font_file = find_caption_font()
    if cell_size < 128:
        raise ValueError('cell_size must be >= 128')
    if len(captions) != 8:
        raise ValueError('Expected eight captions for packing-experiment layout')
    side_px = cell_size * 2
    margin = max(16, round(side_px * 0.035))
    scale = (side_px - 2 * margin) / BIDWELL_SIDE
    tile_px = round(scale)
    canvas = Image.new('RGB', (side_px, side_px), (250, 250, 251))
    assignments = packing_tile_assignments()

    for index, (orig_x, orig_y, t) in enumerate(BIDWELL_SQUARES):
        x, y = canonical_packing_position(orig_x, orig_y)
        role, panel = assignments[index]
        if role == 'caption':
            assert panel is not None
            tile = make_caption_cell(captions[panel], tile_px,
                                     font_file=font_file, packing_opacity=0.0)
        elif role == 'awake':
            tile = make_reaction_cell(awake, tile_px)
        else:
            tile = make_reaction_cell(sleep, tile_px)
        if t:
            angle = math.degrees(2 * math.atan(t))
            rotated = tile.convert('RGBA').rotate(
                angle, resample=Image.Resampling.BICUBIC, expand=True
            )
            mask = Image.new('L', (tile_px, tile_px), 255).rotate(
                angle, resample=Image.Resampling.BICUBIC, expand=True
            )
        else:
            rotated = tile
            mask = Image.new('L', tile.size, 255)
        centre_x = margin + x * scale
        centre_y = margin + (BIDWELL_SIDE - y) * scale
        px = round(centre_x - rotated.width / 2)
        py = round(centre_y - rotated.height / 2)
        canvas.paste(rotated, (px, py), mask)

    draw = ImageDraw.Draw(canvas)
    for orig_x, orig_y, t in BIDWELL_SQUARES:
        x, y = canonical_packing_position(orig_x, orig_y)
        polygon = _packing_points(x, y, t, scale, margin, margin)
        draw.line(
            polygon + [polygon[0]], fill=(72, 80, 94),
            width=max(2, round(side_px / 500))
        )
    draw.rectangle(
        (margin, margin, side_px - margin, side_px - margin),
        outline=(72, 80, 94), width=max(2, round(side_px / 500))
    )
    return canvas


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
    parser.add_argument("--packing-captions", nargs=8, default=None, metavar="TEXT",
                        help="Override all eight packing-mosaic captions")
    parser.add_argument("--include-yang-mills", action="store_true",
                        help="Use the claimed Yang-Mills existence result in slot 7 instead of verified Köthe disproof")
    parser.add_argument("--caption-weight", choices=("bold", "regular"), default="bold",
                        help="LaTeX font weight (default: bold for readability)")
    parser.add_argument("--caption-font", default=None,
                        help="Optional .otf/.ttf font file override for left captions")
    parser.add_argument("--cell-size", type=int, default=512, help="Side length of each square cell")
    parser.add_argument("--separator", type=int, default=3, help="Black row separator in pixels")
    parser.add_argument("--packing-opacity", type=float, default=0.22,
                        help="Watermark intensity on final caption cell only (0..1, default 0.22)")
    parser.add_argument("--keep-sleep-x", action="store_true",
                        help="Preserve the X UI badge from the original image (default removes it)")
    parser.add_argument("--layout", choices=("stack", "packing-experiment"), default="stack",
                        help="Readable four-row meme, or exploratory 17-square mosaic")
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

    if not args.keep_sleep_x and args.sleep_src is None:
        sleep = remove_sleep_x(sleep)

    sleep_path = args.assets_dir / "sleep_embedded_label.png"
    awake_path = args.assets_dir / "awake_embedded_label.png"
    sleep.save(sleep_path)
    awake.save(awake_path)
    print(f"Extracted {sleep_path} ({sleep.width}x{sleep.height})")
    print(f"Extracted {awake_path} ({awake.width}x{awake.height})")
    if args.download_only:
        return

    font_file = find_caption_font(args.caption_weight, args.caption_font)
    print(f"Caption font: {font_file}")
    if args.layout == 'packing-experiment':
        packing_captions = list(args.packing_captions or DEFAULT_PACKING_CAPTIONS)
        if args.include_yang_mills:
            if args.packing_captions is not None:
                parser.error("--include-yang-mills cannot be combined with --packing-captions")
            packing_captions[6] = YANG_MILLS_CAPTION
        meme = build_packing_experiment(
            sleep, awake, tuple(packing_captions), cell_size=args.cell_size,
            font_file=font_file,
        )
    else:
        meme = build_meme(
            sleep, awake, tuple(args.captions), cell_size=args.cell_size,
            separator=args.separator, font_file=font_file,
            packing_opacity=args.packing_opacity,
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    meme.save(args.output)
    print(f"Created {args.output} ({meme.width}x{meme.height})")


if __name__ == "__main__":
    main()
