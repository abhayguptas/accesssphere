#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

uv sync --project "$ROOT_DIR"
uv run --project "$ROOT_DIR" "$ROOT_DIR/main.py" serve --host 0.0.0.0
