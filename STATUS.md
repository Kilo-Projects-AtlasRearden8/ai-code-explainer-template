# STATUS

## What was built

A small, local-first Python template that explains source code in plain English
Markdown using a local LLM. It is part of Asdale Dynamics, LLC's mission to
publish practical, tested, beginner-friendly open-source AI tools.

Files in the project:

* `explainer.py` — CLI module (stdlib only, no dependencies to install). Reads a
  source file, sends it to a configurable OpenAI-compatible endpoint (default
  Ollama at `http://localhost:11434/v1`), and writes a Markdown explanation.
* `tests/test_explainer.py` — 15 offline tests that mock the network, covering
  config loading, request building, error handling, file reading, and CLI
  behavior.
* `README.md` — Usage section with copy-paste commands, configuration table,
  example output, and credit to Asdale Dynamics, LLC.
* `LICENSE` — MIT License, copyright line exactly
  `Copyright (c) 2026 Asdale Dynamics, LLC`.
* `.gitignore` — standard Python/editor/OS ignores.
* `idea.md` — Step 0 quality-gate idea record (verdict: BUILD).

## How to run it

Prerequisites: Python 3.10+ and Ollama running locally (or another OpenAI-compatible endpoint).

```bash
# Start Ollama and pull a model
ollama serve
ollama pull codellama

# Explain a file, printing Markdown to the terminal
python3 explainer.py path/to/legacy_code.py

# Write the explanation to a Markdown file
python3 explainer.py path/to/legacy_code.py --output explanation.md

# Use a different model or endpoint
python3 explainer.py path/to/legacy_code.py --model llama3.2 \
  --base-url http://localhost:8000/v1
```

Environment variables: `CODE_EXPLAINER_BASE_URL`, `CODE_EXPLAINER_MODEL`,
`CODE_EXPLAINER_TEMPERATURE`, `CODE_EXPLAINER_API_KEY`, `CODE_EXPLAINER_TIMEOUT`.

## Verification results

* `python3 -m pytest` — 15 passed, 0 failed (all network calls mocked; runs offline).
* `python3 -m py_compile explainer.py tests/test_explainer.py` — compiles cleanly.
* `python3 explainer.py --help` — CLI help prints correctly.
* No `.github/workflows` files present (per instructions).
* No secrets, API keys, or personal data in any file.
* `LICENSE` copyright line matches exactly:
  `Copyright (c) 2026 Asdale Dynamics, LLC`.
* `README.md` credits Asdale Dynamics, LLC.

## Known gaps

* Requires a running LLM endpoint (Ollama default) to produce real explanations; the CLI itself runs without one but `explain_file`/`explain_code` will return a connection error until an endpoint is reachable.
* Only reads plain text source files (UTF-8); binary or very large files are not specially handled.
* No MCP server, agent skill, or book/publishing tooling yet — this is a single-purpose explainer template scoped small to finish properly.
* No interactive mode; input is a file path argument only.
* Output depends entirely on the connected LLM; quality varies by model.
