# The packaging kit

Every packaged part of the theatre is built, linted, installed in a clean Ubuntu and released by the same scripts, kept
in this repository under `packaging/kit/`. A component repository holds only what is its own: what goes into its
package, its tests and its smoke test. The same scripts run on a developer's machine and in CI.

## What a component supplies

| File | What it is |
|---|---|
| `VERSION` | `X.Y.Z`, nothing else |
| `CHANGELOG.md` | Newest section first, headed `## [X.Y.Z] - YYYY-MM-DD`. The release is checked against it and the Debian changelog is made from it. (The umbrella uses `RELEASES.md` instead, by setting `CHANGELOG_FILE`.) |
| `LICENSE`, `NOTICE` | Shipped in `/usr/share/doc/<package>/`; `build-deb.sh` fails without them |
| `packaging/deb.sh` | The package definition, sourced by `build-deb.sh` (below) |
| `packaging/deps.txt` | Optional. One `<repository> <tag>` per line: packages this one needs to be installed and tested (Roomtone lists `linux-theater-dsp v0.1.0`) |
| `packaging/check-extra.sh` | Optional. Extra version checks, called by `check-version.sh` with the version and the repository path |
| `scripts/ci-test.sh` | The full test suite, as CI runs it |
| `scripts/ci-smoke.sh` | The smoke test of the **installed** package, run inside the clean container |
| `.github/workflows/ci.yml`, `release.yml` | Two thin callers of the [reusable workflows](workflows.md) |

### `packaging/deb.sh`

It sets variables and defines one function, `stage`:

| Variable | Meaning |
|---|---|
| `PKG`, `SUMMARY`, `DESCRIPTION` | Required. The package name, its one-line summary and its long description (a line holding only `.` is a paragraph break) |
| `DEPENDS`, `RECOMMENDS`, `SUGGESTS` | Debian relation fields, written as is |
| `HOMEPAGE` | The repository's address |
| `PYDIRS` | Folders where Python byte-code may appear; if set, a `postrm` removes `__pycache__` there on remove and purge |
| `CHANGELOG_FILE` | Default `CHANGELOG.md` |

`stage` copies files into the package tree with these helpers:

| Helper | Does |
|---|---|
| `inst MODE SRC DST` | Install one file from the repository at `DST` |
| `instdir SRC DST` | Install a folder (byte-code left out; executables keep mode 755) |
| `link TARGET DST` | A symbolic link, usually `/usr/bin/<command>` |
| `script DST` | A small script from standard input, mode 755 |
| `pyshebang FILE...` | Rewrite `#!/usr/bin/env python3` to `#!/usr/bin/python3` (the system Python) |
| `manpage CMD "description" ["more"]` | A minimal section-1 manual page |

The umbrella's own `packaging/deb.sh` is a short example: the `sdht` meta package reads its `Depends` from
`versions.lock` and stages `sdht-setup`, the lock and three documentation pages.

## The scripts

