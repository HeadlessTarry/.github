#!/usr/bin/env bash
set -euo pipefail

option="${1:-}"
prek_version="0.6.0"

echo "🛠️ Installing prek ${prek_version}..."
uv tool install --quiet --no-build "prek==${prek_version}"

echo ""
echo "🪝 Setting up git hooks..."
prek install

echo ""
echo "🔍 Let's just check everything is working..."
if [[ "$option" != "--skip-checks" ]]; then
    ./run_checks.sh
fi
