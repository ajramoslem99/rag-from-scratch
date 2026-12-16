# RAG examples: from article search to codebase Q&A

Start with a pipeline that ranks article passages by hand, then try an agent that searches Python source code before answering. Each example is a separate script with its own inputs and walkthrough.

## Choose an example

| Example                                             | Input and output                                           | Retrieval                                                                            | Guide                                                   |
| --------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------ | ------------------------------------------------------- |
| [Basic RAG](src/rag_from_sratch/basic-rag.py)       | Bundled LLaMA article CSV → one answer to a fixed question | OpenAI embeddings, pandas, and explicit cosine ranking; top 3 chunks                 | [System diagrams and data shapes](docs/basic-rag.md)    |
| [Semantic RAG](src/rag_from_sratch/semantic-rag.py) | Python source directory → interactive codebase Q&A         | Local CPU embeddings, Chroma, and a LangChain search tool; up to 4 chunks per search | [Agent flow and execution replay](docs/semantic-rag.md) |

Both examples use `gpt-4o-mini` for answers. The key difference is **who decides when to retrieve**: Basic RAG always retrieves as part of a fixed sequence, while Semantic RAG gives the chat model a search tool and instructs it to use that tool before answering.

## Quick start

From the directory containing `pyproject.toml`, use Python 3.13 or newer (below 4.0) and install the dependencies:

```sh
poetry install
```

Set `OPENAI_API_KEY` in your shell or in an untracked `.env` file. Both scripts call `load_dotenv()`; never commit the key. PyTorch is locked to the CPU-only distribution, so the semantic example doesn't require CUDA or an NVIDIA GPU.

### Run Basic RAG

```sh
poetry run python src/rag_from_sratch/basic-rag.py
```

The script reads `llama-article.csv` beside the script and prints an answer to “How many parameters does the LLaMA2 model have?” It sends the chunks and question to OpenAI for embedding, then sends the selected text and question for generation.

### Run Semantic RAG

```sh
poetry run python src/rag_from_sratch/semantic-rag.py
```

This indexes the bundled [DeskQueue](deskqueue/README.md) project. Try **“Where are ticket status transitions enforced?”** Type `exit` or `quit`, or press Enter on an empty line, to leave. To index a different directory, pass `--repo`:

```sh
poetry run python src/rag_from_sratch/semantic-rag.py --repo ./deskqueue
```

The first run may download `all-MiniLM-L6-v2` from Hugging Face. Embedding and retrieval run locally, but questions and retrieved code snippets can be sent to OpenAI for generation. Only index code you're allowed to share. See the [semantic guide](docs/semantic-rag.md) for the current scan and output behavior.

## Repository map

| Path                                                              | Role                                                                    |
| ----------------------------------------------------------------- | ----------------------------------------------------------------------- |
| [`src/rag_from_sratch/`](src/rag_from_sratch/)                    | Runnable examples and the bundled article corpus                        |
| [`deskqueue/`](deskqueue/)                                        | Independent SQLite help desk app and an example corpus for codebase Q&A |
| [`docs/`](docs/)                                                  | Example walkthroughs, diagrams, and execution replays                   |
| [`pyproject.toml`](pyproject.toml) · [`poetry.lock`](poetry.lock) | Shared Poetry environment, including CPU-only PyTorch                   |

When adding another example, give it its own entry point and guide, then add a row to the example table with its inputs, output, and retrieval approach.
