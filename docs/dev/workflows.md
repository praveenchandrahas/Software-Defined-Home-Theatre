# Reusable workflows and CI

The GitHub Actions logic for every packaged component lives in this repository, in two reusable workflows. Each
component's own `ci.yml` and `release.yml` only call them. Every step they run is a script from the
[packaging kit](packaging-kit.md) or from the component's `scripts/`, so it can be run by hand too.

## How a component calls them

```yaml
jobs:
  ci:
    uses: praveenchandrahas/Software-Defined-Home-Theatre/.github/workflows/component-ci.yml@<full commit SHA>
    with:
      kit_ref: <the same SHA>
      apt_packages: "python3-yaml python3-numpy python3-scipy"
```

The workflow and the kit it checks out are pinned to one full commit of this repository. A change to the kit therefore
reaches a component only when that component's two workflow files are moved to a newer SHA. Today every component is
pinned to `2a7d4b88` (1 November 2026); the kit and the two workflows have not changed since.

| Component | Calls `component-ci` | Calls `component-release` | Package |
|---|---|---|---|
| linux-theater-dsp | yes | yes | `linux-theater-dsp` |
| Roomtone | yes | yes | `roomtone` |
| seekthumbs | yes | yes | `seekthumbs` |
| mpv-shelf | yes | yes | `mpv-shelf` |
| mpv-object-audio | yes | yes | `mpv-object-audio` |
| Foyer | yes (as its `package` job, beside its own tests) | yes | `foyer` |
| Spatial-Lab | no: its own `test.yml`, and `tools/build-deb.sh` | no | `spatial-lab` |
| mpv-3d-framepacking | no | no | none |

## `component-ci.yml`

Inputs: `kit_ref` (required) and `apt_packages` (Ubuntu packages the tests need).

| Job | Runs on | Steps |
|---|---|---|
| `test` | `ubuntu-24.04`, and `ubuntu-22.04` as *informational* (it may fail without failing the run) | check out the repository and the kit (into `.sdht-kit`); install shellcheck and `apt_packages`; `fetch-deps.sh --mode main` (for tests that need a sibling; `DEPS_DIR` points at the clones); `ci-lint.sh --severity warning`; `scripts/ci-test.sh` |
| `package` | `ubuntu-24.04`, after `test` | `build-deb.sh`; the packages in `deps.txt` built from `main`; `lintian --fail-on error,warning --pedantic`; `ci-run-clean.sh` with `scripts/ci-smoke.sh`: install in a clean `ubuntu:24.04` container, smoke test, remove, purge, nothing left |

## `component-release.yml`

Inputs: `kit_ref` and `dry_run`. The caller's `release.yml` runs on a `v*` tag, or by hand (`workflow_dispatch`, where
`dry_run` defaults to true), and runs `component-ci` first.

| Job | Does | On a dry run |
|---|---|---|
| `check` | tag, `VERSION` and changelog agree (`check-version.sh`). A run that is not a dry run and not started by a tag is refused: `a real release must be started by a tag push` | runs, without a tag |
| `build` | `release-build.sh`: built twice and compared, source tarball, `SHA256SUMS`; uploaded as the `release-dist` artifact (kept 14 days) | runs |
| `attest` | build-provenance attestation of every file (keyless, GitHub's OIDC identity). Allowed to fail; the release notes say whether it worked | skipped |
| `publish` | the only job with `contents: write`: `gh release create --verify-tag --prerelease --latest=false` with the notes from `release-notes.sh` | skipped |
| `verify` | downloads the published files and checks them (`verify-release.sh`), checks attestations (a warning if missing), then installs in a clean `ubuntu:24.04`, smoke-tests, removes and purges | checks the build artifact instead |

Nothing here ever marks a release as *latest* or promotes a pre-release. That is done by hand; see the
[release process](../release-process.md).

## This repository's own workflows

| Workflow | When | What |
|---|---|---|
| `ci.yml` | every push to `main` and every pull request | `checks`: `ci-lint.sh`, `actionlint.sh`, `scripts/ci-test.sh`. `package`: fetches the five component packages named in `versions.lock` (from their releases, else built from `main`), builds the `sdht` meta package, lintian, then installs all six in a clean container and runs `scripts/ci-smoke.sh`, removes and purges |
| `release.yml` | a `v*` tag, or by hand with `dry_run` | `check` (version everywhere, including `install.sh` and `versions.lock` through `packaging/check-extra.sh`; lint; tests), `build` (`orchestrate.sh`), `attest`, `publish`, `verify` (also `install.sh --dry-run` against the released files) |
| `docs.yml` | pull requests and pushes to `main` that touch `docs/`, `mkdocs.yml` or the workflow | builds this site with `mkdocs build --strict`; deploys to GitHub Pages only from `main` |
| `film2.yml`, `film2-scout.yml`, `film2-orbit-scout.yml` | `film2.yml`: a change to `film2/render.json`, or by hand; the scouts: by hand only | render film II on GitHub's runners and find stock material for it; results are short-lived artifacts. Not part of the theatre's software |

## Hardening, in the CI and release workflows

- `permissions: contents: read` at the top; raised only for one job (`contents: write` to publish; `id-token` and
  `attestations` to attest).
- Third-party actions pinned to full commit SHAs with the version in a comment. `.github/dependabot.yml` proposes
  updates weekly as pull requests; nothing is merged automatically.
- No secrets: only the workflow's own `GITHUB_TOKEN`. No `pull_request_target`, no self-hosted runners.
  Checkouts use `persist-credentials: false`.
- A concurrency group `release` (never cancelled) so two releases cannot race; CI runs of the same ref cancel the
  older one.
- Timeouts on every job of `ci`, `release` and the two reusable workflows; `fail-fast: false` on matrices.

## What green means

The package builds reproducibly, passes shellcheck, lintian and the repository's simulated tests, installs on a
clean Ubuntu 24.04, passes a smoke test from the installed paths, and removes without a trace. None of it runs with
audio hardware, a PipeWire daemon or CamillaDSP. Green says nothing about a real room; what was checked there is in
[Status](../status.md).
