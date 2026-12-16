---
last_reviewed: 2026-12-16
---

# Flutter Navigation

Routing rules for go_router, auto_route and GetX projects.

## Critical — Route guards

- **Handle authentication (the login check) in the router, never inside a page's `build()`.** With go_router, return the login location from the top-level `redirect` callback and pass the auth state as `refreshListenable`, so the redirect runs again on sign-out. With auto_route, every protected route must declare an `AutoRouteGuard` that implements the authentication and authorization logic. With GetX, use a `GetMiddleware`.

## Major — Routes and parameters

- **Use the router the project already has, and never mix routers**: go_router for a new project, auto_route in an existing auto_route project, and GetX navigation in an existing GetX project.
- **Validate every path and query parameter from a deep link before building the screen**, and send invalid input to a safe route instead of reading it with `!`. Deep links are configured in `AndroidManifest.xml` and `Info.plist`.
- **Create one `GoRouter` instance and register it in DI**; never build a router inside `build()`.
- **Use `StatefulShellRoute` branches for a bottom tab bar**, so each tab keeps its own navigation stack.
- **With auto_route, the constructor parameters of a `@RoutePage` widget become its route parameters**; pass them through the generated route class.
- **Never navigate from a bloc or notifier.** Emit a state and let the presentation layer navigate.
