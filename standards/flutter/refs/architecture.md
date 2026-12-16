---
last_reviewed: 2026-12-16
---

# Flutter Architecture

Layer and dependency-injection rules for projects that already separate layers. Error handling with a `Result` type lives in `SKILL.md`. Do not add layers or use-cases to a project that does not have them.

## Major — Layers

- **Make dependencies point inward: presentation and data depend on the domain layer, and the domain layer depends on nothing outside Dart.** In a layered project (`Presentation -> Application -> Domain <- Infrastructure`), no Flutter, Dio, Hive or storage import belongs in the domain layer.
- **Always map DTOs to domain entities in the data layer, and never pass a DTO or a generated `.g.dart` type to the UI.**
- **Keep entities and failures immutable**, with `final` fields and `const` constructors, or with Freezed 3 (`sealed class` for unions, `abstract class` for data classes).

## Major — Dependency injection

- **Register BLoCs and Cubits as factories (`@injectable` or `registerFactory`), never as `@Singleton`, so state resets per instance.** `BlocProvider` closes the bloc it creates, so a singleton bloc is closed after the first screen and throws on the next use.
- **Inject dependencies via the constructor; no inline `getIt<T>()` calls inside a widget's `build()`.**
