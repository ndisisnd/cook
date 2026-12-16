---
last_reviewed: 2026-12-16
---

# Flutter Localization

Detail for apps that localize with `gen-l10n` (`flutter_localizations` and ARB files) or with `easy_localization`. The rule against hardcoded user-facing strings lives in `SKILL.md`.

## Major — Lookups and translation files

- **Translate every user-facing string through the project's localization keys**: `AppLocalizations.of(context)` with gen-l10n, or the `.tr()` extension on keys with easy_localization, never manual lookups. Pass values as placeholders (`args:` or ARB placeholders), never by concatenating translated fragments.
- **Ensure keys are identical across all locale-specific files.** A mismatched key shows the raw key or the fallback text.
- **Use the plural form for quantity-dependent text**: ICU `{count, plural, ...}` messages in ARB files, or `plural()` with easy_localization.
- **With easy_localization, call `await EasyLocalization.ensureInitialized()` before `runApp`, and wrap the app in `EasyLocalization` with its supported locales and asset path.** Switch the language with `context.setLocale(...)`.
