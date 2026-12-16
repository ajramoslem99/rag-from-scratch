# Semantic RAG: ask questions about a Python codebase

[Back to the example index](../README.md) · [View the script](semantic-rag.py)

`semantic-rag.py` builds a local search index of Python source, then gives a LangChain agent a `search_codebase` tool. Use it to ask where a behavior lives or how a request moves through code. It doesn't edit files, run the target application, or query its database.

## Run the example

Set up Poetry and `OPENAI_API_KEY` as described in the [quick start](../README.md#quick-start). From the project directory:

```sh
poetry run python semantic-rag/semantic-rag.py --repo ./deskqueue
```

Without `--repo`, the script resolves the bundled [`deskqueue/`](../deskqueue/README.md) relative to its own location. It prints the number of loaded files and chunks before preparing the index. Try asking:

- Where does the CLI hand a status update off to the service layer?
- What happens if writing a ticket's history entry fails?
- How does ticket search combine priority and text filters?

Type `exit` or `quit`, or submit a blank line, to stop.

## System flow

![Semantic RAG execution replay showing Python file loading, chunking, local vector indexing, tool calls, and a streamed answer.](../docs/images/semantic-rag-replay.gif)

The [interactive HTML replay](../docs/semantic-rag-replay.html) can be opened in a browser. It shows an illustrative run against a different sample corpus, with scripted chat and diagnostic search settings. Its example files, counts, distances, and result limit are not the defaults of the DeskQueue run.

### 1. Index the code once at startup

| Code                         | Input → output                                                                                                                                                                       | Where it runs                                                |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------ |
| `load_codebase(repo_path)`   | Recursively reads `*.py` files into `Document` objects, with the file text in `page_content` and its path in `metadata["source"]`.                                                   | Local filesystem                                             |
| `chunk_code(docs)`           | Uses Python-aware recursive separators with a 256-character chunk size and 32-character overlap setting. Chunks retain the source metadata; this is text splitting, not AST parsing. | Local process                                                |
| `build_vector_store(chunks)` | Encodes the chunks with `all-MiniLM-L6-v2` and adds them to a Chroma collection. No persistence directory is configured, so the index is rebuilt each launch.                        | Local CPU and Chroma; the first run may download model files |

### 2. Retrieve code and answer a question

| Step                | What happens                                                                                                                                                                                                           |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Build the tool      | `build_agent(vector_store)` wraps a Chroma retriever as `search_codebase` with `k=4` and passes it to `create_agent`.                                                                                                  |
| Ask the model       | Each question starts a new stream with one user message. The system prompt tells `gpt-4o-mini` to search before answering and name relevant files and functions. This is a prompt instruction, not a forced tool call. |
| Search locally      | If the model requests the tool, the retriever embeds the search query locally and returns up to four relevant chunks for that search.                                                                                  |
| Answer with context | The tool result goes back to the model as context. The loop prints the final message in each streamed state snapshot when that message has no tool calls, so intermediate content or repeated output can appear.       |

## Scope and data sharing

- `--repo` scans `*.py` recursively without checking `.gitignore` or excluding virtual environments. Use a directory containing only the source you want to index. Non-Python files such as the SQLite database and README are not indexed.
- Local embeddings do **not** make the whole pipeline offline. The chat request goes to OpenAI and may include code returned by the retriever.
- Storing a source path as metadata does not guarantee citations. The tool uses default document formatting; the prompt asks for file and function names, but the CLI does not render citations separately.
- The CLI does not pass earlier turns into each new `agent.stream(...)` call, so ask self-contained questions.
