#!/usr/bin/env bash
set -euo pipefail

option="${1:-}"

echo "🐍 Installing locked Python dependencies..."
uv sync --locked --no-build

echo ""
echo "🪝 Setting up git hooks..."
uv run --locked --no-build prek install --scope repo

echo ""
echo "🔍 Let's just check everything is working..."
if [[ "$option" != "--skip-checks" ]]; then
    ./run_checks.sh
fi
