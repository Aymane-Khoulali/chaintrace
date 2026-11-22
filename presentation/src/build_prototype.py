"""Generate the ChainTrace cinematic PowerPoint prototype."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "presentation" / "chaintrace_prototype.pptx"

UIR_LOGO = ROOT / "report/figures/uir-college.png"
TICLAB_LOGO = ROOT / "report/figures/ticlab.png"

W, H = 13.333, 7.5

BG = (12, 18, 36)
WHITE = (249, 250, 255)
MUTED = (166, 179, 208)
VIOLET = (169, 133, 255)
ACCENT = (104, 89, 225)
EDGE = (66, 78, 119)
CYAN = (102, 225, 229)


def rgb(color):
    return RGBColor(*color)


prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)


def add_slide():
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    return slide


def add_text(slide, text, x, y, w, h,
             size=24, color=WHITE, bold=False,
             align=PP_ALIGN.LEFT, name=None):
    shape = slide.shapes.add_textbox(
        Inches(x), Inches(y), Inches(w), Inches(h)
    )
    if name:
        shape.name = name

    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0

    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = "Aptos Display"
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = rgb(color)
    return shape


def add_line(slide, x1, y1, x2, y2,
             color=EDGE, thickness=1.5):
    from pptx.enum.shapes import MSO_CONNECTOR

    line = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Inches(x1), Inches(y1),
        Inches(x2), Inches(y2)
    )
    line.line.color.rgb = rgb(color)
    line.line.width = Pt(thickness)
    return line


def add_node(slide, node_id, x, y,
             diameter=0.22, highlight=False):
    node = slide.shapes.add_shape(
        MSO_SHAPE.OVAL,
        Inches(x - diameter / 2),
        Inches(y - diameter / 2),
        Inches(diameter),
        Inches(diameter)
    )

    # Matching names help PowerPoint Morph associate
    # the same editable object across two slides.
    node.name = f"!!chaintrace_node_{node_id}"

    node.fill.solid()
    node.fill.fore_color.rgb = rgb(
        CYAN if highlight else VIOLET
    )

    node.line.fill.background()
    return node


def add_logo(slide, file, x, y, w, h, name):
    from PIL import Image

    with Image.open(file) as img:
        aspect = img.width / img.height

    if w / h > aspect:
        actual_h = h
        actual_w = h * aspect
    else:
        actual_w = w
        actual_h = w / aspect

    shape = slide.shapes.add_picture(
        str(file),
        Inches(x + (w - actual_w) / 2),
        Inches(y + (h - actual_h) / 2),
        width=Inches(actual_w),
        height=Inches(actual_h),
    )
    shape.name = name
    return shape


def draw_network(slide, positions, highlights=()):
    edges = [
        (0, 1), (0, 2), (1, 3), (1, 4),
        (2, 4), (2, 5), (3, 6), (4, 6),
        (4, 7), (5, 7), (6, 8), (7, 8),
        (8, 9), (7, 10), (9, 11),
    ]

    for a, b in edges:
        add_line(
            slide, *positions[a], *positions[b],
            color=CYAN if a in highlights
            and b in highlights else EDGE,
            thickness=2 if a in highlights
            and b in highlights else 1.2,
        )

    for i, (x, y) in enumerate(positions):
        add_node(
            slide,
            i,
            x,
            y,
            diameter=0.28 if i in highlights else 0.18,
            highlight=i in highlights,
        )


# --------------------------------------------------
# Slide 1 — Cover
# --------------------------------------------------

slide1 = add_slide()

add_logo(
    slide1, UIR_LOGO,
    0.7, 0.35, 2.4, 0.85,
    "UIR Logo"
)

add_logo(
    slide1, TICLAB_LOGO,
    10.15, 0.35, 2.3, 0.85,
    "TICLab Logo"
)

add_text(
    slide1,
    "NOSQL DATABASES  /  2026–2027",
    0.75, 1.65, 7.2, 0.3,
    size=13, color=VIOLET
)

add_text(
    slide1, "ChainTrace",
    0.75, 2.18, 8, 1.05,
    size=62, bold=True,
    name="!!chaintrace_title"
)

add_text(
    slide1,
    "Bitcoin Transaction Graph:\nTracing Illicit Funds",
    0.8, 3.43, 6.3, 1.05,
    size=24, color=MUTED,
)

add_text(
    slide1,
    "Aymane Khoulali  ·  Ghizlane Chahid\n"
    "Mohamed Raiss  ·  Aya Cheqri",
    0.8, 6.3, 8, 0.65,
    size=14, color=MUTED,
)

add_text(
    slide1,
    "Professor Anas Knari",
    9.2, 6.55, 3.3, 0.35,
    size=13, color=MUTED,
    align=PP_ALIGN.RIGHT
)

network1 = [
    (8.2, 2.5), (9.4, 1.9), (9.1, 3.4),
    (10.8, 1.7), (10.6, 2.9), (8.5, 4.5),
    (11.8, 2.2), (10.1, 4.6), (11.7, 4.0),
    (12.1, 5.2), (9.1, 5.65), (12.5, 6.0)
]

draw_network(slide1, network1, highlights={1, 4, 7, 8})


# --------------------------------------------------
# Slide 2 — The investigation problem
# --------------------------------------------------

slide2 = add_slide()

add_text(
    slide2,
    "01 / THE INVESTIGATION PROBLEM",
    0.8, 0.65, 9, 0.4,
    size=14, color=VIOLET,
)

add_text(
    slide2,
    "Follow the connections.",
    0.8, 1.3, 11.3, 0.9,
    size=42, bold=True
)

add_text(
    slide2,
    "Bitcoin transactions form a directed network. "
    "ChainTrace models these relationships to investigate "
    "connected transactions and multi-hop paths.",
    0.8, 2.35, 5.15, 1.55,
    size=22, color=MUTED,
)

add_text(
    slide2,
    "GRAPH STRUCTURE IS AN INVESTIGATIVE SIGNAL,\n"
    "NOT PROOF OF ILLICIT ACTIVITY.",
    0.8, 5.65, 5.4, 0.85,
    size=13, color=CYAN,
)

network2 = [
    (7.0, 3.2), (8.1, 2.1), (8.0, 4.15),
    (9.35, 1.65), (9.5, 3.1), (7.1, 5.35),
    (11.0, 2.0), (9.25, 5.05), (11.15, 4.2),
    (12.15, 5.1), (8.3, 6.2), (12.4, 6.1)
]

draw_network(slide2, network2, highlights={1, 4, 7, 8})


# --------------------------------------------------
# Save and verify
# --------------------------------------------------

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUTPUT)

check = Presentation(OUTPUT)

assert len(check.slides) == 2
assert abs(check.slide_width / check.slide_height - 16 / 9) < 0.001

for slide in check.slides:
    names = {shape.name for shape in slide.shapes}

    for i in range(12):
        assert f"!!chaintrace_node_{i}" in names

print("PASS: Two editable prototype slides generated.")
print("PASS: Matching graph nodes preserved for Morph.")
print("PASS: 16:9 widescreen format.")
print("OUTPUT:", OUTPUT)
print("SIZE:", round(OUTPUT.stat().st_size / 1024), "KB")
