# dart: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 8.

## `standards/dart/SKILL.md`

- `AVOID late` if you need to check whether the variable was initialised — use nullable + null-check instead.  <!-- L10 -->
- Prefer `final` for all class members. Use `var` only for locally-obvious short-lived locals.  <!-- L15 -->
- `AVOID` public `late final` fields without initializers.  <!-- L16 -->
- `AVOID` returning nullable `Future`, `Stream`, or collection types from public APIs.  <!-- L96 -->
- Throw `Error` subclasses only for programmatic errors (bugs). Use `Exception` for recoverable runtime conditions.  <!-- L103 -->
- Name value-object converters for their target context: `get apiFilterType` not `get filterType`.  <!-- L139 -->

## `standards/dart/refs/testing.md`

- Bare `expect(result, anything)` — always assert the actual value or type  <!-- L100 -->

## `standards/dart/refs/tooling.md`

- `build_runner` without `--delete-conflicting-outputs`  <!-- L137 -->
