---
last_reviewed: 2026-12-16
---

# Swift Interop — C, Objective-C and CoreFoundation

At bridging boundaries, ownership, nullability and pointer lifetime become your responsibility.

## Critical — CoreFoundation ownership and pointer lifetime

- **Create Rule: a CF function with `Create` or `Copy` in its name returns an object you own; take it with `takeRetainedValue()`.** `takeUnretainedValue()` here leaks.
- **Get Rule: a CF function with `Get` in its name returns an object you do not own; take it with `takeUnretainedValue()`.** `takeRetainedValue()` here over-releases and crashes.
- **Pointers from `withUnsafeBytes` and other `withUnsafe…` closures are valid only inside the closure.** Never let the pointer escape, and never stash the address of a Swift variable; it has no stable address.

## Major — Safer memory access and nullability

- **Prefer `Span` and `RawSpan` (Swift 6.2) over escaping `Unsafe*Pointer`s;** a span cannot outlive its source. Read typed values with `RawSpan.load(as:)` (SE-0525, Swift 6.4), and drop to unsafe pointers only at the C call.
- **When a C API needs a buffer to outlive one call, allocate it explicitly** (`UnsafeMutablePointer.allocate(capacity:)`) and `deallocate()` it deterministically.
- **Audit imported Obj-C headers for nullability.** An unannotated pointer imports as `T!`, a hidden force-unwrap; annotate with `NS_ASSUME_NONNULL_BEGIN` and `nullable`, and treat a bridged `T!` as `T?` at the boundary.
