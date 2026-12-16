# flutter: Minor rules archived in v1.6.0

These rules were rated **Minor** (correct, but rare or style-only) in the v1.6.0
review and removed from the shipped shelf (decision F1). They are kept here,
unshipped, so any of them can be restored. Each line is the original rule text,
grouped by the file it came from, with its line number in the pre-v1.6.0 file.

Source: `workspace/improve/v1.6.0/drops/*.json`, approved entries with reason `minor`. Rules: 101.

## `standards/flutter/SKILL.md`

- **Theme-Driven**: `VThemeData(...).toThemeData()` → use `Theme.of(context).textTheme`  <!-- L9 -->
- **Token-Driven**: Use static tokens (`VTypography.*`) only when no global theme bridge exists or when defining the theme itself  <!-- L10 -->
- **Spacing**: Use tokens (`VSpacing.*`). Never magic numbers like `16` or `24`.  <!-- L14 -->
- **Borders**: Use tokens (`VBorders.*`). Never raw `BorderRadius.circular(n)`.  <!-- L16 -->
- **Components**: Use DLS widgets (`VButton`) over raw Material widgets (`ElevatedButton`) when available.  <!-- L17 -->
- **Crashlytics routing** — all `catch` blocks route via `AppLogger.error(...)` for observability.  <!-- L27 -->
- **Layout**: Use `Flex` + `Gap`/`SizedBox`.  <!-- L37 -->
- **Widget Keys**: All interactive elements must use keys from `widget_keys.dart`.  <!-- L38 -->
- `IntrinsicWidth/Height`: Avoid unless strictly required; for overlays prefer `Stack + FractionallySizedBox`.  <!-- L44 -->
- Fallback: Use `Gap(n)` or `SizedBox` only when `spacing` cannot express the layout.  <!-- L65 -->
- Empty UI: Use `const SizedBox.shrink()`.  <!-- L66 -->
- **No `_buildXxx()` helpers**: Extract to `const StatelessWidget` for proper rebuild control.  <!-- L70 -->
- **No inline Key strings**: All keys must be constants defined in `widget_keys.dart`.  <!-- L97 -->
- **No `_buildXxx()` helper methods**: Extract to `const StatelessWidget` private class.  <!-- L98 -->

## `standards/flutter/refs/architecture.md`

- 2. **Define domain layer** — Add entities, failures, and repository interfaces with zero external dependencies.  <!-- L34 -->
- 3. **Implement data layer** — Add DTOs, data sources, and repository implementations that depend only on Domain.  <!-- L35 -->
- 4. **Build presentation layer** — Add BLoC/Cubit, pages, and widgets that depend only on Domain.  <!-- L36 -->
- 1. **Barrel Files**: Use `authentication.dart` at the feature root to export ONLY the domain layer.  <!-- L86 -->
- **No cross-feature data imports**: Only import Domain types across features.  <!-- L102 -->
- **No UI/Data in Domain layer**: Never put UI or Data classes inside `domain/`.  <!-- L103 -->
- **No nested features**: Keep `lib/features/` flat with no sub-feature directories.  <!-- L104 -->
- **No direct repository calls from UI**: Use specific BLoCs or use-cases instead.  <!-- L105 -->
- **Inversion of Control**: Use `get_it` to inject repository implementations into BLoCs.  <!-- L141 -->
- **No Material in Domain**: Never import `package:flutter/material.dart` in the `domain` layer.  <!-- L146 -->

## `standards/flutter/refs/dependency-injection.md`

- 1. **Annotate classes** — Use `@injectable` annotations; avoid manual registry calls.  <!-- L15 -->
- 2. **Choose scope** — Default to `@LazySingleton` for repositories, services, and data sources (init on demand).  <!-- L16 -->
- 5. **Register third-party deps** — Use `@module` for external instances (Dio, Hive, SharedPreferences).  <!-- L19 -->
- **No manual registration**: Use `@injectable` annotations instead of manual `getIt.register` calls in production code.  <!-- L27 -->

## `standards/flutter/refs/design-system.md`

- **No magic spacing**: `SizedBox(height: 10)` forbidden.  <!-- L106 -->
- **No raw widgets**: Don't use `ElevatedButton` when `VButton` exists.  <!-- L108 -->

