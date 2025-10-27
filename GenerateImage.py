import io
from PIL import Image, ImageDraw, ImageFont, ImageOps

# ---- Configuration ----------------------------------------------------------
DEFAULT_SIZE = (1200, 800)
LEFT_PANEL_RATIO = 0.50           # Width ratio of portrait section
TEXT_PADDING_RATIO = 0.06         # Padding around text block
BASE_QUOTE_FONT_RATIO = 0.05      # Quote font size relative to image width
BASE_AUTHOR_FONT_RATIO = 0.05     # Author font size relative to image width
MIN_QUOTE_FONT_RATIO = 0.045      # Minimum quote font ratio when scaling down
LINE_SPACING_RATIO = 0.35         # Line spacing between wrapped lines
QUOTE_AUTHOR_GAP_RATIO = 0.9      # Gap between quote block and author block
# -----------------------------------------------------------------------------

SERIF_FONTS = ["fonts/Times New Roman.ttf"]
ITALIC_FONTS = ["fonts/Times New Roman Italic.ttf"]

# ---- Helper functions -------------------------------------------------------

def normalize_size(size):
    """Ensure size is a (width, height) tuple."""
    if isinstance(size, (tuple, list)) and len(size) == 2:
        return int(size[0]), int(size[1])
    if isinstance(size, int):
        return size, int(size * 2 / 3)
    return DEFAULT_SIZE


def load_font(font_paths, pixel_size):
    """Try loading a font from multiple paths; return the first available."""
    for path in font_paths:
        try:
            return ImageFont.truetype(path, pixel_size)
        except Exception:
            continue
    return None


def get_line_height(font):
    """Return the vertical height of a font in pixels."""
    bbox = font.getbbox("Ag")
    return bbox[3] - bbox[1]


def wrap_text(draw_context, text, font, max_width):
    """Wrap text into multiple lines so it fits within max_width."""
    words = text.split()
    lines = []
    current_line = []

    for word in words:
        test_line = (" ".join(current_line + [word])).strip()
        if draw_context.textlength(test_line, font=font) <= max_width or not current_line:
            current_line.append(word)
        else:
            lines.append(" ".join(current_line))
            current_line = [word]

    if current_line:
        lines.append(" ".join(current_line))

    return lines


# ---- Main function ----------------------------------------------------------

def generate_quote_image(image_bytes: bytes, quote_text: str, author_name: str, size=DEFAULT_SIZE) -> bytes:
    """Generate a quote image with portrait on the left and text on the right."""
    width, height = normalize_size(size)
    canvas = Image.new("RGB", (width, height), "black")

    # ---- Left portrait section ---------------------------------------------
    left_panel_width = int(width * LEFT_PANEL_RATIO)
    portrait = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    portrait = ImageOps.fit(portrait, (left_panel_width, height), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    portrait = ImageOps.grayscale(portrait).convert("RGB")
    canvas.paste(portrait, (0, 0))

    # ---- Text area geometry -------------------------------------------------
    padding = int(width * TEXT_PADDING_RATIO)
    text_x = left_panel_width + padding
    text_area_width = width - text_x - padding
    text_area_height = height - 2 * padding

    draw_context = ImageDraw.Draw(canvas)
    author_text = f"– {author_name}"

    quote_font_size = int(width * BASE_QUOTE_FONT_RATIO)
    author_font_size = int(width * BASE_AUTHOR_FONT_RATIO)

    quote_font = load_font(SERIF_FONTS, quote_font_size) or ImageFont.load_default()
    author_font = load_font(ITALIC_FONTS, author_font_size) or load_font(SERIF_FONTS, author_font_size) or quote_font

    def calculate_text_block_height(quote_font, author_font):
        wrapped_quote_lines = wrap_text(draw_context, quote_text, quote_font, text_area_width)
        wrapped_author_lines = wrap_text(draw_context, author_text, author_font, text_area_width)

        quote_line_height = get_line_height(quote_font)
        author_line_height = get_line_height(author_font)
        line_spacing = int(quote_line_height * LINE_SPACING_RATIO)
        quote_author_gap = int(quote_line_height * QUOTE_AUTHOR_GAP_RATIO)

        total_height = (
            len(wrapped_quote_lines) * quote_line_height
            + (len(wrapped_quote_lines) - 1) * line_spacing
            + quote_author_gap
            + len(wrapped_author_lines) * author_line_height
        )

        return total_height, wrapped_quote_lines, wrapped_author_lines, quote_line_height, author_line_height, line_spacing, quote_author_gap

    total_text_height, wrapped_quote_lines, wrapped_author_lines, quote_line_height, author_line_height, line_spacing, quote_author_gap = calculate_text_block_height(quote_font, author_font)

    # ---- Scale text if it overflows the area --------------------------------
    min_quote_font_size = int(width * MIN_QUOTE_FONT_RATIO)
    while total_text_height > text_area_height and quote_font_size > min_quote_font_size:
        quote_font_size = max(min_quote_font_size, int(quote_font_size * 0.93))
        author_font_size = max(int(width * 0.04), int(quote_font_size * 0.72))
        quote_font = load_font(SERIF_FONTS, quote_font_size) or quote_font
        author_font = load_font(ITALIC_FONTS, author_font_size) or load_font(SERIF_FONTS, author_font_size) or quote_font
        total_text_height, wrapped_quote_lines, wrapped_author_lines, quote_line_height, author_line_height, line_spacing, quote_author_gap = calculate_text_block_height(quote_font, author_font)

    # ---- Draw text centered vertically --------------------------------------
    current_y = (height - total_text_height) // 2

    # Draw quote lines
    for line in wrapped_quote_lines:
        draw_context.text((text_x, current_y), line, fill="white", font=quote_font)
        current_y += quote_line_height + line_spacing

    # Add gap between quote and author
    current_y += quote_author_gap

    # Draw author lines
    for line in wrapped_author_lines:
        draw_context.text((text_x, current_y), line, fill="white", font=author_font)
        current_y += author_line_height

    # ---- Export -------------------------------------------------------------
    output_stream = io.BytesIO()
    canvas.save(output_stream, format="PNG", optimize=True)
    output_stream.seek(0)
    return output_stream.read()
