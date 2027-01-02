# Troubleshooting

Start with these three; they change nothing:

```bash
eq status                                             # the switch, the services, the profile, how the player is routed
sdht-setup check                                      # each component's setup, and copies that hide the packaged ones
journalctl --user -u theater-router -n 50 --no-pager  # the router's log: one line per routing change
```

Each routing change in the router's log reads like `[EQ on] mpv 8ch via CamillaDSP`. From a checkout of this
repository, `scripts/preflight` gives the whole picture, and `scripts/preflight playing`, run while a film plays,
shows how that film is routed.

## No sound, or no correction

The last line of `eq status` says where the player's sound goes.

| `eq status` says | What it means | What to do |
|---|---|---|
| `=> audio goes through CamillaDSP (EQ active)` | all is well | |
| `=> audio goes direct to the USB interface (no EQ)` | the switch is off, or CamillaDSP isn't ready, so the router routed around it rather than leave you in silence | the `EQ switch:` line says which; `eq on`; for CamillaDSP, `systemctl --user status camilladsp` and its journal |
| `=> USB interface not connected: nothing can be routed to the rig; audio plays on the default output device` | the interface named in the layout (or `THEATER_USB`) isn't there | plug it in; `pw-link -i \| grep -i usb` shows its real name; put that in the layout (`roomtone-layout --detect`) |
| `=> mixed or unfinished routing (the daemon will normally fix this within a second)` | a change in progress, or something else changing links | wait and run it again; don't use the old `route-mpv.sh` while the router runs (use `eq off`) |
| `=> NOT routed: its channels may reach the wrong speakers. Set THEATER_RENDER_ORDER to the renderer's speaker order.` | the player's ports carry no channel names, so the router won't guess | see linux-theater-dsp's docs on `THEATER_RENDER_ORDER` |
| `mpv: not playing`, while a film plays | the player's PipeWire node isn't called `mpv` | `pw-link -o \| grep -i mpv`; the router matches `mpv:output_<channel>` |
| `Source: not identified (mpv IPC socket missing or no audio track yet; see 'eq source')` | the router can't ask the player what it plays, so the profile stays `film` | play in `mpv-object-audio`, which opens the socket; for plain mpv add `input-ipc-server=/run/user/<your id>/theater-mpv.sock` to `~/.config/mpv/mpv.conf` |
| `PipeWire: not reachable` | PipeWire isn't running for your user | log in to the desktop session; `systemctl --user status pipewire` |
| `WARNING: the engine is running but nothing plays into it; the surrounds and heights stay silent` | the adaptive upmix is up but unfed | `eq engine off` uses the fixed matrix |

??? question "Nothing routes after a reboot"
    `camilladsp.service` isn't enabled (`systemctl --user enable camilladsp.service`), or your user's services don't
    start without a desktop login: `loginctl enable-linger $USER` once. `theater-setup check` shows both.

??? question "The router's log says `CamillaDSP was passing on almost nothing ... restarted it`"
    CamillaDSP's capture kept coming up short for 10 s while something played, so the router restarted it (at most
    once every two minutes) and showed a "Sound restarted" notice. If it keeps happening, read
    `journalctl --user -u camilladsp -n 100` and `pw-top` (the ERR column counts dropouts).

??? question "A short burst of `buffer empty, outputting silence` in CamillaDSP's log"
    Normal when a stream starts or stops. A continuous stream of them while a film plays is not: see the previous
    question.

??? question "Everything is quieter with EQ on"
    Expected: the filters cut and the trims are negative. Raise the amplifier's volume a little, or compare at matched
    levels.

## Changing the correction

| Message | What to do |
|---|---|
| `Config check FAILED, nothing changed:` and CamillaDSP's reason | the generated configuration didn't pass `camilladsp -c`; the old one is still live. Usually a layout problem: `roomtone-layout --validate` |
| `Invalid layout file, nothing changed: …` | `roomtone-layout --validate` says what is wrong; the Layout page can fix it |
| `Ignoring the live room file …: it does not fit the layout in use (…)` | the measured correction (`room.json`) was made for another layout. Autocal's next apply writes a matching one |
| `CamillaDSP's ports did not appear. Check: systemctl --user status camilladsp` then `Fell back to a direct route so you still have sound (no EQ).` | CamillaDSP didn't come back after the change; its journal says why |
| `No upmix is offered for the layout '…'` | your layout has no speakers the upmix can use (it needs surrounds or heights); `roomtone-layout --validate` lists what fits |
| `adaptive engine did not come up within 12 s: using the fixed upmix (check: systemctl --user status theater-upmix.service; retry with 'eq engine on')` | the engine needs numpy and scipy; its journal says more |
| `theater-upmix: real-time scheduling: none (not granted: …)` | the engine runs without real-time priority; clicks in the surrounds and ceiling are possible under load |
| `profile switch failed: …` | the router retries after 30 s; run `theater-set-eq --dry` to see the error |

## Setup commands

| Message | What to do |
|---|---|
| `Run theater-setup as your normal user, not as root: …` (the same for every `*-setup`) | run it without `sudo` |
| `No user systemd session available; nothing was changed.` | run it from your desktop session, not over `su` or a bare `ssh` |
| `NOTE: … exists. It is a hand-installed copy; …` | an older installer's copy hides the packaged command or unit; remove it with that installer's `remove` |
| `eq not found: the status page needs the linux-theater-dsp package.` | install `linux-theater-dsp` (`roomtone` depends on it) |
| `usage: theater-setup [--dry-run] install\|uninstall\|check` | `--dry-run` needs an action after it: `theater-setup --dry-run install` |

