#!/usr/bin/env bash
set -euo pipefail

echo "✅ Running prek checks..."
# no-commit-to-branch guards commits, not code; skip it so checks also pass on main.
SKIP=no-commit-to-branch uv run --locked --no-build prek run --all-files

echo ""
echo "🔗 Checking Markdown links, external URLs included..."
uv run --locked --no-build prek run check-markdown-links-online --all-files --hook-stage manual

echo ""
echo "🧪 Running the tests with a 90% coverage gate..."
uv run --locked --no-build pytest --cov --cov-report=term-missing --cov-report=xml --cov-fail-under=90

echo ""
echo "✅ All checks passed!"
