---
last_reviewed: 2026-12-16
---

# Flutter Networking

Dio and Retrofit clients, interceptors and DTOs. Mapping errors to a `Result` lives in `SKILL.md`.

## Critical — Token refresh and enums

- **Handle a 401 in a `QueuedInterceptor`, and send the refresh call and the retry through a separate `Dio` instance that does not carry the auth interceptor.** Calling the same instance from inside `onError` deadlocks the queue. Mark the retried request and skip refreshing it again, so a second 401 signs the user out instead of looping. If the stored token already changed while the request waited, retry with it instead of refreshing again. When the refresh fails, call `handler.reject`, or the request hangs.

```dart
final req = err.requestOptions;
if (err.response?.statusCode != 401 || req.extra['retried'] == true) return handler.next(err);
try {
  final token = await _refresh(_refreshDio); // separate Dio, no auth interceptor
  req..headers['Authorization'] = 'Bearer $token'..extra['retried'] = true;
  handler.resolve(await _refreshDio.fetch(req));
} on DioException catch (e) { await _signOut(); handler.reject(e); }
```

- **Always guard enums in DTOs with `@JsonKey(unknownEnumValue: ...)`**, so a new backend value does not crash deserialisation in production.

## Major — Clients

- **Create `Dio` once and inject it through DI**; no global `Dio` instances, and no new instance per call.
- **Catch `DioException` in the repository and return a typed failure.** Retrofit clients and data sources let exceptions propagate to the repository; nothing above the repository sees a raw exception.
