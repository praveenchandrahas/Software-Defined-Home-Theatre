# Day to day

Once [set up](first-setup.md), there is nothing to start: the router and CamillaDSP come up at login, and any film
played in `mpv-object-audio` is routed through the room correction within a second.

## Watching a film

| From | How |
|---|---|
| A terminal | `mpv-object-audio FILE` |
| The file manager (Dolphin) | right-click a film, **mpv-object-audio** (play, fullscreen, play with log, show streams); it is also under **Open with** |
| The browser | [Foyer](https://praveenchandrahas.github.io/foyer/) at `http://127.0.0.1:8686`: pick a film, press Play. It chooses the copy and the audio track and starts `mpv-object-audio` |
| Inside the player | <kbd>Ctrl</kbd>+<kbd>b</kbd> opens mpv-shelf's poster grid; Continue Watching is shared with Foyer |
| A 3D disc or film | `mpv-object-audio` hands it to `mpv-object-audio-3d` by itself when that is on your `PATH` and the name or the disc says 3D; `--2d` plays it flat, `--3d` forces it |

Before the film starts, the wrapper runs `eq ensure` (starts CamillaDSP and the router if they are down) and
`eq prepare FILE` (switches to the right profile now, so nothing switches mid-film). `OBJECT_AUDIO_DSP=0` leaves both
out. Films on a network mount or a web address are cached on disk (`~/.cache/mpv-object-audio`) when there is room
for them; `OBJECT_AUDIO_CACHE=0` turns that off.

## The correction switch

```bash
eq status       # what is routed where, which profile, which source
eq off          # bypass: no bass EQ, delays, trims or upmix
eq on           # back to the tuned sound
eq toggle       # flip (handy on a keyboard shortcut)
```

EQ on is usually quieter than off (the filters cut and the trims are negative): match the levels before you judge.

The router also picks a **profile** for what is playing:

| Playing | Profile |
|---|---|
| Atmos, DTS:X, 7.1 or anything unknown | `film`: no upmix |
| a 5.1 film | `bed`: 5.1 upmixed to 5.1.2 |
| stereo in the player, or Chrome | `stereo`: 2.0 upmixed to 5.1.2 (adaptive by default) |
| nothing for two minutes | back to `film` |

`eq mode film|stereo|bed` holds one profile until `eq mode auto`; `eq flavour stereo voice|balanced|wide` and
`eq flavour bed subtle|balanced|wide` choose how much goes to the surrounds and ceiling; `eq engine off` uses the
fixed stereo matrix instead of the adaptive one; `eq source` shows what the player reports and how it was
classified. The details, the presets and the services: [Presets, upmix and services](../runbook.md).

## The status page and the overlay

`http://127.0.0.1:8765/` (theater-ctld) shows the routing, the profile, CamillaDSP's load and clipping, and the live
level of each speaker, and has the same switches as `eq`. Risky switches (EQ off, or a new mode while something
plays) ask you to confirm. The page also runs autocal and edits the layout. It answers this computer only.

In the player, <kbd>c</kbd> opens the same status as an overlay, if you installed it
(`roomtone-setup install --overlay --bindings`): arrows choose, <kbd>Enter</kbd> changes, <kbd>Esc</kbd> closes.

## Measuring the room

With a measurement microphone on a second audio device, Roomtone's `autocal` measures through the live chain and
proposes a correction. Nothing changes until you apply it, and an applied correction undoes itself after 60 seconds
unless you keep it.

```bash
MIC=<capture device> autocal check     # noise floor, level ramp, which channel is which; proposes nothing
MIC=<capture device> autocal run       # measure and propose (a run folder under ~/.local/share/roomtone/runs)
autocal report RUN                     # the report, as report.html in the run folder
autocal apply RUN                      # back up, install the proposal, start the 60 s trial
autocal keep                           # keep it (or: autocal rollback)
```

`pactl list short sources` lists the capture devices; `autocal mic` shows the microphone's live level without playing
anything. The wrapper sets the microphone's capture gain to 60 % (`AUTOCAL_MIC_GAIN=keep` leaves it alone).
`autocal run --dry` prints the timeline and levels and plays nothing; `--simulate` runs against a simulated room.
Close the player and Chrome first: a run refuses to start while another stream plays on the output.

The same runs start from `http://127.0.0.1:8765/autocal`. The page starts autocal with theater-ctld's own
environment, so `MIC` has to be in the service's environment, not only in your shell; otherwise the run stops at the
preflight with `no measurement microphone found`. Nothing in the repositories sets it for the service, and a page run
on a machine other than the author's has not been tried.

!!! warning "Sweeps are loud"
    The sweeps and tone tests play sustained low frequencies. Start with the volume low and keep your ears away from
    the sub.

## Seek-bar thumbnails

With the viewer installed, hovering over the seek bar shows thumbnails for films that have them. Build them in the
background (`seekthumbs-setup install --service`), from the local page (`seekthumbs serve`, which prints its address
with a one-time token), or as a batch. seekthumbs pauses while any player runs. Details:
[seekthumbs docs](https://praveenchandrahas.github.io/seekthumbs/).

## After a reboot

Nothing to do. To confirm, play a film and run `eq status`. If the interface came back under another name, the router
finds it by the start of its name and says so in `eq status`.

## Checking the whole rig

From a checkout of this repository, `scripts/preflight` prints a health report: tools, the installed copies against
the repositories, the player stack, the services, the USB interface, the routing and PipeWire's error counts. It
plays nothing and changes nothing (the report is also saved in your home folder). `scripts/preflight playing`, run
while a film plays, shows how that film is routed. `sdht-setup check` reports the packaged setup.

## Keeping up to date

| What | How |
|---|---|
| The packages | a new umbrella release: run its `install.sh` (it installs over the old versions) |
| The player stack | `mpv-object-audio-install update`; the previous version stays in `~/.local/opt/mpv-object-audio/previous` |
| Foyer, Spatial-Lab | their own releases; `sudo apt install ./<new>.deb` |
| From checkouts | `scripts/clone-all.sh` fast-forwards every repository; then each repository's own installer |
