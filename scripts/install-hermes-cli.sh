#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/bin/hermes-cli"
TARGET="${HERMES_CLI_TARGET:-$HOME/.local/bin/hermes-cli}"
DRY_RUN=0
FORCE=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --force) FORCE=1 ;;
    *)
      echo "Unknown argument: $arg" >&2
      echo "Usage: $0 [--dry-run] [--force]" >&2
      exit 2
      ;;
  esac
done

if [[ ! -x "$SOURCE" ]]; then
  chmod +x "$SOURCE"
fi

mkdir -p "$(dirname "$TARGET")"

if [[ -e "$TARGET" && ! -L "$TARGET" && "$FORCE" != "1" ]]; then
  echo "Refusing to overwrite non-symlink target: $TARGET" >&2
  echo "Re-run with --force only after reviewing the target." >&2
  exit 1
fi

if [[ "$DRY_RUN" == "1" ]]; then
  echo "Would link $TARGET -> $SOURCE"
  echo "Would verify with: $TARGET --help"
  exit 0
fi

ln -sfn "$SOURCE" "$TARGET"
"$TARGET" --help >/dev/null

echo "Installed hermes-cli launcher: $TARGET -> $SOURCE"
echo "If your shell cannot find it, add this to PATH: $(dirname "$TARGET")"
