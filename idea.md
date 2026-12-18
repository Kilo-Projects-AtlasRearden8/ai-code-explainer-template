Problem: Developers inheriting legacy Python codebases can't tell what an undocumented function does without stepping through it line by line. Example: a new hire joins an Indiana bookstore's inventory app and sees a 400-line `reconcile_stock()` function with no docstring; they spend an afternoon guessing whether negative quantities are clamped to zero or passed upstream.
Who: Junior and mid-level Python developers maintaining legacy codebases they did not write, especially in small businesses without senior engineers on hand.
Today: They paste snippets into public AI chat (risking proprietary code leakage) or grep and read manually, which is slow and error-prone.
Alternatives: (1) GitHub Copilot Chat requires a paid key and sends code to a remote provider; (2) Sourcegraph explains code but needs a hosted instance and account. Neither is local-first, key-free, or Markdown-output oriented.
Why this wins: A tiny Python template that reads a local file, sends it to a configurable OpenAI-compatible endpoint (default Ollama on localhost), and writes a plain-English Markdown explanation — no keys, no cloud, no cost.
VERDICT: BUILD
