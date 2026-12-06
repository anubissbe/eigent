# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Read `AGENTS.md` first.** It is binding: UI work requires reading
`docs/design-system/design.md` completely; terminology work requires reading
`docs/product-terminology.md` completely (and both when a change touches both).

## What this is

Eigent is an open-source multi-agent "Cowork" desktop app built on CAMEL-AI.
Three codebases live in one repo:

| Path | What | Stack |
| ---- | ---- | ----- |
| `src/` + `electron/` | Desktop/web frontend | React, TypeScript, Vite, Electron, Zustand, Tailwind 4, Radix |
| `backend/` | "Brain": local agent runtime API, spawned by Electron | Python 3.11, FastAPI, uv, CAMEL |
| `server/` | Optional fully-local account/config/history server (replaces Eigent cloud) | Python 3.12, FastAPI, PostgreSQL, Alembic, Celery, Docker |

## Commands

Frontend (repo root, Node 18–22):

```bash
npm install
npm run dev                  # Electron + Vite dev (port 7777); connects to Eigent cloud unless server/ is set up
npm run dev:web              # browser-only build (vite.config.web.ts)
npm run type-check           # tsc -p tsconfig.build.json --noEmit
npm run lint                 # eslint + design-token usage check
npm test                     # vitest (jsdom); includes test/** and src/**/*.test.*
npx vitest run path/to/file.test.ts      # single test file
npx vitest run path/to/file.test.ts -t "name"   # single test
npm run check:design-tokens  # theme, token usage, icon usage, retired axes, CSS standard
npm run generate:design-tokens           # after editing token sources; never hand-edit src/style/generated
npm run check:i18n           # locale parity + source usage, when localized copy changes
bash scripts/check-electron-access.sh    # only src/host/createHost.ts may touch window.electronAPI/ipcRenderer
```

Electron e2e tests (`test/e2e/**`) are excluded from `npm test`; run them via
`npm run test:preview-browser`, `test:stream-relay`, `test:terminal-scrollback`.

Backend (`cd backend`):

```bash
uv sync
uv run uvicorn main:api --port 5001      # or: uv run python main.py (standalone)
uv run pytest tests/app -v               # what CI runs
uv run pytest tests/app/path/test_x.py::test_name
python -B tests/run_isolated.py --fast-test-mode <tests>   # mock suites with temp $HOME and network disabled
```

pytest options: `--fast-test-mode` (no LLM inference), `--default-test-mode`,
`--full-test-mode`. Ruff (line length 79, Google Python style) is the Python
linter/formatter. If `uv run` hangs, remove `uv_installing.lock`/`uv_installed.lock`
or call `.venv/bin/python` directly. Standalone env vars (`EIGENT_BRAIN_PORT`,
`EIGENT_WORKSPACE`, `EIGENT_HANDS_*`, …) are documented in `backend/README.md`.

`server/`: see `server/README_EN.md` (Docker Compose).

CI, desktop releases and runners (git.euraika.net): see `docs/gitlab-ci.md`.

## Architecture

**Process model.** Electron main (`electron/main/index.ts`, `init.ts`) finds a
free port from 5001 and spawns the backend with uvicorn (`main:api`), using the
backend venv directly when present. The renderer talks to the Brain only over
HTTP + SSE (`src/api/http.ts`, `src/api/brain.ts`, stream relay in
`electron/main/brainStreamRelay.ts`); there is no IPC fallback for Brain calls.
Electron IPC is reserved for native concerns (files, terminal/node-pty, windows,
updates, secrets, webviews).

**Desktop vs. web.** The renderer runs both in Electron and in a plain browser.
All Electron access goes through the host abstraction in `src/host/`
(`createHost.ts` is the single allowed access point, enforced by CI) and
platform clients in `src/client/{desktop,web}`.

**Frontend layout.** `src/pages` (routes) → `src/components/<Feature>`
(feature surfaces) built on primitives in `src/components/ui`. State is
Zustand stores in `src/store` (chat, project, space, session, run/event
projection stores). `src/service` holds Brain API wrappers and event
reconciliation logic. Design tokens: sources in `src/style/tokens`, generated
output in `src/style/generated`.

**Backend layout.** `backend/main.py` builds the FastAPI app;
`app/router.py` explicitly registers every controller from `app/controller`
(add new routers there). Agents are CAMEL-based (`app/agent`, e.g.
`ListenChatAgent`, toolkit/MCP loading). Other subsystems: `app/hands`
(capability gating for terminal/browser/filesystem/MCP per deployment type,
local or `RemoteHands`), `app/memory` + `app/lightweight_memory` (durable
project context and memory), `app/run_*` (run journal, runtime, sync, policy),
`app/workspace_*` (workspace config, git, bundles), `app/remote_sub_agent`
(external agent providers), `app/permission_policy`, `app/channels`.
Backend i18n uses fastapi-babel (`backend/lang`, `messages.pot`).

**Terminology trap.** The UI says **Space → Session → Task**; the backend says
**Space → Project → Task**. "Session" in UI code means backend `Project`
(`project_id`, `projectsBySpaceId`, `new-project` routes). Never rename backend
identifiers, routes, events, translation keys or persisted keys to match UI
wording; see `docs/product-terminology.md`.

## Conventions

- Source files carry an Apache license header; `licenses/update_license.js`
  adds it via lint-staged on commit.
- Commit messages use conventional prefixes (`feat:`, `fix:`, `chore:`, `test:` …).
- Backend pre-commit blocks commits directly to `main`.
- CONTRIBUTING.md requires human-verified testing evidence (screenshots,
  recordings or test logs) in every PR.
