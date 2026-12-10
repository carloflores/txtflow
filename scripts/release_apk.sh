#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GATEWAY="$ROOT/apps/gateway"
WEB="$ROOT/apps/web"
PUBLIC="$WEB/public"
ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"

if [[ ! -f "$GATEWAY/android/key.properties" ]]; then
  echo "Missing $GATEWAY/android/key.properties. Create a release keystore first." >&2
  exit 1
fi

VERSION_LINE="$(grep '^version:' "$GATEWAY/pubspec.yaml" | awk '{print $2}')"
VERSION="${VERSION_LINE%%+*}"
BUILD="${VERSION_LINE##*+}"
if [[ -z "$VERSION" || -z "$BUILD" ]]; then
  echo "Could not read version from pubspec.yaml." >&2
  exit 1
fi

cd "$GATEWAY"
flutter build apk --release

APK="$GATEWAY/build/app/outputs/flutter-apk/app-release.apk"
if [[ ! -f "$APK" ]]; then
  echo "Release APK not found at $APK." >&2
  exit 1
fi

BUILD_TOOLS="$(ls "$ANDROID_HOME/build-tools" | sort -V | tail -1)"
APKSIGNER="$ANDROID_HOME/build-tools/$BUILD_TOOLS/apksigner"
if [[ ! -x "$APKSIGNER" ]]; then
  echo "apksigner not found under $ANDROID_HOME/build-tools." >&2
  exit 1
fi

APKSIGNER_OUTPUT="$("$APKSIGNER" verify --print-certs "$APK")"
CERT_SHA="$(printf '%s\n' "$APKSIGNER_OUTPUT" | grep -m1 'Signer #1 certificate SHA-256 digest:' | awk '{print $NF}')"
APK_SHA="$(shasum -a 256 "$APK" | awk '{print $1}')"
APK_SIZE="$(stat -f%z "$APK")"

mkdir -p "$PUBLIC/downloads" "$PUBLIC/releases"
DEST="$PUBLIC/downloads/txtflow-gateway-$VERSION.apk"
cp "$APK" "$DEST"

python3 - "$VERSION" "$BUILD" "$APK_SHA" "$APK_SIZE" "$CERT_SHA" "$PUBLIC/releases/android.json" <<'PY'
import datetime
import json
import sys

version, build, sha, size, cert, target = sys.argv[1:]
manifest = {
    "version": version,
    "build": int(build),
    "downloadUrl": f"/downloads/txtflow-gateway-{version}.apk",
    "sha256": sha,
    "sizeBytes": int(size),
    "certificateSha256": cert,
    "publishedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "minSupportedVersion": version,
    "changelog": [
        "Signed platform gateway release.",
        "QR and short-code pairing with secure device tokens.",
        "Server-driven polling, SIM, and permission configuration.",
        "Inbound SMS forwarding and outbound send with sent/delivered reporting.",
        "Native status outbox with retry after network loss or app restart.",
    ],
}
with open(target, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, indent=2)
    handle.write("\n")
print(f"wrote {target}")
PY

echo
echo "Release built: $DEST"
echo "Version:       $VERSION+$BUILD"
echo "APK SHA-256:   $APK_SHA"
echo "Certificate:   $CERT_SHA"
echo "Size:          $APK_SIZE bytes"
echo
echo "The web page reads /releases/android.json. Upload the APK to your CDN or"
echo "object storage for production, or run the web dev server to serve it locally."
