---
name: tauri
description: Tauri 2 desktop and mobile app standards. Use when writing or reviewing Tauri commands in Rust, tauri.conf.json, capability files, plugin scopes, the content security policy or the updater — window permissions, argument checks, remote pages, signing keys, async commands and errors.
metadata:
  targets: "Tauri 2 (checked against the 2.13 docs)"
  last_reviewed: 2026-12-23
  triggers:
    files:
      - '**/tauri.conf.json'
      - '**/tauri.conf.json5'
      - '**/tauri.*.conf.json'
      - '**/Tauri.toml'
      - '**/src-tauri/**'
    keywords:
      - tauri
      - src-tauri
      - tauri.conf.json
      - tauri command
      - tauri plugin
      - tauri updater
---

# Tauri

This shelf covers Tauri 2: its configuration, capability files, updater and Rust commands. General Rust rules are in `rust`. Code that draws the interface follows the shelf of its UI framework.

## Critical — Who can call what

- **List your own commands in `AppManifest::commands` in `build.rs`, then grant each one in a capability file.** Until you do, every window can call every command that the app registers, and the capability files do not restrict them. Each listed command gets an `allow-` and a `deny-` permission, with underscores changed to hyphens.

```rust
// src-tauri/build.rs
fn main() {
    tauri_build::try_build(
        tauri_build::Attributes::new()
            .app_manifest(tauri_build::AppManifest::new().commands(&["read_note"])),
    )
    .expect("failed to run tauri-build");
}
```

```json
{
  "$schema": "../gen/schemas/desktop-schema.json",
  "identifier": "main-window",
  "windows": ["main"],
  "permissions": ["core:default", "allow-read-note"]
}
```

- **Add every new command to both `generate_handler![]` and the `AppManifest::commands` list.** Once the list exists, a command that is missing from it or has no granted permission is refused.
- **Give each window its own capability, by its label, and never use `"*"`.** Permissions add up when several capabilities name the same window. Every file in `src-tauri/capabilities` is active unless `app.security.capabilities` in the configuration lists specific ones.
- **Validate every command argument in Rust.** The scopes of the `fs` and `shell` plugins do not apply to your own commands. A command that takes a path must resolve it with `canonicalize` and check that the result is inside an allowed folder.
- **If the app shows any remote page, require Tauri 2.11.6 or later.** Versions before 2.11.1 could treat a remote page as local on Windows and Android, and versions before 2.11.6 let one webview read data meant for another.
- **Open a remote page in its own window, with a capability whose `remote.urls` names exact hosts and grants only what that page needs.** On Linux and Android, Tauri cannot tell an `<iframe>` from the window that holds it, so never embed a remote page in a window that has permissions.

## Critical — Files, programs and page content

- **Grant `fs` access to named app folders such as `$APPDATA/notes/**`, never to `$HOME/**` or `**`.** When a call fails with `forbidden path`, add the one folder that it needs.
- **Allow the `shell` plugin to run only named programs with fixed or regex-checked arguments.** Never set `"args": true`, which accepts any argument, and never allow a shell such as `sh` with an argument that the page supplies. Use the opener plugin to open links and files, with its own URL and path scopes.
- **Replace the starter's `"csp": null` with a real policy under `app.security`.** `null` means that the page has no protection. Tauri adds nonces and hashes for bundled code by itself, so list only what is unique to the app.
- **Never allow `data:` or `blob:` in `script-src`.** They let an attacker bypass the nonces and hashes.
- **Do not set `dangerousDisableAssetCspModification` to silence an error.** If a library must add styles at run time, limit the setting to `["style-src"]` and tell the user.

## Critical — Update signing key

- **Keep the updater's private key in the CI secret `TAURI_SIGNING_PRIVATE_KEY`, and make sure the user has a backup.** If the key is lost, installed apps can never be updated again. Tauri does not read this key from a `.env` file, so do not put it there.
- **Never add `TAURI_` to `envPrefix` in the Vite configuration.** It can place the signing key in the built page (CVE-2023-46115), and updating Tauri does not fix it. Use `['VITE_', 'TAURI_ENV_']`. If the wide prefix was already there, tell the user to check the built files for the key and replace it if it leaked.
- **Never set `dangerousInsecureTransportProtocol`.** Serve updates over HTTPS.

## Major — Commands

- **Make any command that does file, network or heavy work `async`, or mark it `#[tauri::command(async)]`.** A plain command runs on the main thread and freezes the window. Inside async code, put blocking calls in `tauri::async_runtime::spawn_blocking`.
- **Return a `Result` from every async command that takes a borrowed argument** such as `&str` or `State<'_, T>`, because it does not compile otherwise. For a string, you can take an owned `String` instead.
- **Return `Result<T, E>` from any command that can fail, where `E` implements `serde::Serialize`.** Do not call `unwrap()` or `expect()` on input, files or network results, even though samples in the Tauri docs do.
- **Put all commands in one `generate_handler![]` call.** Only the last `invoke_handler` call counts, so a second one silently removes the first set.
- **Match the `State` type exactly to the type passed to `manage()`.** `State<'_, AppState>` compiles when the app manages `Mutex<AppState>`, and then fails when the command is called. A type alias prevents this.
- **Send streamed or large data through a `tauri::ipc::Channel`, and use events only for small notices.** Never put a secret in an event: capabilities do not control event data, and a global event reaches every listener.
- **Put app code in `src/lib.rs` and leave `src/main.rs` as a thin caller**, because mobile builds load the library and never run `main.rs`.
