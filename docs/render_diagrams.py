"""Regenerate the README visuals with Python and ImageMagick (magick or convert)."""

from html import escape
from pathlib import Path
from shutil import which
from subprocess import run
from tempfile import TemporaryDirectory

IMAGES = Path(__file__).resolve().parent / "images"
INK = "#182C42"
PAPER = "#F6F9FC"
BLUE = "#D9EDFA"
GREEN = "#DCF1E5"
LILAC = "#EEE5F7"
AMBER = "#FFDA83"
LINE = "#A0B1C3"


def rect(x, y, w, h, fill, stroke="none", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def text(x, y, value, size=20, *, mono=False, bold=False, fill=INK):
    family = "DejaVu Sans Mono" if mono else "DejaVu Sans"
    weight = "bold" if bold else "normal"
    return (
        f'<text x="{x}" y="{y}" xml:space="preserve" font-family="{family}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}">{escape(value)}</text>'
    )


def svg(width, height, body, title):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title, quote=True)}">'
        f"<title>{escape(title)}</title>{rect(0, 0, width, height, PAPER, radius=0)}"
        f"{''.join(body)}</svg>\n"
    )


# stage, operation, inputs (active value first), outputs, explanatory caption
STEPS = [
    (
        0,
        "load_dotenv() → OpenAI()",
        ["OPENAI_API_KEY (not displayed)", "Environment or local .env"],
        ["client: OpenAI", "No API call during setup"],
        "Initialize one client for both passage and query embeddings.",
    ),
    (
        0,
        "csv.DictReader(file)",
        ['row["content"]', "title, content, url, source"],
        ["One article string", "First article: 8,438 chars"],
        "The CSV header supplies field names; only content is collected.",
    ),
    (
        0,
        "split_into_chunk(text, 1024)",
        ["text[1024:2048]", "Window 2 of the first article"],
        ["One 1,024-char slice", "9 chunks from this article"],
        "range() advances by 1,024 characters. The last slice can be shorter.",
    ),
    (
        0,
        "chunks.extend(...) → pd.DataFrame(...)",
        ["[chunk 0, chunk 1, …]", "A flat list, not nested lists"],
        ["df.shape = (174, 1)", "One chunk per row"],
        "extend() adds each string separately; pandas creates one column.",
    ),
    (
        0,
        "get_embeddings(chunk)",
        ["input=[cleaned_chunk]", "Remove newline characters"],
        ["response.data[0].embedding", "174 vectors, one per row"],
        "The OpenAI API returns a vector; tqdm shows progress across chunks.",
    ),
    (
        1,
        "get_embeddings(QUESTION)",
        ["input=[cleaned_question]", "Same embedding model"],
        ["question_embedding", "One vector for the question"],
        "The question and chunks must share the same vector space.",
    ),
    (
        1,
        "cosine_similarity(query, passages)",
        ["(1, 1536) vs (174, 1536)", "One query vs all chunk vectors"],
        ["scores.shape = (1, 174)", "One score per DataFrame row"],
        "The current script stops here. Scores are computed, not ranked.",
    ),
    (
        2,
        "Planned: rank → prompt → generate",
        ["number_of_chunks_to_retrieve = 3", "Defined but not used yet"],
        ["Top-k chunks → context", "Context + question → answer"],
        "Not executed: no sorting, context prompt, or answer call yet.",
    ),
]


def trace_frame(index):
    stage, operation, inputs, outputs, caption = STEPS[index]
    body = [
        text(28, 42, "Follow the data", 30, bold=True),
        text(830, 40, f"{index + 1:02d} / {len(STEPS):02d}", 18, mono=True),
    ]
    for n, (name, color) in enumerate(
        zip(("Preprocess", "Retrieve", "Augment (planned)"), (BLUE, GREEN, LILAC))
    ):
        x = 28 + n * 300
        body += [
            rect(x, 60, 282, 43, color, INK if n == stage else LINE),
            text(
                x + 14, 88, ("●  " if n == stage else "○  ") + name, 18, bold=n == stage
            ),
        ]
    body += [
        text(28, 148, operation, 25, bold=True, mono=True),
        rect(28, 174, 412, 138, "#FFFFFF", LINE),
        rect(500, 174, 412, 138, "#FFFFFF", LINE),
        text(46, 205, "Value being processed", 17, bold=True),
        text(518, 205, "Output", 17, bold=True),
        rect(44, 218, 380, 38, AMBER),
        text(54, 244, inputs[0], 17, mono=True),
        text(54, 286, inputs[1], 17),
        text(453, 252, "→", 29, bold=True),
        text(518, 244, outputs[0], 17, mono=True),
        text(518, 286, outputs[1], 17),
        text(28, 352, caption, 18),
    ]
    for n in range(len(STEPS)):
        body.append(
            rect(28 + n * 112, 374, 100, 6, INK if n == index else BLUE, radius=3)
        )
    return svg(940, 403, body, f"Step {index + 1}: {operation}")


def data_shapes():
    body = [
        text(28, 44, "From rows to vectors", 30, bold=True),
        text(
            28,
            76,
            "The DataFrame row index still identifies the passage after scoring.",
            18,
        ),
    ]
    for x, width, color, label, rows in (
        (
            28,
            424,
            BLUE,
            "DataFrame  (174 × 2)",
            [
                "index   chunk           embedding",
                "  0     LLM Variants…   [a₀, a₁, …]",
                "  1     ational code…   [b₀, b₁, …]",
                "  ⋮     ⋮              ⋮",
            ],
        ),
        (
            484,
            428,
            GREEN,
            "Query scores  (1 × 174)",
            [
                "    index 0   index 1   …",
                "[[  score₀,   score₁,   …  ]]",
                "",
                "scores[0, i] ↔ df.iloc[i]",
            ],
        ),
    ):
        body += [
            rect(x, 100, width, 194, "#FFFFFF", LINE),
            rect(x, 100, width, 45, color),
            text(x + 16, 129, label, 20, bold=True),
        ]
        for i, row in enumerate(rows):
            if i == 1:
                highlight = (x + 9, width - 18) if color == BLUE else (x + 53, 77)
                body.append(rect(highlight[0], 181, highlight[1], 28, AMBER, radius=4))
            body.append(text(x + 16, 172 + i * 30, row, 17, mono=True))
    body += [
        text(
            28,
            336,
            "Each embedding is one cell; each score is one scalar. Symbols are illustrative.",
            17,
        )
    ]
    return svg(940, 360, body, "DataFrame rows and cosine similarity score indices")


def main():
    imagemagick = which("magick") or which("convert")
    if imagemagick is None:
        raise SystemExit(
            "Install ImageMagick (magick or convert) to render the trace GIF."
        )
    IMAGES.mkdir(exist_ok=True)
    (IMAGES / "data-shapes.svg").write_text(data_shapes(), encoding="utf-8")
    with TemporaryDirectory() as tmp:
        args = [imagemagick]
        for index in range(len(STEPS)):
            frame = Path(tmp) / f"frame-{index}.svg"
            frame.write_text(trace_frame(index), encoding="utf-8")
            args += ["-delay", "360" if index == len(STEPS) - 1 else "270", str(frame)]
        # Play once; the README's numbered trace is also available without motion.
        run([*args, "-loop", "1", str(IMAGES / "function-trace.gif")], check=True)


if __name__ == "__main__":
    main()
