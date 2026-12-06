# GitLab CI, releases and runners

This repository is built on git.euraika.net (`euraika/euraika-eigent`,
project 281) by `.gitlab-ci.yml`. It is a port of the upstream GitHub
workflows in `.github/workflows/`, which do not run here.

## When pipelines run

| Trigger | What runs |
| ------- | --------- |
| Merge request | Tests, `server-image-mr` (when `server/` or the CI file changes), group policy jobs |
| Push to `main` | Tests, `server-image-main` (when `server/` changes), group policy jobs |
| Tag `vX.Y.Z` | Tests, desktop release builds, `publish-release` |
| `RELEASE_DRY_RUN=true` | Tests, Linux and Windows release builds without upload or release |

A branch push with an open merge request runs no separate branch pipeline.

## Jobs

- `frontend-guardrails`: type-check, Electron access check, design-token
  checks, the changed-file format and vitest checks (merge requests only), and
  the ChatBox rollback suite.
- `backend-tests`: `uv run pytest tests/app` in `backend/`, as a non-root user
  (the git authorization tests rely on file permissions that root ignores).
- `server-image-mr` / `server-image-main`: build the `server/` image with
  kaniko (the runners have no Docker daemon). `main` pushes
  `registry/server:<sha>` and `:main` and writes `server-image.txt`
  (`<image>:<sha>@<digest>`). The onprem deployment in
  `infrastructure-platform` (`gitops/onprem/apps/eigent-server`) pins that
  sha and digest.
- `release-linux`, `release-macos`, `release-windows`: build the desktop app
  and upload the installers to the generic package registry
  (`packages/generic/eigent/<tag>`).
- `publish-release`: creates the GitLab Release with links to the uploaded
  files. It needs all three release builds.

The group policy injects `verify-pipeline-integrity`, `aikido-delta-gate`,
`duo-adversarial-review`, SAST, secret detection and dependency scanning.
They are not in `.gitlab-ci.yml`.

## Releases

Push a tag `vX.Y.Z` on `main`. Each platform build uploads its files and
`publish-release` creates the release.

| Platform | Runner tags | Output |
| -------- | ----------- | ------ |
| Linux | `nvme` (docker, `node:20-bookworm`) | AppImage |
| macOS arm64 | `macos` (shell) | dmg, zip |
| Windows x64 | `windows`, `shell` (PowerShell) | NSIS `.exe` |

Each build also uploads its `.blockmap` and `latest*.yml` files.

To test the Linux and Windows builds without a tag, run a pipeline on any
branch with the variable `RELEASE_DRY_RUN=true`. From the UI, go to
Build → Pipelines → Run pipeline. From the API:

```bash
echo '{"ref":"<branch>","variables":[{"key":"RELEASE_DRY_RUN","value":"true"}]}' \
  | glab api -X POST projects/281/pipeline -H "Content-Type: application/json" --input -
```

macOS is left out of the dry run because its runner is a laptop that is not
always online.

Optional CI/CD variables:

- `VITE_*`: the endpoints baked into the build.
- `CSC_LINK`, `CSC_KEY_PASSWORD`, `APPLE_ID`, `APPLE_APP_SPECIFIC_PASSWORD`
  and `APPLE_TEAM_ID`: needed for a signed and notarized macOS build.

Without these variables, electron-builder produces unsigned builds.
Auto-update (`publish` in `electron-builder.json`) still points to the
upstream GitHub releases.

## Runners

| Runner | Scope | Executor | Used by |
| ------ | ----- | -------- | ------- |
| `nvme` pool | instance / group | docker / k8s | tests, image builds, Linux release |
| `git-runner-win-shell` (112) | group `euraika` | shell (PowerShell) | Windows release |
| `bert-macbook-m5pro` (114) | project 281 only | shell | macOS release |

The macOS runner is a project runner, not a group runner, because jobs run
on the laptop without isolation. It runs one job at a time. To set it up on
another Mac:

```bash
brew install gitlab-runner node@22   # keg-only; the project needs Node 18–22
# Create the runner in GitLab (project 281, tag "macos", run untagged off), then:
gitlab-runner register --non-interactive --url https://git.euraika.net \
  --token <runner token> --executor shell --name <name> \
  --env "PATH=/opt/homebrew/opt/node@22/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
brew services start gitlab-runner    # LaunchAgent: runs as the logged-in user
```

The `PATH` set at registration gives jobs Node 22 without changing the
user's default `node`. The Mac also needs Xcode, `uv` and `git`; `bun` is
installed by the job. The config lives in `~/.gitlab-runner/config.toml`.
To stop the runner, run `brew services stop gitlab-runner`. A tag release
waits in `publish-release` until the macOS build has run.

The Windows job needs only git on the runner. It downloads a pinned,
checksum-verified Node (`NODE_VERSION`) into `TEMP` and installs `uv` and
`bun` when they are missing.

Do not push to a branch while its dry run is running. The push starts a new
pipeline, and auto-cancel of redundant pipelines cancels the dry run.

## Aikido baseline

`aikido-delta-gate` fails on high or critical findings first seen after the
baseline. `.aikido/baseline.json` lists the findings that already existed
when the repository was imported from upstream. Each entry is an object with
an `id`. Dependency findings also carry `rule` (the CVE) and `path` (the
lockfile), so that they stay baselined when Aikido assigns them a new ID.
Remove entries once they are fixed. Never add a new finding to the baseline
to get a merge through.
