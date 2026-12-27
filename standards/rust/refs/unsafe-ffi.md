---
last_reviewed: 2026-12-27
---
# Unsafe code and C interfaces

Read this when code contains `unsafe` or calls another language.

## Critical — Soundness

- **Look for a safe way first.** If `unsafe` stays, keep it in a small module with a safe interface around it.
- **Start each `unsafe` block with a `// SAFETY:` comment that names the exact conditions and what guarantees each one.** "This is safe" is not a reason. Put one unsafe operation in each block.
- **A safe function must not cause undefined behaviour, whatever the caller passes.** If the caller has to promise something, make it an `unsafe fn` with a `# Safety` section.
- **Write `unsafe impl Send` or `Sync` only with a written proof for every field**, including raw pointers.

## Critical — The border with C

- **Check every incoming pointer for null, and every length, before use.** Read C text with `CStr::from_ptr`, which only borrows it, and copy it with `.to_owned()` if you keep it after the call. Do not assume that it is UTF-8.
- **Say in the documentation who frees each piece of memory, and free it with the allocator that made it.** Give C a matching `..._free` function.
- **Put `#[repr(C)]` on every struct and enum whose contents C reads or writes.** Take an integer from C and convert it with a check, because a value that is not in a Rust enum is undefined behaviour.
- **Do not let a panic reach C.** It ends the process. Wrap the body of an exported function in `std::panic::catch_unwind` and return an error code. This does not work when the build profile sets `panic = "abort"`.

## Major — Checks

- **Run `cargo +nightly miri test` on code you changed, if Miri is installed.** It sees only the paths that the tests run, and most C calls do not work in it. If you cannot run it, say so.
- **Test hand-written atomics or locks with loom**, or use a tested crate instead.
