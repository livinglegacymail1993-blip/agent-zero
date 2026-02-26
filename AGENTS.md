# Agent Zero Development Guide

## Cursor Cloud specific instructions

### Overview

Agent Zero is a Python-based AI agentic framework with a Flask + Socket.IO + Uvicorn backend and a vanilla JS/HTML/CSS frontend (no Node.js/npm build step). The entry point is `run_ui.py`.

### Running the application

```bash
source .venv/bin/activate
python run_ui.py --port=5000
```

The dev server starts on `localhost:5000`. The app requires at least one LLM API key (configured via Settings > External Services > API Keys in the web UI, or via `A0_SET_*` env vars in a `.env` file) to process chat messages. Without an API key the UI loads and chat input works, but LLM calls return `AuthenticationError`.

### Running tests

```bash
source .venv/bin/activate
python -m pytest tests/ -v --ignore=tests/rate_limiter_test.py
```

`rate_limiter_test.py` makes a real API call to OpenRouter at import time and will fail without a valid API key; exclude it in CI/local runs.

### Linting

No formal linter (flake8/ruff/pylint/black) is configured in the repo. The `.vscode/settings.json` enables Pyright type checking (`standard` mode). Syntax-check individual files with `python -m py_compile <file>`.

### Key caveats

- **Python 3.12** is the target version. The venv lives at `.venv/`.
- There are **three** requirements files installed in order: `requirements.txt`, `requirements2.txt` (litellm + openai), `requirements.dev.txt` (pytest).
- The `requirements2.txt` openai pin may conflict with browser-use's openai pin; this is a known upstream issue and does not affect functionality.
- The frontend is static files in `webui/` served by Flask — no build step needed.
- SearXNG (web search), SSHD, cron, and tunnel services are Docker-only; they are **not needed** for local dev. The app starts and serves the UI without them.
- For full agent code-execution capabilities, a companion Docker container is needed (see `docs/setup/dev-setup.md` Step 5+), but it is not required for basic UI development or testing.
