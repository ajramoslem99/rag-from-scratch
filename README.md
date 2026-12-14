# RAG from scratch: from article to answer

This project answers a question using passages retrieved from a local article collection. It runs the full **retrieval-augmented generation (RAG)** loop: split the articles, embed and rank the passages, then give the three best matches to a chat model as context.

[🗺️ System architecture](#system-architecture) · [▶️ Run locally](#run-locally) · [🔍 Function trace](#function-trace) · [📐 Data and ranking](#data-and-ranking) · [💬 Prompt and response](#prompt-and-response)

## System architecture

![System diagram with local Python and OpenAI lanes: article chunks and the query go to the embedding endpoint; local code scores and ranks the vectors; system and user messages go to the chat endpoint; the answer returns to the terminal.](docs/images/system-map.svg)

| Phase                   | What runs locally                                                                                          | What goes to OpenAI                                                                                                                      |
| ----------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 🟦 **Preprocess**       | Read 14 articles, cut 174 chunks, store text and embedding vectors in a pandas DataFrame.                  | Each chunk goes to `text-embedding-3-small` in its own request.                                                                          |
| 🟩 **Retrieve**         | Score the query against every passage with scikit-learn, then take the top three row positions with NumPy. | The question goes to the same embedding model as the passages.                                                                           |
| 🟪 **Augment + answer** | Join the selected text, add context tags and instructions, then print the returned answer.                 | `gpt-4o-mini` receives the system message and a user message containing the retrieved text and question. It doesn't receive the vectors. |

Everything runs in one Python process; there is no external vector database, web server, or persistent embedding cache. LangChain and LangGraph are declared dependencies but aren't used by this script.

<details>
<summary>Original course reference image</summary>

![Course reference diagram showing preprocessing, retrieval, and augmentation.](docs/images/rag-pipeline.png)

</details>

## Run locally

Use Python 3.13 or newer (below 4.0), Poetry, and an OpenAI API key. From the directory containing `pyproject.toml`:

```sh
poetry install
```

Set `OPENAI_API_KEY` in your shell or create a local `.env` containing `OPENAI_API_KEY=your_key_here`. Never commit the key. Run:

```sh
poetry run python -m rag_from_sratch.main
```

The package is spelled `rag_from_sratch`. The script finds the CSV beside [`main.py`](src/rag_from_sratch/main.py), shows embedding progress, and prints the generated answer. The question is hard-coded as **“How many parameters does the LLaMA2 model have?”**

> **Network and cost:** With the bundled CSV, a successful run makes 175 embedding calls and one chat completion call, excluding retries. It re-embeds the corpus on every run. Only use source text you're comfortable sending to OpenAI.

## Function trace

![Ten-frame walkthrough highlighting the active value from CSV field selection and chunking through vector scoring, top-three retrieval, prompt formatting, and answer extraction.](docs/images/function-trace.gif)

**Legend:** 🟦 preprocessing · 🟩 retrieval · 🟪 augmentation and generation · 🟨 the value to follow. The walkthrough below also works without animation.

### 1. Read and split the article text

![Chunking illustration: select the second field of each row, content, then slice ABCDEFGHIJ into ABCD, EFGH, and IJ with four-character windows. Each result becomes a separate DataFrame row.](docs/images/chunk-windows.svg)

| Code                                       | What happens                                                                                                                                  |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `load_dotenv()` → `OpenAI()`               | Load local environment settings and initialize one API client.                                                                                |
| `Path(__file__).resolve().with_name(...)`  | Find `llama-article.csv` next to the script.                                                                                                  |
| `csv.reader(file)` → `row[1]`              | Skip CSV row zero (the header), then take field index 1 (`content`) from each record. Titles, URLs, and source fields aren't carried forward. |
| `split_into_chunk(text, 1024)`             | Slice each article at offsets 0, 1024, 2048, and so on. Windows don't overlap and can cut through words.                                      |
| `chunks.extend(...)` → `pd.DataFrame(...)` | Add each returned string individually, then create a one-column DataFrame. Using `append()` here would instead nest a list per article.       |

The `4` in the illustration is just for readability. The script counts **characters**, not tokens. The first real article is 8,438 characters long: eight full 1,024-character chunks plus one 246-character chunk.

### 2. Embed each passage and the question

1. `get_embeddings(text)` replaces each newline with a **space** before sending the text. The original text in `df["chunk"]` stays unchanged.
2. `client.embeddings.create(input=[text], model=embedding_model)` sends one string. `response.data[0].embedding` extracts its vector. The script uses the default 1,536 dimensions from `text-embedding-3-small`.
3. `tqdm(df.iterrows())` tracks the passage loop. Embeddings are collected in row order and stored in the `embedding` column, so `df` holds the text and matching vector side by side.
4. `get_embeddings(QUESTION)` runs the same helper on the question so the vectors are comparable.

## Data and ranking

![DataFrame showing a text chunk and one embedding vector per row, next to the cosine score array with the first row and first score highlighted.](docs/images/data-shapes.svg)

| Value                      | Shape with the bundled CSV | What it holds                                             |
| -------------------------- | -------------------------: | --------------------------------------------------------- |
| `chunks`                   |                174 strings | A flat list of article slices                             |
| `df` before embedding      |                 `(174, 1)` | `chunk` text only                                         |
| `df` after embedding       |                 `(174, 2)` | `chunk` and `embedding`; each embedding occupies one cell |
| `[question_embedding]`     |                `(1, 1536)` | One query vector wrapped as a single sample               |
| `df["embedding"].tolist()` |              `(174, 1536)` | One embedding vector per passage                          |
| `cosine_similarities`      |                 `(1, 174)` | One score per passage, still in DataFrame row order       |
| `indices`                  |                     `(3,)` | Row positions ordered by highest score first              |

### 3. Score, rank, and look up the original text

![Retrieval diagram: a 1-by-1536 query and 174-by-1536 passage matrix produce 174 scores; sorting gives course example positions 114, 75, and 89, which select the original DataFrame text in that order.](docs/images/retrieval-map.svg)

`cosine_similarity([question_embedding], df["embedding"].tolist())` compares the direction of the query vector with each passage vector. The result at `cosine_similarities[0, i]` belongs to `df.iloc[i]`. A higher score means the vectors point in more similar directions; it isn't a probability or a guarantee that the passage answers the question.

The ranking expression operates on **positions**, not text:

```python
indices = np.argsort(cosine_similarities[0])[::-1][:number_of_chunks_to_retrieve]
```

`np.argsort(...)` returns positions from lowest to highest score, `[::-1]` reverses that order, and the final slice keeps three. The course's saved score array ranks rows **`[114  75  89]`**. Those are example results, not hard-coded indices. Changing the question, newline handling, or corpus can change the order.

To inspect the rank and score of the selected text, temporarily add this after `indices` is computed:

```python
ranked = df.iloc[indices][["chunk"]].copy()
ranked["chunk"] = ranked["chunk"].str.replace(r"\s+", " ", regex=True).str.slice(0, 72)
ranked.insert(0, "cosine", cosine_similarities[0, indices])
print(ranked.to_string())
```

## Prompt and response

### 4. Build two messages and ask the chat model

![Prompt anatomy: a system message instructs the assistant to answer AI questions; a user message contains ranked passages between context tags and the original question; the chat endpoint returns answer text.](docs/images/prompt-map.svg)

| Code                                            | What happens                                                                                                                                           |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `df.chunk[indices]`                             | Select the original passage text in ranked order. The DataFrame uses the default row index, so its labels match the positions from NumPy.              |
| `"".join(...)` → `prompt.format(...)`           | Join the passages without adding a separator. Insert that text between `<START_OF_CONTEXT>` and `<END_OF_CONTEXT>`, then insert the original question. |
| `client.chat.completions.create(...)`           | Send a system message with behavioral instructions and a user message with context and question to `gpt-4o-mini` at `temperature=0.0`.                 |
| `res.choices[0].message.content` → `print(...)` | Extract and print the first response's message text. The generation block reports exceptions in the terminal.                                          |

The context tags mark where the retrieved text begins and ends; they don't validate the answer. The script doesn't preserve source metadata or produce citations. Good next steps are to retain article titles and URLs, separate each passage explicitly in the prompt, and cache passage embeddings so the corpus isn't re-embedded for every question.

## Repository map

| Path                                                                             | Role                                                              |
| -------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| [`src/rag_from_sratch/main.py`](src/rag_from_sratch/main.py)                     | Complete ingestion, retrieval, and answer pipeline                |
| [`src/rag_from_sratch/llama-article.csv`](src/rag_from_sratch/llama-article.csv) | Bundled article corpus                                            |
| [`pyproject.toml`](pyproject.toml) · [`poetry.lock`](poetry.lock)                | Dependencies and supported Python versions                        |
| [`docs/images/`](docs/images/)                                                   | Original reference, rendered SVG diagrams, and function-trace GIF |
| [`docs/render_diagrams.py`](docs/render_diagrams.py)                             | Source for generated diagrams and animation                       |

To regenerate the visuals, run `python3 docs/render_diagrams.py` with ImageMagick (`magick` or `convert`) and DejaVu fonts installed. Diagram rendering doesn't make API calls.
