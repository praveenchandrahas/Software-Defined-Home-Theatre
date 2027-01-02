# Testing

Nothing in any test suite needs audio hardware, a running PipeWire, CamillaDSP, a film library or the network. What a
real room does is checked by a person in the room, and written down in [Status](../status.md).

## This repository

```bash
bash scripts/ci-test.sh          # everything below; needs bash, python3, git and dpkg-deb
bash packaging/kit/ci-lint.sh    # shellcheck (needs shellcheck) and a Python syntax check
bash packaging/kit/actionlint.sh # lints the workflows (downloads a pinned actionlint once)
```

`scripts/ci-test.sh` runs:

| Test | Checks | Stands in for |
|---|---|---|
| `bash -n` | every shell script parses | |
| `tests/test_check_installed.sh` | identical, differs, missing and no-repo copies are reported; `--diff`; a comment-only difference is labelled; running it changes no file | a throw-away workspace and `~/.local/bin` |
| `tests/test_install.sh` | the dry run fetches only two files; a good release reaches apt with exactly the listed packages; a tampered package, or a lock that disagrees with `SHA256SUMS`, stops it before apt; a non-https address is refused; no `eval`, no pipe into a shell | a release folder on `file://`, `apt-get` and `sudo` |
| `tests/test_kit.sh` | two builds (other folder, file times, umask) are byte-identical; another `SOURCE_DATE_EPOCH` changes the bytes; `root:root`; sorted; shebangs; only the byte-code `postrm`; the Debian changelog; `check-version.sh` catches every mismatch; `release-build.sh`; the release notes' caveats | a tiny synthetic repository in a temporary folder |
| Markdown links | every relative link in every `*.md` of the repository points at a file that exists | |

All of it runs in temporary folders and removes them. It touches nothing of a running theatre.

## Every repository at once

```bash
scripts/test-all.sh
```

It runs `tests/run.sh` of each sibling it finds next to this one (or in `SDHT_WORKSPACE`), and says which it did not
find. The 3D player has no automated tests.

| Repository | `tests/run.sh` runs | Stands in for | Needs |
|---|---|---|---|
| linux-theater-dsp | the router, status, `set-eq.py`, the upmix engine and the layouts | a fake `pw-link` over a JSON graph; `systemctl`, `pw-link` and `camilladsp` shims for `set-eq.py` | PyYAML, numpy, scipy |
| Roomtone | theater-ctld, autocal (analysis, simulation, CLI), the layout copy, the results page | a fake `eq`, fake `pw-play`/`pw-link`/`pactl`, a simulated room | PyYAML, numpy, scipy; lupa for the overlay tests |
| mpv-object-audio | the installer and the disk cache | fake `curl`, `unzip`, `uname`, mpv, `stat`, `df`; a made-up release list | bash |
| seekthumbs | the builder, the viewer, live builds, Real-Debrid | local HTTP servers; a throw-away home | ffmpeg, numpy, lupa (PyAV optional) |
| mpv-shelf | `shelf-index`, the Lua browser, the installer | a fake network; a mocked mpv under lupa | lupa (ffmpeg optional) |
| Spatial-Lab | panning, levels, the engine, the server | temporary config and data folders; no sound card, PipeWire or browser needed | numpy, scipy, aiohttp, PyYAML, pytest |
| Foyer | every module, with `-W error::ResourceWarning` | small socket and HTTP servers for mpv and theater-ctld; fake helpers | Python 3.10+ |

!!! warning "Not every suite is sealed off from the machine it runs on"
    On the theatre itself, don't run `test-all.sh` while a film plays. Roomtone's tests read the real autocal trial
    file in one place, and seekthumbs' tests keep the CPU busy with ffmpeg encodes and look for a running player.
    Run them on a development machine, or when nothing plays. (linux-theater-dsp's router test used to be able to
    start or stop the real `theater-upmix.service`; since January 2027 it stands in for every real program before its
    first check, and a tripwire fails the run if one is reached.)

## What CI runs

| Where | Runs |
|---|---|
| This repository's `ci.yml` | lint, actionlint and `scripts/ci-test.sh`; then the five component packages and the `sdht` meta package installed together in a clean `ubuntu:24.04`, `scripts/ci-smoke.sh`, removed and purged |
| Each component's `ci.yml` | [`component-ci.yml`](workflows.md#component-ciyml): lint and `scripts/ci-test.sh` on Ubuntu 24.04 (and 22.04, informational), then the package built, linted, installed in a clean container, smoke-tested, removed and purged |
| Spatial-Lab's `test.yml` | its tests on Python 3.12 and a syntax check of the page's script |
| `docs.yml`, everywhere | the site built with `mkdocs build --strict` |

This repository's smoke test (`scripts/ci-smoke.sh`) checks, inside the clean container, that every command resolves
to `/usr/bin`, that each installed version is the one in `versions.lock`, that `sdht-setup --dry-run install` would
enable the router and the status page, and that nothing was written into the (throw-away) home folder.

**Green means** the packages build reproducibly, pass their simulated tests, install on a clean Ubuntu 24.04, start
from the installed paths and remove without a trace. **Green does not mean** the sound is right, the routing works
with a real interface, the player renders objects, or anything about a room. That is in [Status](../status.md), with
who checked it and when.

## Writing a test

- Put the stand-in at the edge (the `pw-link` the router runs, the HTTP server Foyer talks to), so the real parsing
  and logic run.
- Use a temporary home, and point `ROOMTONE_LAYOUT` at a file that doesn't exist, as the suites' `run.sh` do, so the
  machine's own layout is never read.
- Never call the real `systemctl`, `pw-link`, `camilladsp` or a player from a test.
- A script that installs or changes something gets a `--dry-run`, and a test that the dry run changes nothing.

## Checking on the real thing

Some things only a person in the room can check: what the speakers play, what the projector shows. Write down what
was checked, when and what was seen in [Status](../status.md), and never claim a check that didn't happen.
`scripts/preflight` (read-only) and `scripts/preflight playing` collect the facts to check against.
