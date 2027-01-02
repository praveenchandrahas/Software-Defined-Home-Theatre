# Commands

Every command the theatre's packages put on your `PATH`, by package. Each prints its options with `--help` (or
`-h`), and the packaged ones have a manual page. Commands that change something for your user have `--dry-run`.

## sdht (this repository)

| Command | Does |
|---|---|
| `sdht-setup [--dry-run] install` | runs `theater-setup`, `roomtone-setup`, `seekthumbs-setup` and `mpv-shelf-setup` `install` in that order |
| `sdht-setup [--dry-run] uninstall` | the same, undone, in reverse order; your data stays |
| `sdht-setup check` | reports each component's setup, hand-installed copies that hide packaged ones, CamillaDSP and the player stack |

From a checkout only (not packaged):

| Command | Does |
|---|---|
| `install.sh [--dry-run] [--yes] [--no-camilladsp] [--camilla-dir DIR] [--release TAG] [--keep]` | installs a release: see [Install](install.md) |
| `scripts/preflight` | read-only health report of the rig; `playing` while a film plays; `capture SOURCE [S]` for a digital input; `--tests`; `compare FILE` runs both players muted for 12 s each (**not** read-only) |
| `scripts/check-installed.sh [--diff]` | read-only: hand-installed copies against the repositories |
| `scripts/clone-all.sh [FOLDER]` | clone or fast-forward every repository side by side |
| `scripts/test-all.sh` | every sibling's test suite (see [Testing](../dev/testing.md) before running it on the rig) |
| `scripts/collect-versions.sh [--redact] [-o FILE]`, `scripts/capture-pins.sh` | read-only version and checksum reports for the records |

## linux-theater-dsp

| Command | Does |
|---|---|
| `eq` or `eq status [--json]` | the switch, the services, the profile, and how the player is routed |
| `eq on`, `eq off`, `eq toggle` | the room correction on, bypassed, flipped |
| `eq mode [auto\|film\|stereo\|bed]` | hold one profile, or let the router choose (`auto`); without a value, show it |
| `eq flavour stereo voice\|balanced\|wide`, `eq flavour bed subtle\|balanced\|wide` | how the upmixes spread sound |
| `eq engine [on\|off]` | the adaptive stereo upmix, or the fixed matrix |
| `eq source` | what the player reports over its IPC socket and how it is classified |
| `eq prepare FILE`, `eq ensure` | used by the player wrapper: switch the profile for a file before it plays; start CamillaDSP and the router if they are down |
| `theater-route daemon` | the router itself (run by `theater-router.service`) |
| `theater-set-eq [--set=NAME] [--align[=bed]] [--heights] [--heights-tone] [--upmix=KIND[:FLAVOUR]] [--default] [--dry] ...` | write and load the CamillaDSP configuration; no options = the standing profile. See [Presets](../runbook.md#presets) |
| `roomtone-layout [--show\|--validate\|--presets\|--init PRESET\|--detect [--device D] [--write]] [--file F]` | the speaker layout file |
| `theater-setup [--dry-run] install\|uninstall\|check` | enable the router for your user; undo; report |

## roomtone

| Command | Does |
|---|---|
| `autocal check\|run\|mic\|report RUN\|apply RUN\|keep\|rollback\|verify RUN\|identify SPEAKER` | measure, propose, apply with a trial, undo; `--simulate` and `--dry` play nothing |
| `theater-ctld` | the status and control page (run by `theater-ctld.service`); `--print-token` prints its write token |
| `roomtone-setup [--dry-run] install [--overlay] [--bindings]\|uninstall\|check` | enable the status page; with `--overlay`, the mpv overlay; with `--bindings`, its <kbd>c</kbd> key |

## mpv-object-audio

| Command | Does |
|---|---|
| `mpv-object-audio [mpv options] FILE` | play; `--oa-check` (silent test of the engine and bridges), `--oa-info`, `--3d`, `--2d` |
| `mpv-object-audio-install [--dry-run] [install\|update\|status\|deps\|remove]` | the player stack in your home folder |

## seekthumbs

| Command | Does |
|---|---|
| `seekthumbs plan`, `seekthumbs scan`, `seekthumbs status` | list the films still without thumbnails (opens no film); one pass building them all (`--max-films N` to limit); the store's size and largest entries |
| `seekthumbs probe FILE`, `seekthumbs build FILE` | time a few seeks and write nothing; build one film now |
| `seekthumbs refine [--dry-run]`, `seekthumbs verify [--deep]`, `seekthumbs prune [--yes]` | fill in a finer interval; check the store; list (with `--yes`, delete) thumbnails of films that are gone, refused if the library looks unmounted |
| `seekthumbs watch` | the background builder (run by `seekthumbs.service`) |
| `seekthumbs serve [--port N]` | the local page, `http://127.0.0.1:8781/` with a one-time token |
| `seekthumbs live URL` | thumbnails for a stream while it plays (the viewer starts it with `--live`) |
| `seekthumbs install-viewer [--mpv-config-dir DIR] [--on-play] [--live]` | the seek-bar viewer |
| `seekthumbs-setup [--dry-run] install [--on-play] [--live] [--service]\|uninstall\|check` | the viewer and, with `--service`, the background builder |

## mpv-shelf

| Command | Does |
|---|---|
| `shelf-index [scan\|plan\|status]` | list the library and fetch posters (the browser starts it when its catalogue is old) |
| `mpv-shelf-setup [--dry-run] install\|uninstall\|check` | install the browser into mpv and bind <kbd>Ctrl</kbd>+<kbd>b</kbd> |

## Separate packages

| Command | Does |
|---|---|
| `foyer open\|start\|restart\|stop\|status\|logs\|service` | Foyer, the library in the browser: [its commands](https://praveenchandrahas.github.io/foyer/) |
| `spatial-lab check\|serve\|render\|set-ceiling DB` | Spatial-Lab: what it sees; the page and engine (`http://127.0.0.1:8780`); an offline render; the level ceiling |
| `mpv-object-audio-3d FILE-or-DISC` | the 3D player, from its checkout |
