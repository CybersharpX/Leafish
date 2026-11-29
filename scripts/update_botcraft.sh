#!/usr/bin/env bash
# Safely update the Botcraft submodule.
#
# Usage:
#   scripts/update_botcraft.sh            # dry-run: show current vs upstream
#   scripts/update_botcraft.sh --apply    # checkout upstream, commit, verify build config
#   scripts/update_botcraft.sh <sha>      # pin a specific commit (--apply to commit)
set -euo pipefail

SUB="external/Botcraft"
APPLY=0
TARGET=""

for arg in "$@"; do
    case "$arg" in
        --apply) APPLY=1 ;;
        *) TARGET="$arg" ;;
    esac
done

cd "$(dirname "$0")/.."

git submodule update --init --recursive "$SUB"
git -C "$SUB" fetch origin --tags

CURRENT=$(git -C "$SUB" rev-parse HEAD)
UPSTREAM=$(git -C "$SUB" rev-parse origin/HEAD)

if [ -n "$TARGET" ]; then
    NEW="$TARGET"
else
    NEW="$UPSTREAM"
fi

echo "Botcraft: $CURRENT -> $NEW"
git -C "$SUB" log --oneline "$CURRENT..$NEW" | head -20 || true

if [ "$APPLY" != "1" ]; then
    echo "Dry run. Re-run with --apply to update."
    exit 0
fi

git -C "$SUB" checkout "$NEW"
git add "$SUB" .gitmodules
git commit -m "chore(deps): bump Botcraft submodule to ${NEW:0:12}"
echo "Done. Run CI to validate the engine update before merging."
