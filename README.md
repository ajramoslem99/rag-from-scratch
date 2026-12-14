# RAG from scratch: follow one chunk from CSV to score

This Python walkthrough turns articles into searchable vectors using `csv`, pandas, the OpenAI SDK, and scikit-learn. Follow one piece of text from the `content` field to a row in a DataFrame, then see how the question is compared with that row.

**Current stopping point: similarity scores.** The script computes a score for every chunk. It does not yet select the top results, build a prompt, or generate an answer.

[🗺️ Pipeline](#pipeline) · [▶️ Run locally](#run-locally) · [🔍 Function trace](#function-trace) · [📐 Data shapes](#data-shapes) · [🧭 What's next](#whats-next)

## Pipeline

![Reference: a RAG pipeline with preprocessing, retrieval, and augmentation](docs/images/rag-pipeline.png)

The reference image describes the full pipeline. The diagram below maps it to this repository: **solid arrows are implemented; dashed arrows are planned.**

```mermaid
flowchart TD
    subgraph P[1 · Preprocessing]
        CSV["llama-article.csv"] --> Parse["csv.DictReader → row content"]
        Parse --> Split["split_into_chunk → fixed character windows"]
        Split --> DF["pandas DataFrame → one chunk per row"]
        DF --> E["get_embeddings → OpenAI embedding API"]
        E --> Matrix["DataFrame with an embedding column"]
    end
    subgraph R[2 · Retrieval]
        Q["Question string"] --> QE["get_embeddings → same OpenAI model"]
        QE --> Scores["scikit-learn cosine_similarity"]
        Scores -.-> Rank["Planned: rank scores and select top 3"]
    end
    Matrix --> Scores
    subgraph A[3 · Augmentation and generation]
        Context["Planned: format selected chunks as tagged context"]
        Context -.-> Prompt["Planned: instructions + context + question"]
        Prompt -.-> Answer["Planned: model generates an answer"]
    end
    Rank -.-> Context
    Q -.-> Prompt
```

| Stage            | What the reference shows                                         | What `main.py` does today                                                                                                  |
| ---------------- | ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 🟦 Preprocessing | Split text, generate embeddings, create a vector-store DataFrame | Reads 14 article records from the bundled CSV, splits them into 174 chunks, and holds text and vectors in memory.          |
| 🟩 Retrieval     | Embed a query, score and select relevant chunks                  | Embeds the question and computes cosine similarities. The scores stay in DataFrame row order; no sorting or filtering yet. |
| 🟪 Augmentation  | Format a prompt with context tags and generate a response        | Not implemented. `model = "gpt-4o-mini"` is declared but never called.                                                     |

## Run locally

Use Python 3.13 or newer (below 4.0), Poetry, and an OpenAI API key. From the directory that contains `pyproject.toml`:

```sh
poetry install
```

Create a local `.env` file with `OPENAI_API_KEY=your_key_here`, or set `OPENAI_API_KEY` in your shell. Never commit the key. Then run:

```sh
poetry run python -m rag_from_sratch.main
```

`rag_from_sratch` is the package spelling used by the repository. The CSV path is resolved relative to `main.py`, not to your current working directory. The script reads the bundled corpus and sends passages and the question to OpenAI, so it requires network access and can incur charges. It makes one SDK embedding call per chunk plus one for the question (**175 calls** on the included CSV, excluding any retries). There is no cache; rerunning the script re-embeds the corpus. You'll see a `tqdm` progress bar, but the current script doesn't print the final score array.

## Function trace

![Eight-step trace highlighting the value passed into each stage, from environment setup through similarity scoring to the planned answer stage](docs/images/function-trace.gif)

**Legend:** 🟦 preprocessing · 🟩 retrieval · 🟪 planned augmentation · 🟨 value being processed. The numbered trace below gives the same information without animation.

### 1. Load settings and prepare the input

| Call                                                                        | Input → output                                                                                                         |
| --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `load_dotenv()` → `OpenAI()`                                                | Loads local environment settings and creates one client. Client setup doesn't generate embeddings.                     |
| `Path(__file__).resolve().with_name(...)`                                   | The path to `main.py` → the absolute path to its sibling `llama-article.csv`.                                          |
| `csv_path.open(..., encoding="utf-8", newline="")` → `csv.DictReader(file)` | CSV file → an iterator of dictionaries keyed by `title`, `content`, `url`, and `source`. The header is not a data row. |
| `row["content"]`                                                            | One row dictionary → one article string. Titles, URLs, and sources aren't carried into the DataFrame.                  |

### 2. `split_into_chunk(text, chunk_size=1024)`

`range(0, len(text), chunk_size)` gives each start offset. The slice `text[i : i + chunk_size]` excludes the end offset, and the function appends that **single string** to its local list. The default is 1,024 **characters**, not tokens, with no overlap or word-boundary handling. The last slice can be shorter. For example:

```text
split_into_chunk("ABCDEFGHIJ", chunk_size=4)
┌────────┬────────┬────────┐
│ [0:4]  │ [4:8]  │ [8:12] │
│ "ABCD" │ "EFGH" │ "IJ"   │
└────────┴────────┴────────┘
```

The first real article is 8,438 characters long: eight full chunks plus one 246-character chunk. Some chunks start mid-word because the slicing uses fixed offsets.

### 3. Collect strings and build the DataFrame

`chunks.extend(split_into_chunk(row["content"]))` adds the function's results individually to the shared list. `pd.DataFrame(chunks, columns=["chunk"])` turns that flat list into one column:

```text
append([...]) → [["A", "B"], ["C"]]  ✗ nested rows of unequal width
extend([...]) → ["A", "B", "C"]      ✓ one text chunk per row
```

### 4. `get_embeddings(text)` for passages and the question

1. `text.replace("\n", "")` removes newline characters from the API input. It doesn't modify the original strings stored in `df["chunk"]`.
2. `client.embeddings.create(input=[text], model=embedding_model)` sends a list containing one string to `text-embedding-3-small`.
3. `response.data[0].embedding` extracts the vector for that first (and only) input. The model's default embedding length is 1,536; the script doesn't override it.
4. `tqdm(df["chunk"])` reports progress as each passage is embedded. The loop preserves order, so assigning `df["embedding"] = embeddings` keeps each vector beside its original text.
5. `get_embeddings(QUESTION)` runs the same helper on the question, putting the query and passages in the same embedding space.

### 5. `cosine_similarity([question_embedding], df["embedding"].tolist())`

scikit-learn expects two-dimensional inputs: **rows are samples**, **columns are vector dimensions**. The brackets around the question vector make it one sample; `.tolist()` already gives a list of passage vectors and does not need extra brackets.

```text
Query batch                    Passage batch                 Result
┌──────────────────┐           ┌──────────────────┐          ┌──────────────────────────┐
│ [q₀, q₁, …]      │     vs    │ [v₀₀, v₀₁, …]   │    →     │ [score₀, score₁, …]      │
└──────────────────┘           │ [v₁₀, v₁₁, …]   │          └──────────────────────────┘
   (1, 1536)                   │ …                │                (1, 174)
                               └──────────────────┘
                                  (174, 1536)
```

Each score is the dot product of the query and passage divided by the product of their lengths. For a toy example, `[1, 0]` scores `1.0` against `[1, 0]`, about `0.707` against `[1, 1]`, and `0.0` against `[0, 1]`. Those are example scores, not measured results for the bundled question. A higher cosine score means the vectors point in more similar directions; it isn't a probability or a guarantee that the passage answers the question.

## Data shapes

![DataFrame and cosine score array side by side, with row zero highlighted as the source of score zero](docs/images/data-shapes.svg)

| Value                           | Shape for the included CSV | Contents                                         |
| ------------------------------- | -------------------------: | ------------------------------------------------ |
| `chunks`                        |                174 strings | Flat list of source text slices                  |
| `df` after construction         |                 `(174, 1)` | `chunk`                                          |
| `df` after embedding assignment |                 `(174, 2)` | `chunk`, `embedding`; each embedding is one cell |
| `question_embedding`            |               1,536 floats | Query vector, not a DataFrame row                |
| `df["embedding"].tolist()`      |              `(174, 1536)` | Nested list with one vector per row              |
| `cosine_similarities`           |                 `(1, 174)` | One score per chunk, in the same row order       |

An abridged view of the actual text rows (vector contents shown symbolically):

| Index | `chunk` preview                                                       | `embedding`   |
| ----: | --------------------------------------------------------------------- | ------------- |
| **0** | `LLM Variants and Meta's Open Source Before shedding light…`          | `[a₀, a₁, …]` |
|     1 | `ational code model;Codel Llama - Python specialized for Python…`     | `[b₀, b₁, …]` |
|     2 | `erm "multimodal" refers to their ability to process multiple modes…` | `[c₀, c₁, …]` |

Read `cosine_similarities[0, i]` for the score of `df.iloc[i]`. In particular, `[0, 0]` points to the **first** row, not the highest-scoring row. To inspect the results, temporarily add this after the similarity call:

```python
preview = df.assign(
    characters=df["chunk"].str.len(),
    dimensions=df["embedding"].map(len),
    cosine=cosine_similarities[0],
)
preview["chunk"] = (
    preview["chunk"].str.replace(r"\s+", " ", regex=True).str.slice(0, 64) + "…"
)
print(preview[["chunk", "characters", "dimensions", "cosine"]].head().to_string())
```

## What's next

1. **Rank:** sort the score array high to low, keep the indices of the top `number_of_chunks_to_retrieve` scores, then select those rows from `df`. The script defines this value as `3` but doesn't use it yet.
2. **Augment:** format the selected text as context (for example, inside clearly delimited context blocks) and send it alongside the original question and instructions. Preserve titles and URLs during ingestion if you want to cite your sources later.
3. **Generate:** call a chat model with that prompt, and return the answer along with the retrieved passages or citations. This is the stage where the declared chat model would come into play.

## Repository map

| Path                                                                             | Role                                                                                                                                 |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| [`src/rag_from_sratch/main.py`](src/rag_from_sratch/main.py)                     | Chunking, embedding, and scoring implementation                                                                                      |
| [`src/rag_from_sratch/llama-article.csv`](src/rag_from_sratch/llama-article.csv) | Bundled document corpus                                                                                                              |
| [`pyproject.toml`](pyproject.toml) · [`poetry.lock`](poetry.lock)                | Python requirement and dependency configuration                                                                                      |
| [`docs/images/`](docs/images/)                                                   | Reference image, animation, and static data diagram                                                                                  |
| [`docs/render_diagrams.py`](docs/render_diagrams.py)                             | Regenerates the animation and static diagram; requires Python, ImageMagick, and DejaVu fonts. Run `python3 docs/render_diagrams.py`. |

The project declares LangChain and LangGraph dependencies, but neither library is used by the current script.
