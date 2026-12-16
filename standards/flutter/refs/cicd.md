---
last_reviewed: 2026-12-16
---

# Flutter CI/CD

Flutter-specific build and release steps. The vendor-neutral pipeline rules (fail fast, timeouts, run cancellation, secrets from a vault, artifact promotion) live in `global/refs/cicd.md` and load alongside this ref.

## Major — Pipeline and release builds

- **Run the format check (`dart format --set-exit-if-changed .`), `flutter analyze` and `flutter test` as parallel quality and test jobs before any build**, so a formatting failure does not wait for the tests. Cancel in-progress runs when new code is pushed (a concurrency group with `cancel-in-progress: true`).
- **Build Android releases as an App Bundle (`.aab`) with `flutter build appbundle` for the Play Store.**
- **Build iOS releases with `flutter build ipa` on a macOS runner, then sign and upload.** A Fastlane `build_app` call on its own skips Flutter's build step, so `--dart-define` values and flavors are not applied.
- **Keep signing inputs (`keystore.jks`, `.p8` keys, `.env` files) out of the repo**, and inject them from CI secrets or Fastlane `match`. Authenticate Firebase tools with a service account, not a `FIREBASE_TOKEN`.
