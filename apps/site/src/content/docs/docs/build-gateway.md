---
title: Build the Android gateway
description: Build, sign, and publish the TxtFlow Gateway APK from source.
---

The gateway is a Flutter Android app. Build it yourself if you want to inspect and
sign every release, or if you need a custom package name for an internal fleet.

## Requirements

- Flutter 3.35.x stable (the CI workflow pins 3.35.7).
- Android SDK with build tools and platform 35.
- Java 17.
- An Android device or emulator for testing.
- For a release build: your own keystore and `key.properties`.

Verify the toolchain:

```bash
flutter --version
flutter doctor
```

## Clone and install

```bash
git clone https://gitlab.com/twoeight/txtflow.git
cd txtflow/apps/gateway
flutter pub get
```

## Run on a device or emulator

```bash
flutter devices
flutter run -d <device-id>
```

Debug builds accept `http://localhost`, `http://127.0.0.1`, and the Android
emulator host alias `http://10.0.2.2` for local pairing. Release builds require
HTTPS.

### Pair against a local API

1. Start Postgres and the API from the repository root.
2. Open the dashboard's **Connect phone** page and create a code.
3. In the app, tap **Enter a code manually**.
4. Server URL: `http://10.0.2.2:8000` for an emulator, or your LAN URL.
5. Enter the pairing code and tap **Connect this phone**.

The API's `TRUSTED_HOSTS` must include `10.0.2.2` and the LAN hostname you use.
The development `.env.example` already includes `10.0.2.2`.

## Build a debug APK

```bash
flutter build apk --debug
```

Output: `build/app/outputs/flutter-apk/app-debug.apk`.

## Build a signed release

### 1. Create a keystore

```bash
keytool -genkeypair -v \
  -keystore android/app/txtflow-release.jks \
  -alias txtflow \
  -keyalg RSA -keysize 4096 -validity 10000
```

Store the keystore, alias, and passwords in a password manager and an offline
backup. Losing the key prevents updates to existing installs.

### 2. Configure signing

Create `apps/gateway/android/key.properties`:

```properties
storePassword=...
keyPassword=...
keyAlias=txtflow
storeFile=txtflow-release.jks
```

Both `key.properties` and the keystore are git-ignored. Release builds fail rather
than falling back to the debug key.

### 3. Build

```bash
flutter build apk --release
```

Output: `build/app/outputs/flutter-apk/app-release.apk`.

When you install a locally built APK on Android 13 or newer, Android may block SMS
until you allow restricted settings:
[Allow restricted settings](/docs/android-app/#allow-restricted-settings).

### 4. Verify the signature

```bash
apksigner verify --print-certs build/app/outputs/flutter-apk/app-release.apk
shasum -a 256 build/app/outputs/flutter-apk/app-release.apk
```

Publish the SHA-256 and signing-certificate SHA-256 with the release.

## Repository release script

`scripts/release_apk.sh` automates the local release steps:

```bash
./scripts/release_apk.sh
```

It:

1. Reads the version from `apps/gateway/pubspec.yaml`.
2. Builds a signed universal APK.
3. Verifies the signature with `apksigner`.
4. Computes the APK SHA-256 and certificate fingerprint.
5. Writes `apps/site/src/data/android-release.json`.

The script does not upload the APK. Upload it as a GitLab Release asset, then set
`TXTFLOW_APK_URL` before running the script if you want the manifest to point
directly at the asset URL. Otherwise the manifest points at the releases page.

Do not commit the APK or the keystore.

## Versioning

- `versionName` is user-facing, for example `1.0.1`.
- `versionCode` is the build number and must increase for every release.
- Never reuse a `versionCode`.
- Keep the server compatible with older gateway protocol versions during a rolling
  update.

## Local native pieces

The app uses a modified copy of the `telephony` Flutter plugin in
`apps/gateway/packages/s_telephony`. TxtFlow's changes add SIM-aware sending,
sent/delivered status callbacks, and remove writes to the system SMS provider.

## Troubleshooting

| Symptom | Try this |
| --- | --- |
| `key.properties` missing | Create it before a release build. Debug builds do not need it. |
| Gradle uses the wrong Java | Run `flutter config --jdk-dir` with a Java 17 path. |
| Emulator cannot reach the API | Use `http://10.0.2.2:8000`, not `localhost`. |
| Release app rejects the server URL | Use HTTPS. HTTP is debug-only. |
| Play Protect blocks the install | Verify the checksum and certificate, then use the install-anyway flow. |

## Related pages

- [Android app](/docs/android-app/)
- [Device protocol](/docs/device-protocol/)
- [Troubleshooting](/docs/troubleshooting/)
