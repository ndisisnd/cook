---
last_reviewed: 2026-12-27
---
# Async Rust and tokio

Read this for code that uses `async`, `.await` or tokio.

## Critical — Blocking and stopping

- **Never block inside async code.** `std::thread::sleep`, `std::fs`, a blocking client or a long calculation stops every other task on that thread. Use the async version, or `tokio::task::spawn_blocking`. A blocking task that has started cannot be cancelled.
- **Expect any async function to stop at any `.await`.** A timeout, a `select!` or a client that disconnects drops it there. Do not leave shared state half changed across an `.await`.
- **In a `select!` inside a loop, use only branches that are safe to drop halfway.** `read_exact`, `read_to_end`, `read_line` and `write_all` lose data. Receiving on a tokio channel is safe, but a cancelled `send` loses the message: call `reserve()` in the `select!`, then send with the permit. Otherwise create the future once outside the loop and pass `&mut` to it, or give the work to a task that reports on a channel.

## Critical — Limits

- **Set a timeout on every outbound client, once, where it is built.** reqwest has no total timeout by default: use `Client::builder().timeout(...)`, and share that one client. For large downloads or streams, use `connect_timeout` and `read_timeout`, because a total timeout cuts off a healthy transfer.
- **Limit how much runs at once.** Use bounded channels, and a `Semaphore` or `buffer_unordered(n)` for many calls. Never spawn one task per item of an input that has no limit.
- **Limit request bodies.** axum caps its own extractors at 2 MB, but not a raw body stream.

## Major — Tasks

- **Keep the handle of every task you spawn, and look at its result.** Dropping a `JoinHandle` lets the task run on alone, and nothing in the program sees its panic or error. Use a `JoinSet` for a group.
- **Give long-running tasks a way to stop.** Pass a `CancellationToken`, and wait for the tasks at shutdown with a deadline.

## Major — Locks and traits

- **Use the standard `Mutex` for short work with no `.await` inside.** Use tokio's `Mutex` only when the guard must stay held across an `.await`. For one shared connection, prefer a single owning task that receives messages.
- **In a public async trait, decide whether the future is `Send`.** Callers cannot spawn it otherwise: write `fn load(&self) -> impl Future<Output = T> + Send`. A trait used as `dyn` still needs the `async-trait` crate or a boxed future.

## Major — Tests

- **Test time with `#[tokio::test(start_paused = true)]`, never real sleeps.** It needs tokio's `test-util` feature and `tokio::time::Instant` in the code. Do not use it in a test that waits for a real network or database, because the paused clock can jump to the timeout.
