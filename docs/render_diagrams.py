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
        f"<title>{escape(title)}</title>"
        f"{rect(0, 0, width, height, PAPER, radius=0)}"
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
        "csv.reader(file) → row[1]",
        ["row[1]  →  content", "title, content, url, source"],
        ["One article string", "First article: 8,438 chars"],
        "Skip the header, then take the second field of each article row.",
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
        ["input=[cleaned_chunk]", "Replace each newline with a space"],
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
        "Score position i identifies the chunk at DataFrame row i.",
    ),
    (
        1,
        "np.argsort(scores[0])[::-1][:3]",
        ["scores[0]", "174 cosine scores in row order"],
        ["[114, 75, 89]", "Example from the course"],
        "Sort positions by score, reverse to highest first, keep three.",
    ),
    (
        2,
        "prompt.format(joined_chunks, QUESTION)",
        ["df.chunk[indices]", "Three passages in ranked order"],
        ["System + user messages", "Context tags + original question"],
        "Join selected text and insert it between the context tags.",
    ),
    (
        2,
        "client.chat.completions.create(...)",
        ["messages=[system, user]", "gpt-4o-mini · temperature 0.0"],
        ["choices[0].message.content", "Answer printed in the terminal"],
        "The chat model receives retrieved text, not the embedding vectors.",
    ),
]


