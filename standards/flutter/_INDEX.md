<!-- AUTO-GENERATED from SKILL.md frontmatters — do not edit manually -->
# flutter Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **flutter** | `**/*.dart` (Flutter projects only) | Widget, StatelessWidget, const, build, Theme, SizedBox, ListView |
| flutter → state-management | `**_bloc.dart`, `**_cubit.dart`, `**_provider.dart`, `**_notifier.dart`, `**_controller.dart`, `content:package:flutter_bloc`, `content:package:flutter_riverpod`, `content:package:hooks_riverpod` | Bloc, Cubit, Riverpod, GetX, Obx, AsyncValue, ref.watch |
| flutter → navigation | `**/*router*.dart`, `**/app_pages.dart`, `**/main.dart`, `content:package:go_router`, `content:package:auto_route` | GoRouter, AutoRoute, GetPage, Navigator, deep link, redirect |
| flutter → architecture | `lib/features/**`, `lib/domain/**`, `lib/infrastructure/**`, `lib/application/**`, `**/injection.dart`, `**/locator.dart` | feature, domain, infrastructure, DTO, mapper, GetIt, injectable, singleton, module |
| flutter → networking | `**/data_sources/**`, `**/api/**`, `**/network/**`, `content:package:dio`, `content:package:retrofit` | Dio, Retrofit, RestClient, Interceptor, token refresh |
| flutter → localization | `**/translations/*.json`, `**/langs/*.csv`, `**/l10n/**`, `**/*.arb`, `l10n.yaml`, `content:easy_localization`, `content:AppLocalizations` | localization, tr(), easy_localization |
| flutter → notifications | `**/*notification*.dart`, `content:firebase_messaging` | FCM, FirebaseMessaging, push |
| flutter → cicd | `.github/workflows/**.yml`, `fastlane/**`, `codemagic.yaml` | ci, cd, pipeline, deploy, workflow |
| flutter → testing | `**/test/**.dart`, `**/integration_test/**.dart`, `**/robots/**.dart`, `content:matchesGoldenFile` | test, patrol, robot, blocTest, mocktail, testWidgets |

> Load `<SKILLS>/flutter/SKILL.md` for `.dart` files in a Flutter project (its `pubspec.yaml` depends on `flutter`). A pure Dart package loads only `<SKILLS>/dart/SKILL.md`. It covers widget lifecycle, secrets and tokens, deprecated APIs, errors, building widgets and security hardening.
> Load `<SKILLS>/flutter/refs/state-management.md` when touching BLoC, Cubit or Riverpod state files.
> Load `<SKILLS>/flutter/refs/navigation.md` when touching router or deep-link code (go_router, auto_route or GetX routes).
> Load `<SKILLS>/flutter/refs/architecture.md` when working across layers (`lib/features/`, `lib/domain/`, `lib/infrastructure/`) or in dependency-injection setup (get_it, injectable).
> Load `<SKILLS>/flutter/refs/networking.md` when touching Dio or Retrofit clients, interceptors, token refresh or DTOs.
> Load `<SKILLS>/flutter/refs/localization.md` when touching ARB or translation files, gen-l10n or easy_localization.
> Load `<SKILLS>/flutter/refs/notifications.md` when touching FCM (`firebase_messaging`) or local notifications.
> Load `<SKILLS>/flutter/refs/cicd.md` when touching GitHub Actions, Codemagic or Fastlane files. A Flutter CI/CD task also loads the vendor-neutral `<SKILLS>/global/refs/cicd.md` alongside it.
> Load `<SKILLS>/flutter/refs/testing.md` when writing or reviewing widget, bloc, golden or integration tests.
