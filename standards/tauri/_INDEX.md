<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# tauri Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **tauri** | `**/tauri.conf.json`, `**/tauri.conf.json5`, `**/tauri.*.conf.json`, `**/Tauri.toml`, `**/src-tauri/**` | tauri, src-tauri, tauri.conf.json, tauri command, tauri plugin, tauri updater, tauri_build, generate_handler, invoke_handler |

> Load `<SKILLS>/tauri/SKILL.md` for Tauri 2 configuration, capability files, the updater and Rust commands. The Rust folder is not always called `src-tauri`, so `cook_route.is_tauri_file` also loads it for a `.rs` file, a `Cargo.toml`, or a capability or permission file in the folder that holds the Tauri config. `@tauri-apps/api` in `package.json` alone is not proof.
> UI code in a Tauri app loads its UI framework's shelf instead. This is not a general Rust shelf.