## `standards/flutter/refs/error-handling.md`

- 5. **Localize messages** — Use `failure.failureMessage` (returns `TRObject` or localized string) for UI-safe text.  <!-- L11 -->
- 8. **Crashlytics routing** — All UI/BLoC `catch` blocks MUST route errors via `AppLogger.error(AppException.fromException(e).message, error: e, stackTrace: st)` for observability and type-safe UI messages.  <!-- L14 -->
- **No missing log registration**: Use `AppLogger.error` in BLoC/UI `catch` to ensure Crashlytics tracking and type-safe UI messages.  <!-- L22 -->

## `standards/flutter/refs/navigation.md`

- **Typed Routes**: Always use `GoRouteData` and `@TypedGoRoute` from `go_router_builder`. Never use raw path strings.  <!-- L36 -->
- **Parameters**: Define strongly-typed parameters in route class (e.g., `class OrderDetailRoute extends GoRouteData { final String id; }`) with paths like `'/orders/:id'`.  <!-- L37 -->
- **No raw string paths**: Use typed `GoRouteData` classes (e.g., `OrderDetailRoute(id: 123).go(context)`) instead of `context.go('/orders/123')`.  <!-- L49 -->
- **No manual URL parsing**: Use go_router built-in parsing instead of `Uri.parse(url)`.  <!-- L53 -->
- **No hardcoded route strings**: Use constants (e.g., `Routes.orders`) or code-gen.  <!-- L55 -->
- **No string-based navigation**: Use generated typed route classes (e.g., `OrderDetailRoute(id: 123)`).  <!-- L168 -->
- **Named Routes**: Use `Get.toNamed('/path')`. Define routes in `AppPages`.  <!-- L234 -->
- **Bindings**: Link routes with `Bindings` for automated lifecycle.  <!-- L240 -->
- **Middleware**: Implement `GetMiddleware` for auth/permission guards.  <!-- L241 -->
- **No `Navigator.of(context)`** with GetX.  <!-- L245 -->
- **No hardcoded routes**: Use `Routes` constant class.  <!-- L246 -->
- **No direct dialogs**: Use `Get.dialog()` and `Get.snackbar()`.  <!-- L247 -->

## `standards/flutter/refs/networking.md`

- 1. **Define Retrofit clients** — Create abstract classes with `@RestApi()` and HTTP annotations (`@GET`, `@POST`). Methods return `Future<DTO>`.  <!-- L19 -->
- 2. **Create DTOs** — Use `@freezed` and `@JsonSerializable` for all request/response bodies.  <!-- L20 -->
- **No manual JSON parsing**: Use Retrofit's generated mappers instead of `jsonDecode`.  <!-- L29 -->

## `standards/flutter/refs/notifications.md`

- 2. **Request permission** — Prime users with a custom dialog explaining benefits _before_ the system prompt.  <!-- L8 -->
- 5. **Clear badges** — Manually clear iOS app badges when visiting relevant screens.  <!-- L11 -->
- **No early permission popups**: Show a primer dialog explaining value first.  <!-- L15 -->
- **No uncleared badges**: Manually clear notification badges upon related screen visits.  <!-- L17 -->

## `standards/flutter/refs/security.md`

- 3. **Obfuscate releases** — Build `--obfuscate --split-debug-info=./symbols`. Deterrent only — move sensitive logic to backend.  <!-- L9 -->
- **No unobfuscated releases**: Always build with `--obfuscate --split-debug-info`.  <!-- L18 -->

## `standards/flutter/refs/state-management.md`

