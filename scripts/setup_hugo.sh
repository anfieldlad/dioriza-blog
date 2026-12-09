#!/usr/bin/env bash
# Downloads the Hugo version Vercel uses and extracts the binary to tools/hugo/hugo.
# macOS only ships a .pkg for this version; we expand it without installing system-wide.
set -euo pipefail
VERSION="0.159.1"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/tools/hugo"
PKG_URL="https://github.com/gohugoio/hugo/releases/download/v${VERSION}/hugo_extended_${VERSION}_darwin-universal.pkg"

if [[ -x "$DEST/hugo" ]] && "$DEST/hugo" version | grep -q "v${VERSION}.*extended"; then
  echo "Hugo ${VERSION} extended already at $DEST/hugo"
  exit 0
fi

mkdir -p "$DEST"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
curl -fsSL -o "$WORK/hugo.pkg" "$PKG_URL"
pkgutil --expand-full "$WORK/hugo.pkg" "$WORK/expanded"
BIN="$(find "$WORK/expanded" -type f -name hugo -perm -u+x | head -1)"
if [[ -z "$BIN" ]]; then
  echo "Could not find the hugo binary inside the package" >&2
  exit 1
fi
cp "$BIN" "$DEST/hugo"
chmod +x "$DEST/hugo"
"$DEST/hugo" version
