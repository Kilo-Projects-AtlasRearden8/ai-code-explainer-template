"""AI code explainer template.

Reads a source file, asks a local LLM (Ollama or any OpenAI-compatible
endpoint) to explain it in plain English, and writes Markdown output.
No API keys are required by default.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "codellama"
DEFAULT_TEMPERATURE = 0.2
DEFAULT_TIMEOUT = 120

SYSTEM_PROMPT = (
    "You are a helpful, patient coding mentor. Explain the provided source code "
    "in plain English as Markdown. Never condescend. Assume the reader is a "
    "developer trying to understand legacy code they did not write. Cover what "
    "the code does, how it works step by step, inputs and outputs, side effects, "
    "and anything that looks risky or unclear. Do not invent behavior not present "
    "in the code. Output Markdown only."
)


@dataclass
class Config:
    base_url: str
    model: str
    temperature: float
    api_key: Optional[str]
    timeout: int


def load_config(
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    api_key: Optional[str] = None,
    timeout: Optional[int] = None,
) -> Config:
    """Build configuration from arguments, falling back to environment variables."""
    return Config(
        base_url=base_url or os.environ.get("CODE_EXPLAINER_BASE_URL") or DEFAULT_BASE_URL,
        model=model or os.environ.get("CODE_EXPLAINER_MODEL") or DEFAULT_MODEL,
        temperature=(
            temperature
            if temperature is not None
            else float(os.environ.get("CODE_EXPLAINER_TEMPERATURE", DEFAULT_TEMPERATURE))
        ),
        api_key=api_key or os.environ.get("CODE_EXPLAINER_API_KEY"),
        timeout=timeout or int(os.environ.get("CODE_EXPLAINER_TIMEOUT", DEFAULT_TIMEOUT)),
    )


def _build_payload(source_code: str, file_name: str, config: Config) -> dict:
    user_prompt = (
        "Here is a source file named "
        + file_name
        + ". Explain it in Markdown.\n\n"
        + "```\n"
        + source_code
        + "\n```\n"
    )
    return {
        "model": config.model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": config.temperature,
    }


def explain_code(source_code: str, file_name: str, config: Config) -> str:
    """Ask the configured LLM endpoint to explain ``source_code`` as Markdown."""
    url = config.base_url.rstrip("/") + "/chat/completions"
    body = json.dumps(_build_payload(source_code, file_name, config)).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = "Bearer " + config.api_key

    request = urllib.request.Request(url, data=body, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=config.timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"LLM endpoint returned HTTP {exc.code}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Could not reach LLM endpoint at {config.base_url}. "
            "Is Ollama running (or another OpenAI-compatible server)? "
            f"Underlying error: {exc}"
        ) from exc

    try:
        payload = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"LLM endpoint returned invalid JSON: {raw!r}") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"LLM endpoint returned unexpected payload: {payload!r}") from exc

    if not content or not content.strip():
        raise RuntimeError("LLM endpoint returned an empty explanation.")

    return content.strip()


def explain_file(path: Path, config: Config) -> str:
    """Read ``path`` and return the Markdown explanation produced by the LLM."""
    source_code = path.read_text(encoding="utf-8")
    return explain_code(source_code, path.name, config)


def _write_output(text: str, output: Optional[Path]) -> None:
    if output is None:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
    else:
        output.write_text(text, encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-code-explainer",
        description="Explain a source file using a local LLM and write Markdown.",
    )
    parser.add_argument("file", type=Path, help="Source file to explain.")
    parser.add_argument(
        "--model",
        default=None,
        help="Model name (default: CODE_EXPLAINER_MODEL env or codellama).",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="OpenAI-compatible base URL (default: CODE_EXPLAINER_BASE_URL env or http://localhost:11434/v1).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="Sampling temperature (default: CODE_EXPLAINER_TEMPERATURE env or 0.2).",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="API key if the endpoint requires one (default: CODE_EXPLAINER_API_KEY env).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="Request timeout in seconds (default: CODE_EXPLAINER_TIMEOUT env or 120).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Write Markdown output to this file instead of stdout.",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.file.is_file():
        parser.error(f"not a file: {args.file}")

    try:
        config = load_config(
            base_url=args.base_url,
            model=args.model,
            temperature=args.temperature,
            api_key=args.api_key,
            timeout=args.timeout,
        )
        explanation = explain_file(args.file, config)
    except (OSError, RuntimeError, ValueError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1

    _write_output(explanation, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
