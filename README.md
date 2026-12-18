# AI Code Explainer Template

A small, local-first Python template that explains source code in plain English
Markdown using a local LLM. No API keys are required by default — point it at
Ollama (or any OpenAI-compatible endpoint) running on your own machine and keep
proprietary code off public clouds.

Built and maintained by [Asdale Dynamics, LLC](https://dylanasdale.github.io).

## Who this is for

Developers — especially junior and mid-level engineers — who inherit legacy
codebases they did not write and need to understand what a function, module, or
file actually does without stepping through it line by line.

## Features

* Reads a source file and returns a plain-English Markdown explanation.
* Works with Ollama out of the box (no keys, no accounts, no cost).
* Works with any OpenAI-compatible endpoint via `--base-url` or the
  `CODE_EXPLAINER_BASE_URL` environment variable.
* Optional API key for endpoints that require one.
* Standard library only — nothing to `pip install` beyond Python itself.
* Fully tested with pytest; runs offline.

## Usage

### 1. Run with Ollama (default)

Start Ollama and pull a model:

```bash
ollama serve
ollama pull codellama
```

Explain a file and print Markdown to the terminal:

```bash
python explainer.py path/to/legacy_code.py
```

Write the Markdown explanation to a file:

```bash
python explainer.py path/to/legacy_code.py --output explanation.md
```

### 2. Use a different model

```bash
python explainer.py path/to/legacy_code.py --model llama3.2
```

### 3. Use another OpenAI-compatible endpoint

```bash
CODE_EXPLAINER_BASE_URL=http://localhost:8000/v1 \
  CODE_EXPLAINER_MODEL=my-model \
  python explainer.py path/to/legacy_code.py
```

Or with flags:

```bash
python explainer.py path/to/legacy_code.py \
  --base-url http://localhost:8000/v1 \
  --model my-model
```

### 4. Adjust temperature or timeout

```bash
python explainer.py path/to/legacy_code.py --temperature 0.0 --timeout 60
```

### 5. Endpoint requires an API key

```bash
CODE_EXPLAINER_API_KEY=sk-xxx \
  python explainer.py path/to/legacy_code.py
```

Or with `--api-key`:

```bash
python explainer.py path/to/legacy_code.py --api-key sk-xxx
```

## Run the tests

```bash
python -m pytest
```

All tests mock the network, so they pass offline with no LLM running.

## Example output

Given a file `reconcile_stock.py`, running:

```bash
python explainer.py reconcile_stock.py
```

produces Markdown like:

```markdown
# Explanation of reconcile_stock.py

## What it does
This function brings the on-hand inventory count into agreement with the
recorded count after a shipment is received.

## How it works, step by step
1. Reads the current stock level from the database.
2. Adds the received quantity from the shipment record.
3. Clamps the result at zero so negative stock is never written back.
4. Persists the adjusted count and logs an audit row.

## Inputs and outputs
* `item_id` (str): the SKU to reconcile.
* `received_qty` (int): units received, must be non-negative.
* Returns `None`; the updated count is written to the database.

## Side effects
* Writes to the `inventory` table.
* Appends a row to the `stock_audit` log.

## Things to watch
* A negative `received_qty` would reduce stock — the caller is responsible for
  validating input before calling this function.
```

## Configuration

| Environment variable | Flag | Default |
|---|---|---|
| `CODE_EXPLAINER_BASE_URL` | `--base-url` | `http://localhost:11434/v1` |
| `CODE_EXPLAINER_MODEL` | `--model` | `codellama` |
| `CODE_EXPLAINER_TEMPERATURE` | `--temperature` | `0.2` |
| `CODE_EXPLAINER_API_KEY` | `--api-key` | (none) |
| `CODE_EXPLAINER_TIMEOUT` | `--timeout` | `120` |

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.

## About Asdale Dynamics, LLC

Asdale Dynamics, LLC (Indiana, formed October 2026) is founded by Dylan Asdale,
a registered nurse turned AI author. The LLC publishes beginner-friendly AI
education — books, guides, and practical open-source tools — including *The
Massive AI Manual* and the hub site dylanasdale.github.io, which explain AI
"like a friend would": plain English, step by step, never condescending.

This template is part of that mission: practical, local-first, tested tools that
anyone can run without secrets or cloud accounts.
