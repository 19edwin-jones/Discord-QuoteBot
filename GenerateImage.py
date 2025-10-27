import io
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ---- Configuration ----------------------------------------------------------
DEFAULT_SIZE = (1200, 800)
LEFT_RATIO = 0.50
PADDING_RATIO = 0.06
BASE_QUOTE_RATIO = 0.05
BASE_NAME_RATIO = 0.05
MIN_QUOTE_RATIO = 0.045
LINE_SPACING_RATIO = 0.35
QUOTE_NAME_GAP_RATIO = 0.9
# -----------------------------------------------------------------------------

_SERIF = [
    "fonts/Times New Roman.ttf",
]
_ITALIC = [
    "fonts/Times New Roman Italic.ttf",
]

def _normalize_size(size):
    if isinstance(size, (tuple, list)) and len(size) == 2:
        return int(size[0]), int(size[1])
    if isinstance(size, int):
        return size, int(size * 2 / 3)
    return DEFAULT_SIZE

def _tt(paths, size):
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return None

def _metrics(font):
    b = font.getbbox("Ag")
    return b[3] - b[1]

def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], []
    for w in words:
        test = (" ".join(cur + [w])).strip()
        if draw.textlength(test, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines

def generate_quote_image(img_bytes: bytes, quote: str, author: str, size=DEFAULT_SIZE) -> bytes:
    W, H = _normalize_size(size)
    canvas = Image.new("RGB", (W, H), "black")

    # ---- Left portrait ------------------------------------------------------
    left_w = int(W * LEFT_RATIO)
    src = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    src = ImageOps.fit(src, (left_w, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    src = ImageOps.grayscale(src).convert("RGB")
    canvas.paste(src, (0, 0))

    # ---- Text geometry ------------------------------------------------------
    pad = int(W * PADDING_RATIO)
    text_x = left_w + pad
    text_w = W - text_x - pad
    text_h = H - 2 * pad

    draw = ImageDraw.Draw(canvas)
    q_text = f"“{quote}”"
    by_text = f"– {author}"

    quote_px = int(W * BASE_QUOTE_RATIO)
    name_px = int(W * BASE_NAME_RATIO)
    font_q = _tt(_SERIF, quote_px) or ImageFont.load_default()
    font_n = _tt(_ITALIC, name_px) or _tt(_SERIF, name_px) or font_q

    def block_height(fq, fn):
        q_lines = _wrap(draw, q_text, fq, text_w)
        a_lines = _wrap(draw, by_text, fn, text_w)
        lh_q = _metrics(fq)
        lh_n = _metrics(fn)
        spacing = int(lh_q * LINE_SPACING_RATIO)
        gap = int(lh_q * QUOTE_NAME_GAP_RATIO)
        total_h = (
            len(q_lines) * lh_q
            + (len(q_lines) - 1) * spacing
            + gap
            + len(a_lines) * lh_n
        )
        return total_h, q_lines, a_lines, lh_q, lh_n, spacing, gap

    total_h, q_lines, a_lines, lh_q, lh_n, spacing, gap = block_height(font_q, font_n)

    # ---- Shrink only if text overflows --------------------------------------
    min_px = int(W * MIN_QUOTE_RATIO)
    while total_h > text_h and quote_px > min_px:
        quote_px = max(min_px, int(quote_px * 0.93))
        name_px = max(int(W * 0.04), int(quote_px * 0.72))
        font_q = _tt(_SERIF, quote_px) or font_q
        font_n = _tt(_ITALIC, name_px) or _tt(_SERIF, name_px) or font_q
        total_h, q_lines, a_lines, lh_q, lh_n, spacing, gap = block_height(font_q, font_n)

    # ---- Draw text centered vertically --------------------------------------
    y = (H - total_h) // 2
    for line in q_lines:
        draw.text((text_x, y), line, fill="white", font=font_q)
        y += lh_q + spacing
    y += gap
    for line in a_lines:
        draw.text((text_x, y), line, fill="white", font=font_n)
        y += lh_n

    # ---- Export -------------------------------------------------------------
    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    out.seek(0)
    return out.read()
