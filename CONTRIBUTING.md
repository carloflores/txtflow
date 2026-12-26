# Contributing to TxtFlow

Thanks for helping. TxtFlow is a platform: the API, web dashboard, Android gateway,
site, and documentation all matter.

## Before you start

- Read `README.md` and `docs/`.
- For security issues, follow `SECURITY.md` instead of opening a public issue.
- For large changes, open an issue describing the problem and the proposed shape.
- Use GitLab merge requests and keep each change focused.

## Development setup

```bash
make db-up
cp .env.example .env
make api-install
make api-migrate
make api-run
```

In another terminal, run the dashboard:

```bash
make web-install
make web-dev
```

For the public site:

```bash
make site-install
make site-dev
```

## Checks

Run the checks for the components you changed:

```bash
make api-lint
make api-test
make web-build
make site-build
```

For gateway changes:

```bash
cd apps/gateway
flutter pub get
flutter analyze
flutter test
```

## Merge requests

- Keep changes focused and explain the user-visible behavior.
- Add or update tests.
- Do not commit secrets, `.env`, keystores, APKs, database files, or uploaded data.
- Update the public docs in `apps/site/src/content/docs/` when behavior or setup
  changes.
- Update `docs/` when architecture or contributor workflow changes.

## Commit style

Use a short imperative subject, for example:

```text
feat(api): add device pairing codes
fix(web): handle expired sessions
docs: document APK installation
```

## Code of conduct

Be respectful and constructive. See `CODE_OF_CONDUCT.md`.
