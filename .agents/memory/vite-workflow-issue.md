---
name: Vite dev server in artifact workflows
description: Vite exits immediately in Replit artifact-managed workflows; the workaround is to serve the built output from FastAPI.
---

## The Rule

Do NOT try to run a Vite dev server as an artifact-managed workflow in this project. It will always fail with "DIDNT_OPEN_A_PORT" even though Vite starts correctly.

## Why

Every approach fails: direct `pnpm run dev`, `bash -c '... exec ... vite'`, `tail -f /dev/null | vite`, `nohup`. Vite starts and prints "ready in Xms" but the workflow system never detects port 5173 or 3000 (`openPorts: null`). The workflow manager then sends SIGTERM after its timeout, killing Vite. Direct port access from bash also returns connection-refused (must use proxy at localhost:80).

## How to Apply

Serve the React frontend from the existing FastAPI backend instead:
1. Build: `PORT=3000 BASE_PATH=/ pnpm --filter @workspace/manga-frontend run build`
2. FastAPI `main.py` has a `/{full_path:path}` catch-all that serves files from `artifacts/manga-frontend/dist/public/`; falls back to `index.html` for SPA routing
3. `artifacts/manga-frontend/.replit-artifact/artifact.toml` uses `localPort = 8080` (same as api-server)
4. Rebuild and restart api-server workflow after any frontend changes

The manga-frontend artifact-managed workflow (`artifacts/manga-frontend: web`) will stay in FAILED state — that is expected and harmless; the app is served by the api-server workflow.