def trace_frame(index):
    stage, operation, inputs, outputs, caption = STEPS[index]
    body = [
        text(28, 42, "Follow the data", 30, bold=True),
        text(830, 40, f"{index + 1:02d} / {len(STEPS):02d}", 18, mono=True),
    ]
    for n, (name, color) in enumerate(
        zip(("Preprocess", "Retrieve", "Augment + answer"), (BLUE, GREEN, LILAC))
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
    step_width = 884 // len(STEPS)
    for n in range(len(STEPS)):
        body.append(
            rect(
                28 + n * step_width,
                374,
                step_width - 8,
                6,
                INK if n == index else BLUE,
                radius=3,
            )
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


def arrow(x1, y1, x2, y2):
    if y1 == y2:
        base = x2 - (8 if x2 > x1 else -8)
        corners = f"{base},{y2 - 4} {base},{y2 + 4}"
    else:
        base = y2 - (8 if y2 > y1 else -8)
        corners = f"{x2 - 4},{base} {x2 + 4},{base}"
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{INK}" stroke-width="2"/>'
        f'<polygon points="{x2},{y2} {corners}" fill="{INK}"/>'
    )


def heading(title, subtitle):
    return [text(28, 43, title, 31, bold=True), text(28, 75, subtitle, 18)]


def panel(x, y, width, color, title, lines):
    body = [
        rect(x, y, width, 46 + len(lines) * 24, color, LINE),
        text(x + 14, y + 28, title, 19, bold=True),
    ]
    body += [text(x + 14, y + 53 + i * 24, line, 16) for i, line in enumerate(lines)]
    return body


def system_map():
    body = heading(
        "Where the pipeline runs",
        "Python owns the data flow. OpenAI handles embeddings and answer generation.",
    )
    body += [
        rect(28, 101, 437, 38, INK),
        text(43, 126, "Local Python process", 19, fill="#FFFFFF", bold=True),
        rect(663, 101, 249, 38, INK),
        text(678, 126, "OpenAI API", 19, fill="#FFFFFF", bold=True),
    ]
    stages = [
        (
            154,
            BLUE,
            "1 · Ingest + embed passages",
            [
                "CSV → content → 174 text chunks",
                "pandas stores text and returned vectors",
            ],
            "Embedding endpoint",
            ["text-embedding-3-small", "One vector per request"],
            "Chunk text × 174",
            "Passage vectors",
        ),
        (
            278,
            GREEN,
            "2 · Embed query + retrieve",
            [
                "scikit-learn scores 174 passages",
                "NumPy keeps the 3 highest-scoring positions",
            ],
            "Embedding endpoint",
            ["Same model as the chunks", "One query vector"],
            "Question text",
            "Query vector",
        ),
        (
            402,
            LILAC,
            "3 · Build context + answer",
            [
                "Join selected passages and wrap in tags",
                "Read response content and print it",
            ],
            "Chat endpoint",
            ["gpt-4o-mini", "Temperature: 0.0"],
            "System + user messages",
            "Generated answer",
        ),
    ]
    for y, color, title, lines, remote, remote_lines, request, response in stages:
        body += panel(28, y, 437, color, title, lines)
        body += panel(663, y, 249, color, remote, remote_lines)
        body += [
            text(479, y + 26, request, 14),
            arrow(475, y + 37, 653, y + 37),
            text(479, y + 65, response, 14),
            arrow(653, y + 76, 475, y + 76),
        ]
    body += [
        arrow(246, 251, 246, 272),
        arrow(246, 375, 246, 396),
        text(
            28,
            537,
            "In memory only: no vector database, embedding cache, or web server.",
            17,
        ),
    ]
    return svg(
        940,
        560,
        body,
        "System architecture: local pipeline and remote OpenAI endpoints",
    )


def chunk_windows():
    body = heading(
        "Anatomy of a text chunk",
        "The second CSV field becomes an article string before any slicing happens.",
    )
    for i, field in enumerate(
        ("row[0] · title", "row[1] · content", "row[2] · url", "row[3] · source")
    ):
        x = 28 + i * 224
        body += [
            rect(x, 98, 212, 41, AMBER if i == 1 else "#FFFFFF", LINE),
            text(x + 12, 124, field, 17, mono=True),
        ]
    body += [
        arrow(352, 143, 352, 164),
        text(
            28, 186, 'Small example: split_into_chunk("ABCDEFGHIJ", 4)', 19, bold=True
        ),
        rect(28, 200, 884, 141, "#FFFFFF", LINE),
    ]
    for i, (letters, color, span, output) in enumerate(
        (
            ("A  B  C  D", BLUE, "text[0:4]", '"ABCD"'),
            ("E  F  G  H", AMBER, "text[4:8]", '"EFGH"'),
            ("I  J", BLUE, "text[8:12]", '"IJ"'),
        )
    ):
        x = 48 + i * 282
        body += [
            rect(x, 217, 264, 38, color),
            text(x + 12, 243, letters, 22, mono=True),
            text(x + 12, 283, span, 18, mono=True),
            text(x + 12, 317, output, 19, mono=True, bold=True),
        ]
    body += [
        text(
            28,
            374,
            "extend() adds each result separately → one string per DataFrame row",
            18,
            bold=True,
        ),
        text(
            28,
            404,
            "Real corpus: 1,024 characters per window; the last window can be shorter.",
            17,
        ),
    ]
    return svg(
        940,
        426,
        body,
        "CSV content selection, non-overlapping character windows, and flat chunk output",
    )


def retrieval_map():
    body = heading(
        "Compare vectors, then recover text",
        "The query is one sample; the passages are 174 samples in matching row order.",
    )
    body += panel(
        28,
        101,
        262,
        GREEN,
        "Query · (1 × 1536)",
        ["[question_embedding]", "One vector for the question"],
    )
    body += panel(
        321,
        101,
        281,
        BLUE,
        "Passages · (174 × 1536)",
        ['df["embedding"].tolist()', "One vector per DataFrame row"],
    )
    body += panel(
        633,
        101,
        279,
        GREEN,
        "Scores · (1 × 174)",
        ["cosine_similarities[0]", "One scalar per chunk"],
    )
    body += [
        arrow(159, 201, 159, 222),
        arrow(462, 201, 462, 222),
        arrow(773, 225, 773, 202),
        rect(28, 230, 884, 54, INK),
        text(
            48,
            264,
            "cosine_similarity(query batch, passage batch) → score array",
            20,
            mono=True,
            fill="#FFFFFF",
        ),
        text(28, 322, "Rank the positions, not the passage text", 21, bold=True),
    ]
    body += panel(
        28,
        342,
        419,
        GREEN,
        "Sort scores · NumPy",
        ["np.argsort(scores[0])[::-1][:3]", "Course example → [114, 75, 89]"],
    )
    body += [arrow(452, 389, 487, 389)]
    body += panel(
        493,
        342,
        419,
        AMBER,
        "Look up text · pandas",
        ["df.chunk[indices]", "Rows 114, 75, 89 in ranked order"],
    )
    body += [
        text(
            28,
            466,
            "The indices above are from the lesson’s saved scores, not a fixed output.",
            17,
        )
    ]
    return svg(
        940,
        488,
        body,
        "Cosine similarity matrix shapes and top-three DataFrame row lookup",
    )


def prompt_map():
    body = heading(
        "What the chat model receives",
        "Two messages carry instructions, retrieved source text, and the original question.",
    )
    body += panel(
        28,
        101,
        345,
        LILAC,
        "Message 1 · system",
        ["Act as an assistant using chunks.", "Only answer AI-related questions."],
    )
    body += [
        rect(396, 101, 516, 238, LILAC, LINE),
        text(413, 129, "Message 2 · user", 20, bold=True),
        text(413, 160, "Answer accurately and concisely from context.", 17),
        rect(413, 175, 482, 100, "#FFFFFF", LINE),
        text(426, 199, "<START_OF_CONTEXT>", 16, mono=True),
        rect(422, 206, 459, 29, AMBER, radius=4),
        text(426, 225, '"".join(df.chunk[indices])', 16, mono=True),
        text(426, 258, "<END_OF_CONTEXT>", 16, mono=True),
        text(413, 301, "How many parameters does the LLaMA2 model have?", 16),
        text(413, 323, "Answer:", 16, mono=True),
        arrow(200, 201, 200, 361),
        arrow(654, 343, 654, 361),
        rect(28, 368, 884, 67, INK),
        text(
            47,
            395,
            "gpt-4o-mini → choices[0].message.content",
            20,
            mono=True,
            fill="#FFFFFF",
        ),
        text(
            47,
            419,
            "The script prints the answer; it does not print citations.",
            16,
            fill="#FFFFFF",
        ),
    ]
    return svg(
        940,
        457,
        body,
        "System and user messages, tagged retrieved context, and generated answer",
    )


def main():
    imagemagick = which("magick") or which("convert")
    if imagemagick is None:
        raise SystemExit(
            "Install ImageMagick (magick or convert) to render the trace GIF."
        )
    IMAGES.mkdir(exist_ok=True)
    for name, render in {
        "system-map": system_map,
        "chunk-windows": chunk_windows,
        "data-shapes": data_shapes,
        "retrieval-map": retrieval_map,
        "prompt-map": prompt_map,
    }.items():
        (IMAGES / f"{name}.svg").write_text(render(), encoding="utf-8")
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
