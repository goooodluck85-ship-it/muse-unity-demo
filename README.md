# muse-unity-demo

Verification demo for a Unity WebGL development environment built on a cloud VM.

- `index.html` + `Build/WebGL.loader.js` — the playable demo page (served via GitHub Pages).
- The three binary build files (`WebGL.framework.js.unityweb`, `WebGL.wasm.unityweb`, `WebGL.data.unityweb`)
  are restored at deploy time from chunked Base64 data kept on the `transfer` branch
  (the GitHub connector used to publish this repo accepts text only).
- `.github/workflows/publish.yml` — official Pages flow
  (`actions/configure-pages` → restore → `actions/upload-pages-artifact` → `actions/deploy-pages`).
- `tools/b64transfer.py` — chunked Base64 transfer/verify/restore helper (Python standard library only).

The demo: a ball pitches toward the batter; tap or click to swing. Built with Unity 6000.3.29f1,
WebGL compression = Gzip with Decompression Fallback enabled (GitHub Pages sends no
Content-Encoding header, so the browser decompresses via the fallback).

No source project, credentials, or license material is included in this repository.

Live demo: https://goooodluck85-ship-it.github.io/muse-unity-demo/

<!-- pages deploy re-run: 2026-12-01 -->
