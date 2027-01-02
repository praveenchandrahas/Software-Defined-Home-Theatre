# How it fits together

The theatre has a **signal path**, where sound and picture flow and where every millisecond counts, and a **control
path** beside it, where small programs watch and switch. Only three things are in the signal path: the player,
PipeWire and CamillaDSP. Everything else reads them, and changes them only through a few narrow doors.

```
  SIGNAL PATH
  film file (local disk or network mount)
     │
     ▼
  mpv-object-audio ── mpv + harletty-bridge (decode) + Omniphony engine (render objects to the layout)
     │  PipeWire node "mpv", ports mpv:output_FL … output_SR
     ▼
  PipeWire ──(links made by the router)──► camilladsp-capture ─► CamillaDSP ─► camilladsp-playback
     │                                                                              │
     └──────────── direct links, when EQ is off or CamillaDSP isn't ready ─────────►┤
                                                                                    ▼
                                                             USB interface ─► amplifiers ─► speakers
  picture: the same mpv ─► GPU ─► projector (or mpv-object-audio-3d, through a DRM lease)


  CONTROL PATH
                        eq (you)        mpv-object-audio wrapper (eq ensure / eq prepare FILE)
                           │                      │
                           ▼                      ▼
  layout.yml ──► theater-route daemon ◄── polls pw-link every 0.5 s; asks the player over its IPC socket
                  │        │   └──► theater-set-eq ─► config.yml ─► CamillaDSP (reload, or restart)
                  │        └──► theater-upmix.service (adaptive upmix, started only when needed)
                  ▼
             eq status --json
                  │
                  ▼
  theater-ctld (127.0.0.1:8765) ◄── CamillaDSP websocket (127.0.0.1:1234, read-only queries)
     │   ▲           ▲
     │   │           └── the mpv overlay (GET /v1/status; switches by running eq itself)
     │   └── Foyer (127.0.0.1:8686): status, the level stream, and actions with the write token
     └──► autocal (runs, apply with a 60 s trial) ─► config.yml, room.json

  Beside it: seekthumbs (reads the library; the viewer runs inside mpv), mpv-shelf (inside mpv),
  Spatial-Lab (its own PipeWire stream, straight to the interface or into CamillaDSP).
```

## Who talks to whom, and over what

| From | To | Over | What passes |
|---|---|---|---|
| `mpv-object-audio`, `mpv-object-audio-3d` | the router, Foyer | mpv's JSON IPC socket, `$XDG_RUNTIME_DIR/theater-mpv.sock` (`THEATER_MPV_SOCK`) | the router reads `current-tracks/audio` and `path`; Foyer reads position, pause, volume and tracks, and can seek, pause or stop |
| `mpv-object-audio` | linux-theater-dsp | runs `eq ensure` and `eq prepare FILE` before mpv starts | CamillaDSP and the router are up, and the profile for the file is set before the first second plays |
| the router (`theater-route daemon`) | PipeWire | runs `pw-link` (list, link, unlink) | the links from the player to CamillaDSP, from CamillaDSP to the interface, and from Chrome-like apps into CamillaDSP |
| the router | linux-theater-dsp's `set-eq.py` | runs it with `--default` or `--upmix=KIND:FLAVOUR` | a new profile; the profile in force is read back from the first line of `config.yml` (`# theater-profile: …`) |
| `set-eq.py` | CamillaDSP | writes `~/.config/camilladsp/config.yml`, checks it with `camilladsp -c`, then `systemctl --user kill --signal=HUP` (or a restart) | the configuration |
| the router | systemd | `systemctl --user start/stop theater-upmix.service`; restarts `camilladsp.service` if its capture stalls | |
| `eq` | the router | state files in `~/.local/state/theater/` (`eq`, `profile-mode`, `flavour-stereo`, `flavour-bed`, `engine`) | the switch and the choices; the daemon acts on them within half a second |
| theater-ctld | linux-theater-dsp | runs `eq status --json` (schema 1) and `eq on/off`, `eq mode`, `eq flavour`, `eq engine` | status and actions; it never writes CamillaDSP's configuration itself |
| theater-ctld | CamillaDSP | websocket, `127.0.0.1:1234` (`THEATER_CAMILLA_WS`), whitelisted read-only queries | state, load, clipped samples, peaks and levels |
| browsers, Foyer | theater-ctld | HTTP on `127.0.0.1:8765`: `GET /v1/status`, `/v1/events` and `/v1/levels` (server-sent events, 20 a second, four streams at most); `POST /v1/action` with the header `X-Theater-Token` | status and switches; a risky switch is answered `409` and must be sent again with `confirm` |
| Foyer | theater-ctld's token | reads `~/.local/state/theater/ctl-token` for each switch | the token never reaches the browser page |
| the mpv overlay | theater-ctld, linux-theater-dsp | `curl <ctl_url>/v1/status` (falls back to `eq status --json`); switches by running `eq` | |
| theater-ctld | Roomtone's autocal | runs `python3 -m autocal …` with fixed arguments | runs, apply, keep, rollback, identify |
| autocal | CamillaDSP, linux-theater-dsp | plays sweeps with `pw-play` into `camilladsp-capture`, records with `pw-record`; builds the proposal with `set-eq.py --write-config`; `apply` writes `config.yml` and `~/.config/camilladsp/room.json` and restarts CamillaDSP | |
| `set-eq.py` | autocal's result | reads `~/.config/camilladsp/room.json` whenever it exists | the measured delays, trims and EQ |
| every part that needs the speakers | the layout | `~/.config/roomtone/layout.yml` (`ROOMTONE_LAYOUT`); linux-theater-dsp's `layout.py` is the copy of record and Roomtone carries an identical one | the interface, its ports, the speakers |
| the router, Foyer | Omniphony | read `~/.config/omniphony/config.yaml` | the renderer's speaker order (for unnamed ports) and positions (Foyer's room view) |
| Foyer | mpv-shelf | reads `~/.local/share/mpv-shelf/history.json` | resume positions; the newest wins |
| Foyer | seekthumbs | reads the thumbnail store | picture lanes and scene search |
| Foyer | Spatial-Lab | starts `spatial-lab serve` and talks to `127.0.0.1:8780` | never while a film plays |
| seekthumbs, mpv-shelf | each other | `~/.config/seekthumbs/config.ini` (`[seekthumbs]`, `[shelf]`) | the library path and a TMDB key |
| seekthumbs | the player | watches for a running `mpv` (and a few other players) with `pgrep` | it pauses its reads while a film plays |

