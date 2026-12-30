#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
SHORT_VERSION="${VERSION%.0}"
BUILD="$ROOT/build/windows"
DIST="$ROOT/dist"
PAYLOAD_ZIP="$ROOT/src/windows-installer/payload.zip"
INSTALLER="$DIST/FamilyTimeGuard_Setup_v${SHORT_VERSION}.exe"

command -v go >/dev/null 2>&1 || {
  echo "Go 1.23 or newer is required." >&2
  exit 1
}
command -v zip >/dev/null 2>&1 || {
  echo "The zip command is required." >&2
  exit 1
}

cleanup() {
  rm -f "$PAYLOAD_ZIP"
}
trap cleanup EXIT

rm -rf "$BUILD"
mkdir -p "$BUILD/payload/FamilyTimeGuard" "$DIST"

(
  cd "$ROOT/src/windows-host"
  GOOS=windows GOARCH=amd64 CGO_ENABLED=0 \
    go build -trimpath -ldflags '-s -w -H windowsgui' \
    -o "$BUILD/FamilyTimeGuardHost.exe" .
)

cp "$BUILD/FamilyTimeGuardHost.exe" "$BUILD/payload/FamilyTimeGuard/"
cp -a "$ROOT/src/app" "$BUILD/payload/FamilyTimeGuard/app"
find "$BUILD/payload/FamilyTimeGuard/app" -type d -name '__pycache__' -prune -exec rm -rf {} +
find "$BUILD/payload/FamilyTimeGuard/app" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete

(
  cd "$BUILD/payload"
  zip -q -r "$PAYLOAD_ZIP" FamilyTimeGuard
)

(
  cd "$ROOT/src/windows-installer"
  GOOS=windows GOARCH=amd64 CGO_ENABLED=0 \
    go build -trimpath -ldflags '-s -w -H windowsgui' \
    -o "$INSTALLER" .
)

sha256sum "$INSTALLER" > "$DIST/SHA256SUMS-windows.txt"
echo "Built: $INSTALLER"
