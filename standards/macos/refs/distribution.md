---
last_reviewed: 2026-12-16
---

# macOS Distribution

Depth for the signing order, notarization, the Mac App Store, Sparkle and packaging. The check commands live in `apple/refs/tooling.md`.

## Critical — Signing and notarization

- **Sign inside-out: every nested executable, framework and helper tool is signed before the outer bundle, with `--options runtime --timestamp`.** Signing the outer bundle first is the top cause of notarization rejection.
- **Sign outside-Mac-App-Store `.app` bundles with Developer ID Application; Mac App Store apps sign with Apple Distribution, and Apple Development is for local runs only.**
- **Notarize Developer ID builds with `notarytool` and never notarize a Mac App Store build,** where App Review is the trust gate. Staple the ticket to what the user downloads (`.dmg` or `.pkg`); for a zip, staple the `.app` and re-zip with `ditto`.

## Major — Mac App Store

- **Mac App Store builds follow the standard App Review limits: receipt validation for in-app purchases, no private APIs, no sandbox-bypassing dynamic code loading, and background-execution limits.**

## Major — Sparkle and packaging

- **Sign Sparkle 2 updates with EdDSA (Ed25519) using the bundled `sign_update` tool, with the public key in `Info.plist` as `SUPublicEDKey`.**
- **Sign a `.pkg` with an Installer certificate through `productsign`, never an Application certificate or `codesign`.**
