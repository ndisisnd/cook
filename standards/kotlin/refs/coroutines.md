---
last_reviewed: 2026-12-27
---
# Coroutines and Flow

Read this for code with `suspend`, `launch`, `async` or Flow. The rule on `CancellationException` is in `SKILL.md`.

## Critical — Who owns the work

- **Launch only in a scope that something owns and cancels**, such as `viewModelScope`, a server's application scope, or `coroutineScope { }`. Never use `GlobalScope`, and never create a `CoroutineScope(...)` that nothing cancels.
- **Know how a failure spreads.** Inside `coroutineScope`, one failed child cancels the others. Use `supervisorScope` when the children are independent, and handle each failure inside its own child.
- **Catch errors around the work, not with a `CoroutineExceptionHandler`.** The handler sees only uncaught errors of a `launch` that is a root or a direct child of a supervisor, so use it only to log.
- **Do not count on a `try` around `await()`.** An `async` inside a normal scope cancels its parent as soon as it fails. Catch inside the `async`, or put the `try` around the whole `coroutineScope { }`.

## Critical — Blocking and cancelling

- **Never call `runBlocking` from a suspend function, a request handler or a UI main thread.** It blocks the thread and can deadlock. It belongs in the `main` function of a program and in code that connects blocking callers to suspend functions.
- **Make each suspend function safe to call from the main thread.** Move blocking calls inside it to `withContext(ioDispatcher)`, and pass the dispatcher in, so that tests can replace it. Use `delay`, never `Thread.sleep`.
- **Let long work be cancelled.** Call `ensureActive()` in long loops, and wrap blocking Java calls that react to interruption in `runInterruptible(ioDispatcher) { }` (JVM and Android only). A timeout does nothing to code that never checks.
- **Put suspend clean-up in `finally` inside `withContext(NonCancellable) { }`.** Otherwise it stops at its first suspension point. Put nothing else in that context, and never use it with `launch`. From coroutines 1.12, write `nonCancellable { }` instead.

## Critical — Shared state

- **Change shared state with `MutableStateFlow.update { }`, a `Mutex` or an atomic.** `@Volatile` does not make `count++` safe. Do not use `synchronized` around a suspend call.
- **Do not use `StateFlow` as a queue of events.** It keeps only the newest value and skips equal ones. Put an event that must not be lost in the state, and clear it when it is handled. A `Channel` gives each event to one receiver, but can lose one when that receiver is cancelled.
- **Never change an object that is already in a `StateFlow`.** Emit a new one, or nothing is notified.

## Major — Flow

- **Expose `StateFlow` or `Flow`, never the mutable type.**
- **Use `flowOn` to move the work of a flow to another dispatcher.** `withContext` around `emit` fails at run time.
- **Handle upstream errors with the `catch` operator, not a `try` around `emit`.**
- **Limit parallel calls** with `flatMapMerge(concurrency = n)` or a `Semaphore`, never one `async` for each item of an input with no limit.
