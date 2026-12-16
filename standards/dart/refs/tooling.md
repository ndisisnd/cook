---
last_reviewed: 2026-12-16
---

# Dart and Flutter Tooling

The lint kit for Dart and Flutter projects: one `analysis_options.yaml`, the commands to run, and the rules they enforce.

```yaml
# analysis_options.yaml (pure Dart: include package:lints/recommended.yaml)
include: package:flutter_lints/flutter.yaml

formatter:
  page_width: 80

analyzer:
  language:
    strict-casts: true
    strict-inference: true
    strict-raw-types: true

linter:
  rules:
    - prefer_const_constructors          # dropped from flutter_lints 5
    - prefer_const_declarations
    - prefer_const_literals_to_create_immutables
    - unawaited_futures
    - discarded_futures
    - avoid_void_async
    - avoid_catches_without_on_clauses
    - avoid_catching_errors
    - only_throw_errors
    - no_default_cases                   # experimental; enums only
    - cancel_subscriptions
    - close_sinks
    - always_declare_return_types
    - type_annotate_public_apis
    - omit_local_variable_types
    - prefer_relative_imports
    - directives_ordering
    - document_ignores

# plugins:                                # Riverpod projects only (Dart 3.13+)
#   riverpod_lint: ^3.2.0
```

## Major — Running the tools

- **Include `package:flutter_lints/flutter.yaml` in Flutter packages, and `package:lints/recommended.yaml` in pure Dart packages.**
- **Run `flutter analyze` in Flutter apps and `dart analyze` in pure Dart packages, and do not mix them up.** Both report analyzer-plugin diagnostics (the `plugins:` key, Dart 3.10+). In CI, fail on infos and warnings with `--fatal-infos`.
- **Run `dart fix --apply` after changing `analysis_options.yaml` or upgrading the SDK or Flutter**, so mechanical lint fixes and deprecated-API migrations are applied.
- **Let the formatter own layout.** Set the width once under `formatter: page_width`, and check it with `dart format --set-exit-if-changed .`. Do not add trailing commas by hand or enable `require_trailing_commas`: from language version 3.7 the formatter adds and removes them itself.
- **Set `publish_to: none` in app packages** (not in library packages).
- **Do not add `dart_code_metrics`**, which is discontinued. Run package tools with `dart run`, not the deprecated `dart pub run`.