| Script | Does |
|---|---|
| `build-deb.sh [--repo DIR] [--out DIR] [--version X.Y.Z]` | Builds one `<pkg>_<version>_all.deb`. Version from `VERSION`. Reproducible: `SOURCE_DATE_EPOCH` defaults to the last commit's time and every file time is clamped to it; owner `root:root`; sorted file lists; fixed xz compression; `LC_ALL=C`, `TZ=UTC`, `umask 022`. Adds `copyright`, `LICENSE`, `NOTICE`, `README.md` and the Debian changelog. Prints the path and its sha256. |
| `changelog2deb.py` | Turns the changelog's `## [X.Y.Z] - date` sections into a Debian changelog; refuses if the newest section is not the version being built |
| `check-version.sh [--repo DIR] [--tag vX.Y.Z]` | The tag (if given), `VERSION` and the changelog's newest section must agree; then runs `packaging/check-extra.sh` if there is one. Prints `VERSION CHECK FAILED: …` and stops otherwise |
| `release-build.sh [--repo DIR] --out DIR [--extra-file F]...` | Builds the package twice (another temp folder, `umask 077`, another locale), fails with `NOT REPRODUCIBLE: the two builds differ` if one byte differs, then writes the source tarball (`git archive`) and `SHA256SUMS` |
| `release-notes.sh [--attest ok\|skipped] [--extra FILE]` | The release notes: the changelog section plus the standing caveats (pre-release, unsigned, what CI proves) |
| `ci-lint.sh [--severity LEVEL]` | shellcheck on every shell script the repository tracks (by extension or `#!` line) and a syntax check of every Python file |
| `ci-run-clean.sh --repo DIR --debs DIR [--smoke PATH] -- DEB...` | Starts `ci-install-test.sh` in a clean `ubuntu:24.04`: a Docker container, or with `--chroot BASEDIR` a throw-away copy of a debootstrap tree (needs root) |
| `ci-install-test.sh` | Inside the clean system, as root: installs the dependencies first, then the packages; runs the smoke test from the installed paths; fails if anything appeared under `/etc`, `/root`, `/home`, `/opt`, `/usr/local`, `/srv` or `/var/lib/systemd`, or if a maintainer script mentions `systemctl`, CamillaDSP, PipeWire or a home folder; then `apt-get remove` and `dpkg --purge`, and fails if any file is left |
| `fetch-deps.sh --out DIR --mode main\|release` | The packages named in `packaging/deps.txt`: built from their `main` branch (CI) or downloaded from their release and checked against its `SHA256SUMS` |
| `fetch-components.sh --out DIR` | Umbrella only: every package in `versions.lock`, from its release if it exists, otherwise built from `main` |
| `orchestrate.sh --out DIR [--local-debs DIR]` | Umbrella only: checks that every component release in `versions.lock` exists and that its `.deb` has the pinned sha256 (and matches that release's own `SHA256SUMS`), builds the meta package twice, and assembles the release folder with `install.sh` and `versions.lock` |
| `update-lock.sh repo=tag...` | Umbrella only: rewrites the `deb` lines of `versions.lock` from the real component releases (download, check, record version and sha256); keeps `sdht_version` and the `external` lines |
| `verify-release.sh OWNER/REPO TAG DIR` | Downloads a published release and checks every file against its `SHA256SUMS`, and that no file is left out of it |
| `actionlint.sh [--repo DIR]` | Downloads actionlint 1.7.9 (sha256 pinned in the script) into a cache folder and lints every workflow |

## Build a package locally

From a component checkout, with this repository beside it:

```bash
bash ../Software-Defined-Home-Theatre/packaging/kit/build-deb.sh --out /tmp/dist
bash ../Software-Defined-Home-Theatre/packaging/kit/check-version.sh
bash ../Software-Defined-Home-Theatre/packaging/kit/ci-lint.sh
```

Building needs `dpkg-deb`, `git` and `python3`; linting needs `shellcheck`. Building writes only into the output folder
and a temporary folder. The clean-install test needs Docker (or root and a debootstrap tree), so it is usually left to CI.

## The rules the kit enforces

- **Nothing happens at install time.** No package enables or starts a service, writes into a home folder, or touches
  CamillaDSP or PipeWire configuration. The only maintainer script is the byte-code `postrm`. Per-user setup is a
  separate command each package ships (`theater-setup`, `roomtone-setup`, ...), with `--dry-run`.
- **Files under `/usr` only**: commands in `/usr/bin`, code in `/usr/lib/<package>`, user units in
  `/usr/lib/systemd/user`, documentation in `/usr/share/doc/<package>`.
- **`Architecture: all`.** Shell, Python and Lua; nothing compiled.
- **Remove and purge leave nothing.** Checked in the clean container on every CI run.
- **Reproducible.** The release builds twice and compares.

## Adding a new component

1. Add the files in [What a component supplies](#what-a-component-supplies); copy `ci.yml` and `release.yml` from a
   sibling (for example linux-theater-dsp), keeping the pinned SHA of this repository.
2. Run `build-deb.sh` and `ci-lint.sh` locally; push and let `ci.yml` run the clean install.
3. If it should be installed by `install.sh`, add it to `versions.lock` after its first release
   (`update-lock.sh`), to `sdht-setup`'s order if it has a setup command, and to `scripts/ci-smoke.sh`'s command
   list. Note that `packaging/check-extra.sh` insists on at least five `deb` lines. Foyer and Spatial-Lab are not in the
   lock: they are separate downloads.
