---
name: electron
description: Electron desktop app standards. Use when writing or reviewing an Electron main process, a preload script, IPC handlers, or the packaging, signing and update configuration — process isolation, IPC checks, navigation, permissions, local page loading, fuses and replaced APIs.
metadata:
  targets: "Electron, supported majors only (see the release schedule) · checked against 45"
  last_reviewed: 2026-12-23
  triggers:
    files:
      - '**/electron-builder.{yml,yaml,json,json5,toml,js,cjs,mjs,ts}'
      - '**/forge.config.{js,cjs,mjs,ts}'
      - '**/electron.vite.config.{js,mjs,ts}'
    keywords:
      - electron
      - ipcmain
      - ipcrenderer
      - contextbridge
      - browserwindow
      - electron-builder
      - electron forge
      - electron-vite
---

# Electron

This shelf covers the main process, preload scripts, packaging and updates. Code that draws the interface follows the shelf of its UI framework.

## Critical — Process isolation

- **Never set `sandbox: false`, `contextIsolation: false`, `nodeIntegration: true` or `webSecurity: false`.** The defaults are already safe, so remove these overrides when a starter template adds them; the electron-vite starter ships `sandbox: false`. If a preload script fails under the sandbox, bundle it into one CommonJS file, because a sandboxed preload cannot `require` your own files or npm packages.
- **Expose one named function for each action through `contextBridge`.** Never expose `ipcRenderer`, one of its methods, or a generic `send(channel, ...args)`, because any script in the page could then reach every channel. For events, pass the page only the data and never the `event` object.
- **Check the sender in every `ipcMain` handler before the first `await`, then validate the arguments at runtime.** `event.senderFrame` becomes null once the frame is gone, and embedded frames can send messages too. Compare `event.senderFrame.origin` with an exact allowlist, and allow the development server's origin only when `app.isPackaged` is false.
- **Never put `file://` in the sender allowlist.** Every local file has that same origin, so the check would accept any local page. Move the app to a custom protocol instead.

```js
// main.js
const APP_ORIGIN = 'app://bundle'
ipcMain.handle('notes:read', async (event, id) => {
  if (event.senderFrame?.origin !== APP_ORIGIN) throw new Error('Blocked sender')
  if (!Number.isInteger(id)) throw new TypeError('id must be an integer')
  return readNote(id)
})
// preload.js
contextBridge.exposeInMainWorld('notes', {
  read: (id) => ipcRenderer.invoke('notes:read', id),
  onChanged: (callback) => ipcRenderer.on('notes:changed', (_event, id) => callback(id)),
})
```

## Critical — Pages, navigation and permissions

- **Serve local pages from a custom protocol, not from `file://` or `loadFile`.** Call `protocol.registerSchemesAsPrivileged` with `standard: true` and `secure: true` before the app is ready, then serve files with `protocol.handle`. Never set `bypassCSP`.
- **Reject any protocol request that resolves outside the app's folder.** Resolve the path with a leading dot, as in `path.resolve(root, '.' + decodeURIComponent(pathname))`, because `pathname` starts with a slash and `path.resolve` would otherwise ignore `root`. Then refuse the request when `path.relative(root, file)` starts with `..` or is absolute.
- **Deny navigation and new windows by default for every page.** Register a `will-navigate` listener and `setWindowOpenHandler` inside `app.on('web-contents-created')`, so that later windows are covered too.
- **Compare the parsed `protocol` and `host` of a URL, never `startsWith`.** Do not use `new URL(url).origin` for a custom protocol: Node returns the string `"null"` for `app://` and `file://` alike, so unrelated pages would match.
- **Parse every URL before `shell.openExternal`, and allow only the schemes the app needs, normally `https:`.** Other schemes can start programs on the user's computer.
- **Set both `setPermissionRequestHandler` and `setPermissionCheckHandler`, and deny by default.** Electron approves every permission when no handler is set, and the request handler alone leaves permission checks reporting "granted". Repeat this for each custom session. Decide by `details.requestingUrl` (request) or `requestingOrigin` (check), not by `webContents.getURL()`, which names the top page even when an iframe asks.
- **Set a Content Security Policy on every page, starting from `default-src 'self'` and without `unsafe-eval`.** Electron sets none by default. Add it as a response header in the `protocol.handle` handler, and use a `<meta>` tag only for a page that still loads from `file://`.

## Critical — Packaging and updates

- **Sign macOS and Windows builds, and notarise macOS builds.** Read the signing credentials from the environment in CI.
- **Set the fuses with `@electron/fuses` or the packager's own fuse option, before signing.** Disable `RunAsNode`, `EnableNodeOptionsEnvironmentVariable` and `EnableNodeCliInspectArguments`, because they let other programs run code as your app. Disable `GrantFileProtocolExtraPrivileges` too once no page loads from `file://`.
- **Keep the project's packager and the updater that belongs to it.** Run the updater only when `app.isPackaged` is true.

## Major — Versions and responsiveness

- **Use a supported major on its newest patch.** Electron supports only the latest three stable majors, and a new one arrives about every eight weeks. Check https://releases.electronjs.org/schedule instead of trusting a version number from memory.
- **Never block the main process, because the whole app freezes.** Do not use `ipcRenderer.sendSync`, `@electron/remote`, or synchronous file and child-process calls after startup. Move heavy work to a worker thread or a `utilityProcess`.
- **Replace the old APIs below when you touch code that uses them.** First check that the installed version has the replacement.

| Old API | Use instead | Status |
|---|---|---|
| `safeStorage.encryptString`, `decryptString`, `isEncryptionAvailable` | `encryptStringAsync`, `decryptStringAsync` (which returns an object with `result`), `isAsyncEncryptionAvailable` | Deprecated in 45, removed in 46 |
| `require('events')`, `require('url')`, `require('timers')` or `Buffer` in a sandboxed preload | Web APIs such as `EventTarget`, `URL` and `Uint8Array`, or a bundled polyfill | Removed in 45 |
| `clipboard` in a renderer or preload script | `navigator.clipboard`, or IPC to the main process | Removed in 44 |
| `file.path` on a web `File` | `webUtils.getPathForFile(file)` in the preload script | Removed in 32 |
| `BrowserView` | `WebContentsView` | Deprecated in 30, removed in 47 |
| `protocol.registerFileProtocol` and the other `register…Protocol` methods | `protocol.handle` | Deprecated in 25 |
| `child_process.fork` | `utilityProcess.fork` | Throws once the `RunAsNode` fuse is off |
