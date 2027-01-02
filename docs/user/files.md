# Files, ports and services

Where each part keeps its settings and data, which local addresses it answers on, and what runs as a service. Paths
are the defaults; most can be changed (the variable is given where there is one).

## Who listens where

Every page and service below answers on `127.0.0.1` only (this computer), unless noted.

| Address | Who | Notes |
|---|---|---|
| `http://127.0.0.1:8765` | Roomtone's `theater-ctld`, the status and control page | `THEATER_CTL_PORT`. The address cannot be changed. Changes need its write token (below) |
| `http://127.0.0.1:8686` | Foyer | `port` in `foyer.ini`; `bind` can open it to a network, with no password |
| `http://127.0.0.1:8780` | Spatial-Lab | `port` in `~/.config/spatial-lab/config.yml`; the address cannot be changed |
| `http://127.0.0.1:8781` | `seekthumbs serve` | tries the next ports up to 8800 if taken; each start prints a one-time token in the address |
| `127.0.0.1:1234` | CamillaDSP's websocket, if you gave it `-p 1234 -a 127.0.0.1` | read by theater-ctld for levels, load and clipping (`THEATER_CAMILLA_WS`) |
| `$XDG_RUNTIME_DIR/theater-mpv.sock` | the player's IPC socket, opened by `mpv-object-audio` and `mpv-object-audio-3d` | read by the router and Foyer (`THEATER_MPV_SOCK`) |

!!! warning "Two servers share port 8765 by default"
    Roomtone's separate results page, `autocal-web` (installed with pipx, not by the packages), also defaults to port
    8765. Run it with `--port` if theater-ctld is running.

## Services

All are **user** services (`systemctl --user`); no package enables one at install time.

| Unit | From | Enabled by | Runs |
|---|---|---|---|
| `camilladsp.service` | you (from `/usr/share/doc/linux-theater-dsp/examples/`) | you | CamillaDSP with `~/.config/camilladsp/config.yml` |
| `theater-router.service` | linux-theater-dsp | `theater-setup install` | `theater-route daemon`, the router; wants `camilladsp.service` |
| `theater-upmix.service` | linux-theater-dsp | nobody: the router starts and stops it | the adaptive stereo upmix engine |
| `theater-ctld.service` | roomtone | `roomtone-setup install` | the status page; after the router |
| `seekthumbs.service` | seekthumbs | `seekthumbs-setup install --service` | `seekthumbs watch`, at low priority; only if `~/.config/seekthumbs/config.ini` exists |
| `foyer.service` | Foyer (written to `~/.config/systemd/user`) | `foyer service` | the Foyer server; see [Foyer's docs](https://praveenchandrahas.github.io/foyer/) |

Logs: `journalctl --user -u <unit> -n 50 --no-pager`.

## Settings you edit

| File | Read by | What |
|---|---|---|
| `~/.config/roomtone/layout.yml` (`ROOMTONE_LAYOUT`) | the router, `theater-set-eq`, autocal, theater-ctld | the speakers, the interface and its port names; written by `roomtone-layout` and the Layout page, with dated backups |
| `~/.config/systemd/user/camilladsp.service` | systemd | how CamillaDSP is started |
| `~/.config/seekthumbs/config.ini` | seekthumbs (`[seekthumbs]`), mpv-shelf's `shelf-index` (`[shelf]`, falling back to `[seekthumbs]`) | the library, the thumbnail store, a TMDB key for mpv-shelf |
| `~/.config/mpv-object-audio/` | the player and the 3D player | the player's own mpv folder: `input.conf`, `scripts/`, `script-opts/` (copied once from `~/.config/mpv` at install) |
| `~/.config/mpv/` | plain mpv | mpv-shelf is installed here as well |
| `~/.config/omniphony/config.yaml` | Omniphony's engine; read (never written) by the router and Foyer | the renderer's speaker layout |
| `~/.config/foyer/foyer.ini` | Foyer | [every setting](https://praveenchandrahas.github.io/foyer/) |
| `~/.config/spatial-lab/config.yml` | Spatial-Lab | the level ceiling and its port |

## What the parts write

| Path | Written by | What |
|---|---|---|
| `~/.config/camilladsp/config.yml` | `theater-set-eq`, `autocal apply` | the active CamillaDSP configuration; its first line names the profile |
| `~/.config/camilladsp/room.json` | `autocal apply` | the measured correction; `theater-set-eq` applies it whenever it exists (`--no-room` ignores it) |
| `~/.local/state/theater/` | the router, theater-ctld | the switch (`eq`), `profile-mode`, the flavours, `engine`; `ctl-token`, theater-ctld's write token (mode 600) |
| `~/.local/share/roomtone/runs/` | autocal | one folder per run: results, report, proposals, raw recordings |
| `~/.local/share/autocal/backups/` | `autocal apply` | what was live before each apply, and the trial |
| `~/.local/opt/mpv-object-audio/` | `mpv-object-audio-install` | the player, engine and bridges; `previous/` is the version before |
| `~/.cache/mpv-object-audio/` | the player | the disk cache for films on a network mount or a web address |
| the thumbnail store (`store=`) | seekthumbs | one `index.json` and `thumbs.pack` per film |
| `~/.local/share/mpv-shelf/` | mpv-shelf | the catalogue, posters and `history.json`, which Foyer reads for Continue Watching |
| `~/.local/share/foyer/`, `~/.cache/foyer/` | Foyer | its state and what it works out |

Uninstalling the packages leaves all of these alone; [Packages](../packaging.md#uninstall) says what to delete by hand.

## Secrets

Nothing in the theatre needs an account, except what you choose to give it: a TMDB key (mpv-shelf, Foyer), a
Real-Debrid token for seekthumbs (`RD_API_TOKEN`), and Foyer's optional keys. Keep them in files only you can read.
theater-ctld's write token never leaves this computer; Foyer reads it from its file for each switch.