- **Concurrency**: Use `transformer: restartable()` from `bloc_concurrency` for search/typeahead to debounce and cancel previous requests.  <!-- L21 -->
- **Flat:** Use only when multiple fields are genuinely orthogonal (e.g., a `searchTerm`  <!-- L59 -->
- **No local provider instantiation**: Keep providers global; avoid dynamic creation.  <!-- L164 -->
- **Controllers**: Extend `GetxController`. Store logic and state variables here.  <!-- L225 -->
- **Reactivity**:  <!-- L226 -->
- Use `.obs` for observable variables (e.g., `final count = 0.obs;`).  <!-- L227 -->
- Wrap UI in `Obx(() => ...)` to listen for changes.  <!-- L228 -->
- For simple state, use `update()` in controller and `GetBuilder` in UI.  <!-- L229 -->
- **Dependency Injection**:  <!-- L230 -->
- Use `Bindings` class to decouple DI from UI.  <!-- L231 -->
- Prefer `Get.lazyPut(() => Controller())` in Bindings.  <!-- L232 -->
- Let GetX handle disposal. Avoid `permanent: true`.  <!-- L233 -->
- **Hooks**: Use `onInit()`, `onReady()`, `onClose()` instead of `initState`/`dispose`.  <!-- L234 -->
- **Architecture**: Use `get_cli` for modular MVVM (data, models, modules).  <!-- L235 -->
- **No inline DI**: Avoid `Get.put()` in widgets; use Bindings + `Get.find`.  <!-- L240 -->
- **No fat views**: Keep views pure UI; delegate all logic to controller.  <!-- L241 -->

## `standards/flutter/refs/testing.md`

- 2. **Naming**: `should <behavior> when <condition>`.  <!-- L8 -->
- 4. **Shared Mocks**: `test/shared/` only — no local mocks.  <!-- L10 -->
- 5. **File Placement**: `_integration_test.dart` ONLY in `integration_test/`.  <!-- L11 -->
- 6. **Robot-First**: ALL UI assertions/interactions via Robot pattern (e.g., `CheckoutRobot`) — never raw `find.*`/`expect()` in test body.  <!-- L12 -->
- 1. **Wrapper**: Always use `TestWrapper.init()` + `tester.pumpLocalizedWidget(...)`.  <!-- L122 -->
- **Text casing mismatch**: Check widget source for `.toUpperCase()`, `.tr()`, `.capitalize()`.  <!-- L212 -->
- [ ] Auth-protected: uses `IntegrationAuthHelper.loginOrSkip($)`  <!-- L300 -->
- [ ] All assertions via robot — zero raw `find.*` in test body  <!-- L301 -->
- `scrollDown`, `scrollToEnd`  <!-- L368 -->
- `expectScreenVisible`, `expectScreenNotVisible`  <!-- L369 -->
| `expectVAppBarVisible()` | Screen has app bar (confirms navigation) |  <!-- L377 -->
| `expectContentVisible()` | Screen shows list/content (not blank) |  <!-- L378 -->
| `tapBackButton()` | Navigate back from screen |  <!-- L379 -->
| `expectLoadingIndicator()` | Loading state verification |  <!-- L380 -->
| Feature-specific actions | `tapFab()`, `tapHistoryTab()`, etc. |  <!-- L381 -->
| Feature-specific asserts | `expectFabVisible()`, `expectTabBarVisible()` |  <!-- L382 -->
- 1. **No local mocks for shared components**: Never define `MockMyBloc` in individual test files.  <!-- L390 -->
- 2. **Shared mock files**: Define all mocks in `test/shared/`.  <!-- L391 -->
| **Blocs** | `test/shared/mock_blocs.dart` |  <!-- L395 -->
| **Data Sources** | `test/shared/mock_datasources.dart` |  <!-- L396 -->
| **Repositories** | `test/shared/mock_repositories.dart` |  <!-- L397 -->
| **Services** | `test/shared/mock_services.dart` |  <!-- L398 -->
| **External** | `test/shared/mock_external_services.dart` |  <!-- L399 -->
- 3. **Check before creating**: Check `test/shared/` before adding a new mock.  <!-- L401 -->
- Do not mock based on State (unreliable — tracks emission count, not event trigger). Always verify the downstream Dependency/Service call in `verify`.  <!-- L460 -->
| Unit tests | `test/features/<feature>/` | `_test.dart` | `flutter test` | flutter_test, mocktail |  <!-- L477 -->
| Widget tests | `test/features/<feature>/` | `_test.dart` | `flutter test` | flutter_test, mocktail, bloc_test |  <!-- L478 -->
| **Integration tests** | `integration_test/<feature>/` | `_integration_test.dart` | `patrol test` | patrol |  <!-- L479 -->
- 1. Create `lib/core/keys/<feature>/<screen>_widget_keys.dart`  <!-- L532 -->
- 2. Add one `export` line in `app_widget_keys.dart`  <!-- L533 -->
- 3. No other changes needed.  <!-- L534 -->
