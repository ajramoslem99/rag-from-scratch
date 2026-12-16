# RAG examples: from article search to codebase Q&A

Each example lives in its own folder with its own script and README. Both use the same Poetry environment at the repository root.

| Example                                | What it does                                                | Retrieval                                                                                |
| -------------------------------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| [Basic RAG](basic-rag/README.md)       | Answers a fixed question using a bundled LLaMA article CSV. | OpenAI embeddings, pandas, and explicit cosine ranking; top three chunks.                |
| [Semantic RAG](semantic-rag/README.md) | Answers interactive questions about a Python codebase.      | Local CPU embeddings, Chroma, and a LangChain search tool; up to four chunks per search. |

Both examples use `gpt-4o-mini` for answers. Basic RAG always retrieves in a fixed sequence. Semantic RAG gives the model a search tool and instructs it to use the tool before answering.

## Quick start

From the repository root (the directory containing `pyproject.toml`), use Python 3.13 or newer, below 4.0:

```sh
poetry install
```

Set `OPENAI_API_KEY` in your shell or in an untracked `.env` file. Never commit the key. PyTorch is locked to the CPU-only distribution; neither example requires a GPU.

**Basic RAG** reads the CSV beside its script and prints one answer:

```sh
poetry run python basic-rag/basic-rag.py
```

**Semantic RAG** indexes the bundled [DeskQueue](deskqueue/README.md) project by default. Try asking “Where are ticket status transitions enforced?” Type `exit` or `quit` to leave:

```sh
poetry run python semantic-rag/semantic-rag.py
```

To target another Python project, pass `--repo /path/to/project`. The first run may download `all-MiniLM-L6-v2` from Hugging Face. Semantic RAG embeds code locally, but questions and retrieved snippets may be sent to OpenAI for generation. Basic RAG also sends text to OpenAI for embedding. Only use data you're allowed to share.

## Repository map

| Folder                           | Role                                                                           |
| -------------------------------- | ------------------------------------------------------------------------------ |
| [`basic-rag/`](basic-rag/)       | Article pipeline, CSV, and walkthrough with system diagrams and data shapes.   |
| [`semantic-rag/`](semantic-rag/) | Codebase Q&A agent and guide to indexing, retrieval, and the execution replay. |
| [`deskqueue/`](deskqueue/)       | Standalone SQLite help desk app used as an example corpus.                     |
| [`docs/`](docs/)                 | Shared diagrams, animations, and replay assets.                                |

To add another example, create a sibling folder with its script and README, then add it to the table above. Shared dependencies stay in `pyproject.toml` and `poetry.lock`.
