# Releasing the Android gateway

## Signing key

The first local release key is stored outside version control:

- Keystore: `apps/gateway/android/app/txtflow-release.jks`
- Passwords/config: `apps/gateway/android/key.properties`

`key.properties` is git-ignored by the Android project and the root `.gitignore`.
**Back up both files in a password manager and an offline location before giving
the APK to anyone.** If the key is lost, existing installs cannot be updated
without uninstalling and re-pairing.

Release builds fail when `key.properties` is missing; they never fall back to the
debug signing key. The release manifest also disables cleartext HTTP and Android
cloud backup. Verify the APK signature with:

```bash
apksigner verify --print-certs build/app/outputs/flutter-apk/app-release.apk
```

## Build and publish

```bash
./scripts/release_apk.sh
```

The script:

1. Reads the version from `apps/gateway/pubspec.yaml`.
2. Builds a signed universal release APK.
3. Verifies the signature with `apksigner`.
4. Computes the APK SHA-256 and certificate fingerprint.
5. Copies the APK to `apps/web/public/downloads/`.
6. Writes `apps/web/public/releases/android.json`.

The APK and manifest in `public/` are local release artifacts and are ignored by
git. For production, upload the APK to object storage/CDN and update the manifest
URL; do not commit binaries.

## Versioning

- Increment `version` in `apps/gateway/pubspec.yaml` for every public build.
- `versionName` is user-facing (`1.0.1`), `versionCode` is the build number.
- Never reuse a versionCode for a new APK.
- The server can keep serving older protocol versions while the app is updated.

## Serving

Local:

```bash
cd apps/web
npm run dev
```

Then open `http://127.0.0.1:5173/download`. The page reads the manifest and serves
the APK from `/downloads/...`.

Production:

- Upload the APK to the official domain or object storage.
- Update `downloadUrl` in the manifest to the final HTTPS URL.
- Keep the checksum and certificate fingerprint in the manifest.
- Serve the download over HTTPS with a stable domain.

## Trust and Play Protect

The download page shows the SHA-256 and certificate fingerprint. The app is
sideloaded because Google Play restricts SMS gateway apps. Include this
explanation and Play Protect instructions in the public install guide:

- Verify the checksum before installing.
- Prefer the official domain.
- Explain the “Install anyway” flow.
- Tell users to re-enable protections after installing.
- Never disable Play Protect on a device you do not control.

## Update manifest

`apps/web/public/releases/android.json` currently drives the download page. A
future `/api/app/version` endpoint can expose the same data to the app for an
in-app update banner, with `latestVersion`, `minSupportedVersion`, `downloadUrl`,
`sha256`, and `changelog`.
