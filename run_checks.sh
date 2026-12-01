#!/usr/bin/env bash
set -euo pipefail

echo "✅ Running pre-commit checks..."
# no-commit-to-branch guards commits, not code; skip it so checks also pass on main.
SKIP=no-commit-to-branch prek run --all-files

echo ""
echo "🔗 Checking Markdown links, external URLs included..."
prek run check-markdown-links-online --all-files --hook-stage manual

echo ""
echo "✅ All checks passed!"
