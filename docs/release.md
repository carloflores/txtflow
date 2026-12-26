# Releasing the Android gateway

## Signing key

The release key is stored outside version control:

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
5. Writes `apps/site/src/data/android-release.json` and copies it to
   `apps/web/public/releases/android.json` for the dashboard update notice.

The APK itself is **not** committed and is **not** hosted on Vercel. Upload it as
a GitLab Release asset:

```bash
# Example; use the tag that matches pubspec.yaml.
glab release create v1.0.0 \
  apps/gateway/build/app/outputs/flutter-apk/app-release.apk \
  --name "TxtFlow Gateway v1.0.0" \
  --notes "Signed gateway release."
```

Then either leave `downloadUrl` pointing at the releases page or set
`TXTFLOW_APK_URL` to the direct asset URL and rerun the script. Commit the updated
manifest.

## Versioning

- Increment `version` in `apps/gateway/pubspec.yaml` for every public build.
- `versionName` is user-facing (`1.0.1`), `versionCode` is the build number.
- Never reuse a `versionCode` for a new APK.
- The server can keep serving older protocol versions while the app is updated.
- Override the build number for a hotfix with `TXTFLOW_VERSION_CODE=...`.

## Trust and Play Protect

The download page shows the SHA-256 and certificate fingerprint. The app is
sideloaded because Google Play restricts SMS gateway apps. The install guide
explains:

- Verify the checksum before installing.
- Prefer the official GitLab release or your own build.
- Explain the “Install anyway” flow.
- Tell users to re-enable protections after installing.
- Never disable Play Protect on a device you do not control.

## Update manifest

`apps/site/src/data/android-release.json` drives the download page. A future
`/api/app/version` endpoint can expose the same data to the app for an in-app
update banner, with `latestVersion`, `minSupportedVersion`, `downloadUrl`,
`sha256`, and `changelog`.