## The player

| Message | What to do |
|---|---|
| `mpv-object-audio is not installed (no …/bin/mpv). Run scripts/object-audio-install.sh` | with the packages, run `mpv-object-audio-install` |
| `could not find a release asset of … Set GITHUB_TOKEN to lift the rate limit.` | GitHub refused or renamed something; try again later or with `GITHUB_TOKEN` set |
| `… does not match the sha256 GitHub publishes for it. Nothing was installed; run this again.` | a damaged download; run it again |
| `this system lacks libraries the player needs. …` | run the apt line `mpv-object-audio-install deps` prints |
| `not every part loaded, so nothing was installed. …` with a `chmod go-w …` line | the engine refuses decoders in a folder another account could write to; run the printed `chmod` line, then install again |
| `not every part loaded, so nothing was installed. Likely releases that do not match: …` | pin earlier releases with `OA_MPV_TAG`, `OA_OMNIPHONY_TAG`, `OA_BRIDGE_TAG` |
| `mpv-object-audio: disk cache off, it needs … GB free in …` | the film plays without the disk cache; free space, or set `OBJECT_AUDIO_CACHE_DIR` |
| `--3d: mpv-object-audio-3d is not installed (…)` | build the 3D player and put `mpv-object-audio-3d` on your `PATH` |
| `Playing from the desktop needs the lease setup: run  sudo …/install-lease-setup.sh  once` | as it says (or play from a text console) |
| `fp3d-projector: … has no display connected (is the projector on?)` | switch the projector on, or name the connector with `FP3D_CONNECTOR` |

??? question "A key does nothing in the player"
    `mpv-object-audio` has its own configuration folder: it reads `~/.config/mpv-object-audio/input.conf`, not
    `~/.config/mpv/`. The copy from `~/.config/mpv` was made once, at install.

## The status page and measuring

??? question "`http://127.0.0.1:8765` doesn't open"
    `systemctl --user status theater-ctld`. If the port is taken, `autocal-web` may be running on the same default
    port. `roomtone-setup install` enables the page.

??? question "The page has no levels: `CamillaDSP websocket not reachable (…); add -p 1234 -a 127.0.0.1 to the unit`"
    CamillaDSP's websocket is off. Add `-p 1234 -a 127.0.0.1` to `ExecStart` in
    `~/.config/systemd/user/camilladsp.service` ([First setup](user/first-setup.md#3-give-camilladsp-a-user-service)),
    then `systemctl --user daemon-reload && systemctl --user restart camilladsp`.

??? question "`too many level streams`"
    theater-ctld serves four live level streams at once. Close status pages and Foyer Sound pages open in other tabs.

??? question "A switch says `token missing or wrong`"
    The page carries the write token from when it was loaded. Reload it. (theater-ctld keeps its token in
    `~/.local/state/theater/ctl-token` and makes a new one only if that file is gone.)

| autocal says | What to do |
|---|---|
| `no measurement microphone found` (a run from the page or the command), `no microphone selected: export MIC=<name> …` or `No capture device named '…'` | set `MIC` to the microphone's name from `pactl list short sources`; a run from the page uses theater-ctld's environment, so the service needs it too ([Measuring the room](user/daily.md#measuring-the-room)). |
| `another audio stream is active on the output (…): close mpv/Chrome and retry.` | close the player and the browser tab that plays |
| `noise floor … dBFS is too high to measure (fan, neighbours, or mic gain)` | quieter room, or lower the microphone gain |
| `too quiet to measure: … Raise the Z906 volume a notch …` | raise the amplifier's volume a notch |
| `channel ID: … silent: wrong microphone, muted amp, or cabling. Nothing measured.` | check the microphone, the amplifier and the cables; `autocal identify SPEAKER` plays one quiet tone on one speaker |
| `camilladsp-capture has N input ports (need 8). Is CamillaDSP running? Try: eq status` | start CamillaDSP |
| `apply refused: the run's verdict is FAIL; fix the cause first (or --force)` | read the run's report first |
| `apply refused: a trial is already running: …` or `a trial of an applied profile is running: press Keep or Roll back first` | `autocal keep` or `autocal rollback` |

## Thumbnails and the film browser

| Message | What to do |
|---|---|
| `no library path: set library= in ~/.config/seekthumbs/config.ini or pass --library` (and the same for `store=`) | write `config.ini` |
| `library folder is missing or empty (mount down?); nothing done` | the mount is down; nothing was touched |
| `a player is running; waiting 5 min` | seekthumbs leaves the disk and network to the film |
| `daily read budget reached: …` | it pauses until the next day; `daily_budget_gb` in `config.ini` sets the limit |
| `seek thumbnails: none for this file` (in the player's log) | that film has none yet; build them |
| `no TMDB key (or network off): cards show titles and quality chips only. …` | set `tmdb_key` under `[shelf]` in `~/.config/seekthumbs/config.ini` |
| `TMDB refused the key (HTTP …)` | check the key |
| `Search needs mpv 0.38 or newer` | the film browser's search needs a newer mpv |
| `Note: …/input.conf already binds Ctrl+b elsewhere; …` | bind the browser to another key with `SHELF_KEY`, or add the printed line yourself |

For Foyer, see [Foyer's troubleshooting](https://praveenchandrahas.github.io/foyer/).

## Still stuck

Open an issue on the repository the message came from, with what `eq status`, `sdht-setup check` and, if you can,
`scripts/preflight` say (read them for anything private first). The interface name and other rig-specific settings
are described in [the install record](installation.md#3-configure-the-interface-name).
