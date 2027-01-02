# First setup

From installed packages to a first film through the room correction. Every step that changes something has a way to
see it first.

!!! note "Written from the code"
    This sequence is put together from what each setup command does. It has not yet been walked through from start
    to finish on a machine other than the author's.

Before you start: the packages and CamillaDSP are [installed](install.md), the audio interface is plugged in, and
`~/.local/bin` is on your `PATH` (`install.sh` says so if it isn't).

## 1. Install the player

```bash
mpv-object-audio-install deps        # run the apt line it prints
mpv-object-audio-install             # downloads the player stack into ~/.local/opt/mpv-object-audio
mpv-object-audio --oa-check          # silent: says whether the engine and the three bridges load
```

Do this before the per-user setup in step 5: it creates `~/.config/mpv-object-audio`, the player's own configuration
folder, and the seek-bar thumbnails and the film browser are installed into that folder only if it exists.

## 2. Describe your speakers

The router, `theater-set-eq` and Roomtone all read one layout file, `~/.config/roomtone/layout.yml`. Without it they
use the author's 5.1.2 layout, with his interface's name and his room's numbers: don't leave it at that.

```bash
roomtone-layout --detect             # reads the interface's outputs from PipeWire and proposes a preset
roomtone-layout --detect --write     # saves the proposal (an existing file is backed up first)
roomtone-layout --validate           # says what is wrong, if anything, and which upmixes fit
```

If more than one interface is found, pick one with `--device NAME`. `roomtone-layout --presets` lists the layouts it
knows (2.0 up to 7.1.4); `--init PRESET` writes one of them instead. Nothing here plays sound. Whether each speaker
really is on the port the file says is checked later, with the Layout page's identify buttons (step 6).

## 3. Give CamillaDSP a user service

No package creates this unit, because where `camilladsp` lives is yours to decide. Start from the example:

```bash
mkdir -p ~/.config/systemd/user ~/.config/camilladsp
cp /usr/share/doc/linux-theater-dsp/examples/camilladsp.service.example ~/.config/systemd/user/camilladsp.service
```

Edit its `ExecStart` line so that it names your `camilladsp` (`install.sh` put it in `~/.local/bin`), and open
CamillaDSP's websocket on this computer only, which the status page and Foyer read their live levels from:

```ini
ExecStart=%h/.local/bin/camilladsp -p 1234 -a 127.0.0.1 %h/.config/camilladsp/config.yml
```

Then `systemctl --user daemon-reload`.

## 4. Write the first CamillaDSP configuration

```bash
theater-set-eq --dry                 # prints what it would do; changes nothing
theater-set-eq                       # writes ~/.config/camilladsp/config.yml, checks it with camilladsp -c, starts CamillaDSP
systemctl --user enable camilladsp.service
```

With a layout of your own (one from `--detect`, or any preset but 5.1.2, which is the author's room) this is a
**neutral** profile: a flat bass set, no delays, no trims, no height tone. The
correction comes from [measuring your room](daily.md#measuring-the-room). If the check fails, it prints
`Config check FAILED, nothing changed:` and the reason.

## 5. The per-user setup

```bash
sdht-setup --dry-run install         # what it would do
sdht-setup install
```

It runs each component's setup in turn:

| Command | What it does for you |
|---|---|
| `theater-setup install` | enables and starts `theater-router.service` (the router); reports CamillaDSP and whether your user's services run without a login |
| `roomtone-setup install` | enables and starts `theater-ctld.service`, the status page on `http://127.0.0.1:8765` |
| `seekthumbs-setup install` | installs the seek-bar viewer into `~/.config/mpv-object-audio` |
| `mpv-shelf-setup install` | installs the film browser into `~/.config/mpv` (and `~/.config/mpv-object-audio`) and binds <kbd>Ctrl</kbd>+<kbd>b</kbd> |

Two things it leaves to you, because they are choices:

- **The status overlay in the player:** `roomtone-setup install --overlay --bindings` (the overlay, and the
  <kbd>c</kbd> key that opens it).
- **Background thumbnail builds:** write `~/.config/seekthumbs/config.ini` (at least `library=` and `store=`), then
  `seekthumbs-setup install --service`. See the [seekthumbs docs](https://praveenchandrahas.github.io/seekthumbs/).

If this computer doesn't log in to the desktop by itself, run `loginctl enable-linger $USER` once, so the services
start at boot. `sdht-setup check` reports the whole state at any time, including hand-installed copies that would
hide the packaged ones.

## 6. Check the speakers

Open `http://127.0.0.1:8765/layout`. The identify buttons play a short, quiet tone on one speaker (at most -40 dBFS
for 2 s): check that each comes out where the layout says. Fix the file (on that page, or by hand, then
`roomtone-layout --validate`) before going on.

## 7. Play a film

```bash
mpv-object-audio film.mkv
```

Within a second the router links it through CamillaDSP. In a second terminal:

```bash
eq status
```

The line to look for is **`=> audio goes through CamillaDSP (EQ active)`**. The status page
(`http://127.0.0.1:8765/`) shows the same, with live levels per speaker. `eq off` bypasses the correction and
`eq on` brings it back.

If there is no sound, or `eq status` says something else, see [Troubleshooting](../troubleshooting.md).

## 8. Then, as you like

- **Measure the room** and apply a correction: [Day to day](daily.md#measuring-the-room).
- **Foyer**, the library in the browser: install its `.deb` and follow its
  [first evening](https://praveenchandrahas.github.io/foyer/).
- **A health report** of the whole rig: `scripts/preflight` from a checkout of this repository (read-only).
