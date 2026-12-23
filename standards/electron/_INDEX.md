<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# electron Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **electron** | `**/electron-builder.{yml,yaml,json,json5,toml,js,cjs,mjs,ts}`, `**/forge.config.{js,cjs,mjs,ts}`, `**/electron.vite.config.{js,mjs,ts}` | electron, ipcmain, ipcrenderer, contextbridge, browserwindow, webcontentsview, electron-builder, electron forge, electron-vite, electron-updater, electron fuses |

> Load `<SKILLS>/electron/SKILL.md` for the main process, preload scripts, packaging and updates. Main and preload files have no telling file name, so `cook_route.is_electron_file` also loads it for a script that imports `electron`, or that sits in a main, preload or electron folder, or is named `x.main.ts`, of a package that depends on `electron`. In UI files (`.tsx`, `.jsx`, a renderer folder) an import of Electron's types alone does not count. Match the package name exactly: `electron-to-chromium` sits in many ordinary web projects.
> UI code in an Electron app loads its UI framework's shelf instead.
