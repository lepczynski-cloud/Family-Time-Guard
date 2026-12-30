#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
STAGE="$ROOT/build/linux/deb-root"
DIST="$ROOT/dist"
OUTPUT="$DIST/family-time-guard_${VERSION}_all.deb"

command -v dpkg-deb >/dev/null 2>&1 || {
  echo "dpkg-deb is required." >&2
  exit 1
}

rm -rf "$STAGE"
mkdir -p "$STAGE" "$DIST"
cp -a "$ROOT/packaging/linux/deb-root/." "$STAGE/"
mkdir -p "$STAGE/usr/lib/family-time-guard"
cp -a "$ROOT/src/app/." "$STAGE/usr/lib/family-time-guard/"
find "$STAGE/usr/lib/family-time-guard" -type d -name '__pycache__' -prune -exec rm -rf {} +
find "$STAGE/usr/lib/family-time-guard" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete

# Normalize directory permissions. Some extracted archives or shared filesystems
# preserve a setgid bit that dpkg-deb rejects for DEBIAN.
find "$STAGE" -type d -exec chmod 0755 {} +
find "$STAGE" -type d -exec chmod g-s {} +

sed -i "s/^Version:.*/Version: $VERSION/" "$STAGE/DEBIAN/control"
chmod 0755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm" "$STAGE/DEBIAN/postrm"
chmod 0755 "$STAGE/usr/bin/family-time-guard-panel"
chmod 0755 "$STAGE/usr/lib/family-time-guard/timer-linux-wrapper.sh"
find "$STAGE/usr/lib/family-time-guard" -type f -name '*.py' -exec chmod 0644 {} +

rm -f "$OUTPUT"
# Shared folders can re-apply the setgid bit to newly created directories.
find "$STAGE" -type d -exec chmod g-s {} +
chmod 0755 "$STAGE/DEBIAN"
dpkg-deb --root-owner-group --build "$STAGE" "$OUTPUT"
sha256sum "$OUTPUT" > "$DIST/SHA256SUMS-linux.txt"
echo "Built: $OUTPUT"
