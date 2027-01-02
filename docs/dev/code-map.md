# Code map

This repository holds no part of the audio path. It holds what ties the other repositories together (the installer,
the meta package, the packaging kit and the shared workflows), read-only checks of a running rig, the figure
generators for the records, and the source of two showcase films. One line per file, from each file's own header.

## The installer and the meta package

| File | What it is |
|---|---|
| `install.sh` | The one-script installer of a release: downloads `SHA256SUMS` and `versions.lock`, then every package of the same release, checks each against `SHA256SUMS`, runs one `sudo apt-get install`, installs CamillaDSP from its official release after checking the pinned sha256, and only checks for the player stack. `--dry-run`, `--yes`, `--no-camilladsp`, `--camilla-dir`, `--release`, `--keep` |
| `versions.lock` | The component versions of one release: `deb` lines (name, version, file, sha256, repository) and an `external` line for CamillaDSP, tab-separated, plus `sdht_version=` |
| `VERSION` | This repository's release version |
| `RELEASES.md` | The release notes history; the changelog the kit reads for this repository |
| `CHANGELOG.md` | The day-by-day build log of the whole project (not read by any script) |
| `packaging/deb.sh` | Defines the `sdht` meta package: `Depends` on the exact versions in `versions.lock`; ships `sdht-setup`, the lock and three documentation pages |
| `packaging/sdht-setup` | Runs the components' per-user setup commands in order (`theater-setup`, `roomtone-setup`, `seekthumbs-setup`, `mpv-shelf-setup`); `install`, `uninstall`, `check`, `--dry-run` |
| `packaging/check-extra.sh` | Extra release checks: `install.sh`'s `RELEASE=` and `versions.lock`'s `sdht_version` match `VERSION`; no `PENDING` checksum; at least five components |
| `packaging/kit/` | The shared packaging kit, used by every component: see [The packaging kit](packaging-kit.md) |

## Scripts

| File | What it is |
|---|---|
| `scripts/clone-all.sh [FOLDER]` | Clones, or fast-forwards, every repository side by side (default: next to this one). Folder names matter: see [Working across the repositories](workspace.md) |
| `scripts/test-all.sh` | Runs `tests/run.sh` of every sibling repository it finds |
| `scripts/check-installed.sh [--diff]` | Read-only: compares the **hand-installed** copies (from the repositories' own installers: `~/.local/bin`, theater-ctld's page, the mpv scripts) with the repository copies and prints the command that would update each. Exit 0 when all are identical. It does not look at packaged files |
| `scripts/preflight` | Health report of the rig (system, tools, installed copies, the player stack, services, the USB interface, routing, graph health). It plays nothing and changes nothing; the report is also saved as `~/theater-preflight-<time>.txt`. Modes: `playing` (run while a film plays), `capture SOURCE [S]`, `--tests`, and `compare FILE`, which is **not** read-only: it runs both players for 12 s each, muted |
| `scripts/collect-versions.sh [--redact] [-o FILE]` | Read-only: collects versions and configuration into one Markdown report, for the records |
| `scripts/capture-pins.sh` | Read-only: prints sha256, size and version of the installed player parts, for [the rebuild checklist](../rebuild-checklist.md#pins-recorded-on-the-rig) |
| `scripts/github-topics.sh [--apply]` | Sets GitHub topics on seven repositories (dry run unless `--apply`) |
| `scripts/ci-test.sh` | This repository's tests (see [Testing](testing.md)) |
| `scripts/ci-smoke.sh` | The smoke test of the installed meta package and the five components, run in CI's clean container |

## Tests

| File | Tests |
|---|---|
| `tests/test_install.sh` | `install.sh` against a fake release (`file://`) with a stand-in apt and sudo: the dry run fetches only two files, a tampered package stops everything before apt, a lock that disagrees with `SHA256SUMS` stops it, a non-https address is refused |
| `tests/test_kit.sh` | The kit on a tiny synthetic repository: byte-identical builds, `root:root`, sorted lists, the Debian changelog, `check-version.sh` catching every mismatch, `release-build.sh`, the release notes' caveats |
| `tests/test_check_installed.sh` | `check-installed.sh` in a throw-away home: identical, differs, missing, no-repo, comment-only differences, and that it changes no file |

## Figures and diagrams

Each draws into `docs/graphs/` or `docs/img/`; none reads the rig. They need matplotlib (numpy and scipy for some).

| File | Draws |
|---|---|
| `tools/make-graphs.py` | Every graph in `docs/graphs/` that the recorded numbers give |
| `tools/make-recording-graphs.py` | The graphs that need the raw recordings (not in the repository); each figure only if its inputs are passed |
| `tools/make-verification-figures.py` | The README's summary figures, from the numbers in `status.md`, `alignment.md` and linux-theater-dsp's upmix test |
| `tools/make-resource-graphs.py` | Figures 21 to 23, from numbers typed in from the resource-log summaries |
| `tools/make-resource-timeseries.py` | Figures 24 to 27, from the slimmed run data in `docs/data/` |
| `tools/make-architecture-diagram.py` | `docs/img/architecture.svg` and `.png` |
| `tools/make-system-overview.py` | `docs/img/system-overview.svg` and `.png` |
| `tools/make-ecosystem-map.py` | `docs/img/ecosystem-map.svg` and `.png`: every component in the repository that holds it |
| `tools/build-writeup-page.py OUT.html` | A single HTML file of the [technical write-up](../technical-writeup.md), images embedded |

## The films

Not part of the theatre's software; kept here as its showreel.

| Folder | What it is |
|---|---|
| `intro/` | "A file becomes a room", an 85 second cinematic generated from one score: `score.py` (the score), `audio.py` (sounds panned to 5.1.2), `vbap.py` (copied from Spatial-Lab), `video.py` (HDR10 and SDR picture), `voice.py` (the voice-over, Kokoro-82M), `testfile.py` (a short rig check), `build.sh`, `get-voice-model.sh`. See [The intro film](../intro.md) |
| `film2/` | *Wavefront: One Drop*: `timeline.py` (the single timeline), `plan.py` (render jobs for CI), `assemble.py` (frames, stock and mix into HDR10 and SDR files), and `blender/`, `cloud/`, `sound/`, `eac3/`, `rig/`, `tools/`. Rendered by `.github/workflows/film2.yml` |

## The site

`docs/` is this site (MkDocs Material, `mkdocs.yml`); `docs/graphs/`, `docs/img/` and `docs/data/` hold the figures
and the run data they are drawn from.
