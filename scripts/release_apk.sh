#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
GATEWAY="$ROOT/apps/gateway"
SITE="$ROOT/apps/site"
RELEASE_FILE="$SITE/src/data/android-release.json"
WEB_RELEASE_FILE="$ROOT/apps/web/public/releases/android.json"
ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
APK_URL="${TXTFLOW_APK_URL:-https://gitlab.com/twoeight/txtflow/-/releases}"
VERSION_CODE="${TXTFLOW_VERSION_CODE:-}"

if [[ ! -f "$GATEWAY/android/key.properties" ]]; then
  echo "Missing $GATEWAY/android/key.properties. Create a release keystore first." >&2
  exit 1
fi

VERSION_LINE="$(grep '^version:' "$GATEWAY/pubspec.yaml" | awk '{print $2}')"
VERSION="${VERSION_LINE%%+*}"
BUILD="${VERSION_CODE:-${VERSION_LINE##*+}}"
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
if command -v shasum >/dev/null 2>&1; then
  APK_SHA="$(shasum -a 256 "$APK" | awk '{print $1}')"
else
  APK_SHA="$(sha256sum "$APK" | awk '{print $1}')"
fi
APK_SIZE="$(wc -c < "$APK" | tr -d ' ')"

mkdir -p "$(dirname "$RELEASE_FILE")" "$(dirname "$WEB_RELEASE_FILE")"

python3 - "$VERSION" "$BUILD" "$APK_SHA" "$APK_SIZE" "$CERT_SHA" "$APK_URL" "$RELEASE_FILE" <<'PY'
import datetime
import json
import sys

version, build, sha, size, cert, url, target = sys.argv[1:]
manifest = {
    "version": version,
    "build": int(build),
    "downloadUrl": url,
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

cp "$RELEASE_FILE" "$WEB_RELEASE_FILE"
echo "wrote $WEB_RELEASE_FILE"

echo
echo "Release built: $APK"
echo "Version:       $VERSION+$BUILD"
echo "APK SHA-256:   $APK_SHA"
echo "Certificate:   $CERT_SHA"
echo "Size:          $APK_SIZE bytes"
echo
echo "Next steps:"
echo "  1. Upload the APK as a GitLab Release asset (do not commit it)."
echo "  2. Set TXTFLOW_APK_URL to the asset URL and rerun this script if the"
echo "     manifest should link directly to the APK."
echo "  3. Commit the updated apps/site/src/data/android-release.json."
echo
echo "The site downloads page reads apps/site/src/data/android-release.json."
echo "The dashboard update notice reads apps/web/public/releases/android.json."