Foyer's own page, [How Foyer connects to the theatre](https://praveenchandrahas.github.io/foyer/dev/connections/),
lists everything it reads and may change.

## One film, from double-click to sound

1. `mpv-object-audio FILE` runs `eq ensure`: if `camilladsp.service` or `theater-router.service` is down, it starts it.
2. It runs `eq prepare FILE`: with EQ on and the mode `auto`, ffprobe reads the audio track, the router's rules pick a
   profile (`film` for Atmos and DTS:X, `bed` for 5.1, `stereo` for 2.0), and `set-eq.py` switches CamillaDSP to it
   now, so nothing switches mid-film.
3. mpv starts with `--input-ipc-server=…/theater-mpv.sock`. Omniphony renders to the layout's channels; PipeWire
   autoconnects the new `mpv` node to the default output.
4. Within half a second the router sees `mpv:output_*` in `pw-link -o`. It links each port to the CamillaDSP input of
   the same channel, checks the links, then removes the direct ones (make before break). If CamillaDSP isn't ready it
   links the player straight to the interface instead. It logs `[EQ on] mpv 8ch via CamillaDSP`.
5. It asks the player over the socket what it plays. If the profile is wrong (a film started in plain mpv), it
   switches, at most once every 8 seconds.
6. theater-ctld's `/v1/status` now reports `verdict: cam`; the status page, the overlay and Foyer show it, and the
   level stream shows what each speaker gets.
7. When the player exits, the links go with it. After two minutes of nothing playing the router returns to `film`.

## One switch from a page

1. In Foyer or the status page, "EQ off" `POST`s `/v1/action` `{"action": "eq", "value": "off"}` to theater-ctld, with
   the token.
2. Something is playing, so theater-ctld answers `409` with a question. The page asks you and sends it again with
   `confirm: true`. Foyer never answers for you.
3. theater-ctld runs `eq off`. That writes `off` into `~/.local/state/theater/eq` and reroutes at once: direct links
   are made first, then the links into CamillaDSP removed.
4. The next `/v1/events` message carries the new state to every open page.

## Design rules that hold across the repositories

- **Silence is the failure to avoid.** Every routing change is make before break, and anything missing falls back to
  the direct route.
- **One writer per thing.** Only `set-eq.py` and `autocal apply` write CamillaDSP's configuration; only the router
  makes routing links; Foyer, the overlay and the pages switch through `eq` or theater-ctld.
- **Local only.** Every page listens on `127.0.0.1`; writes need a token and the right `Host`.
- **Nothing at install time.** Packages only place files; per-user setup is an explicit command with `--dry-run`.
- **Other people's software stays theirs.** The player stack and CamillaDSP are downloaded from their own releases,
  checked, and never redistributed.

The audio path in more detail, with the channel map, latency and the boot order, is on
[Architecture](../architecture.md).
