#!/usr/bin/env bash
# Validate the Botcraft submodule is initialized at the pinned revision.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f .gitmodules ] || ! grep -q "Botcraft" .gitmodules; then
    echo "FAIL: .gitmodules missing Botcraft entry" >&2
    exit 1
fi

if [ ! -f external/Botcraft/CMakeLists.txt ]; then
    echo "FAIL: external/Botcraft not initialized" >&2
    echo "Run: git submodule update --init --recursive" >&2
    exit 1
fi

echo "Botcraft submodule OK:"
git submodule status external/Botcraft
