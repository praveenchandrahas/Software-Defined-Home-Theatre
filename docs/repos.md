# The repositories

The theatre is one project in nine repositories, all Apache-2.0, all under
[github.com/praveenchandrahas](https://github.com/praveenchandrahas). It was split from a single repository on
2026-10-25 (history kept in each; see [the split](repo-split.md)); mpv-shelf was added on 2026-10-26, Spatial-Lab on
2026-11-08, the 3D player on 2026-12-21 and Foyer on 2026-12-22.

![One project, nine repositories: every component placed in the repository that holds it](img/ecosystem-map.png)

*Every component in the repository that holds it. Grey boxes are other people's software or hardware. Redraw with
`tools/make-ecosystem-map.py`.*

## At a glance

| Repository | Package | How you get it | Docs |
|---|---|---|---|
| [Software-Defined-Home-Theatre](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre) (this one, "sdht") | `sdht` | `install.sh` | this site |
| [linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp) | `linux-theater-dsp` | `install.sh` | [site](https://praveenchandrahas.github.io/linux-theater-dsp/) |
| [mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio) | `mpv-object-audio` | `install.sh` | [site](https://praveenchandrahas.github.io/mpv-object-audio/) |
| [Roomtone](https://github.com/praveenchandrahas/Roomtone) | `roomtone` | `install.sh` | [site](https://praveenchandrahas.github.io/Roomtone/) |
| [seekthumbs](https://github.com/praveenchandrahas/seekthumbs) | `seekthumbs` | `install.sh` | [site](https://praveenchandrahas.github.io/seekthumbs/) |
| [mpv-shelf](https://github.com/praveenchandrahas/mpv-shelf) | `mpv-shelf` | `install.sh` | [site](https://praveenchandrahas.github.io/mpv-shelf/) |
| [Foyer](https://github.com/praveenchandrahas/foyer) | `foyer` | its own release (v0.1.0, a pre-release) | [site](https://praveenchandrahas.github.io/foyer/) |
| [Spatial-Lab](https://github.com/praveenchandrahas/Spatial-Lab) | `spatial-lab` | its own release (0.1.1) | [site](https://praveenchandrahas.github.io/Spatial-Lab/) |
| [mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking) | none | built from source | its README |

"`install.sh`" means the umbrella release installs it, at the version pinned in `versions.lock`; see
[Install](user/install.md).

## sdht

This repository. It holds no part of the audio path: it ties the others together. The one-script installer
(`install.sh`) and the `sdht` meta package, which depends on the exact versions of the five packaged components and
ships `sdht-setup` to run their per-user setup in one go; the packaging kit and the reusable CI and release workflows
every component uses; read-only checks of a running rig (`scripts/preflight`, `scripts/check-installed.sh`); the
build log, the measurements and their graphs; and the source of two short showcase films.

## linux-theater-dsp

The room correction's plumbing. A small daemon, `theater-route`, polls PipeWire twice a second and links the
player's channels into CamillaDSP, building the new links before it removes the old ones so there is no gap; if
CamillaDSP is not ready it routes the player straight to the interface rather than leave you in silence. It also
picks a CamillaDSP profile for what is playing: no upmix for Atmos and DTS:X, a 5.1-to-5.1.2 upmix for 5.1 films, a
stereo upmix for two-channel sources (Chrome included). `set-eq.py` (packaged as `theater-set-eq`) writes the
CamillaDSP configuration: bass EQ presets, delays, trims, height bass management and the upmix stage.
`roomtone-layout` describes your speakers. You use it through one command, `eq`.

## mpv-object-audio

The player. Its installer downloads other people's releases into your home folder: the mpv-omniphony player (an
AppImage, unpacked), Omniphony's engine and harletty-bridge's three decoder bridges, checks each against the sha256
GitHub publishes, and installs them only if the new player loads the engine and all three bridges. The
`mpv-object-audio` command runs that mpv with the projector's picture settings, its own configuration folder, the
IPC socket the rest of the theatre listens on, a disk cache for network files, and `eq ensure` / `eq prepare` so the
right profile is active before the film starts. It hands 3D films to the 3D player by itself.

## Roomtone

Measurement. `autocal` plays sweeps through the live CamillaDSP chain, records a measurement microphone, and
proposes delays, trims, polarity, bass EQ and height tone; `autocal apply` installs a proposal for a 60-second trial
that undoes itself unless you keep it. `theater-ctld` is the status and control page on `http://127.0.0.1:8765`: live
per-speaker levels, the `eq` switches, autocal runs and the speaker layout. An mpv overlay shows the same status
inside the player. It also holds the analysis kits, REW data and the resource logger the records were made with.

## Foyer

The front of house, in the browser at `http://127.0.0.1:8686`. It runs the library: posters and details from TMDB,
search and filters by picture and sound format, Continue Watching (shared with mpv-shelf), and the best copy of each
film chosen from its actual audio tracks, played in mpv-object-audio. It keeps a record of the room: a score of what
each speaker was sent and a receipt per showing, read from theater-ctld. It puts on a show: saved scenes, a reel, a
guest tour, a booth view. It switches the rig only through theater-ctld's own actions; nothing of it is in the audio
path. One Python process, standard library only; heavier parts are optional local helpers. Much of the newest part is
tested only with stand-ins: its README's Status section says which.

## seekthumbs

Seek-bar thumbnails for a library on a read-only network mount. It builds small thumbnail packs in a store of its
own, reading as little of each film as it can, pausing while a player runs and when the mount misbehaves, within a
daily read budget. A viewer script shows them on the uosc seek bar in mpv. Builds run in the background, when a film
is first played, from a local page (`seekthumbs serve`), or live for a streamed film.

## mpv-shelf

A film browser inside the player (<kbd>Ctrl</kbd>+<kbd>b</kbd>): a poster grid with Continue Watching, search, sort
and seasons. `shelf-index` lists the library without opening the files and, with a TMDB key, fetches posters. It
plays by the real file path, so seekthumbs and the profile detection keep working.

## Spatial-Lab

A listening test bench, not a film tool. A web page shows a model of the room; drag a sound object around it and
hear it move on the real speakers (3D VBAP including the heights, distance cues, per-speaker delay and polarity). A
local engine plays through PipeWire, straight to the interface or through CamillaDSP, starts muted, fades in and has
a level ceiling. It needs none of the other repositories. More in [Spatial-Lab in the theatre](spatial-lab.md).

## mpv-3d-framepacking

The 3D player, `mpv-object-audio-3d`: the same mpv with four patches and an FFmpeg that decodes MVC, so 3D Blu-rays
and side-by-side or over-under files play as frame-packed HDMI 1.4 3D, with Atmos through Omniphony as usual. From a
Plasma desktop it borrows the projector through a DRM lease, which needs a small root helper
(`install-lease-setup.sh`) installed once. It is built from source into its checkout; there is no package.

## Outside the theatre

**[Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code)** is a spin-off, not part of the stack: a kit for
making short films the way the two showcase films in this repository were made. The films keep their own copies of
the tools.

**Why not EasyEffects or PipeWire's own upmix?** They target standard layouts and sit outside the room correction;
this rig is 5.1.2 with measured per-speaker delays, trims and EQ, so the upmix is written as CamillaDSP blocks in
front of that chain. The comparison is in the
[linux-theater-dsp docs](https://praveenchandrahas.github.io/linux-theater-dsp/).

## Words used across these sites

*Remux*: a lossless copy of a disc's video and audio streams in a new file. *Bed* and *heights*: the five ear-level
speakers and the two ceiling speakers. *LFE*: the sub channel. *VBAP*: the panning method Omniphony uses to place
objects between speakers. *OSC*: the network control protocol Omniphony uses. *LR4*: a 24 dB per octave crossover
filter. *`drone2`*, *`thump20x`*, *`tight20x`*: named bass EQ presets (`drone2` is the one in use). *Standing
profile*: the settings applied at every start. *STI*, *C50*, *RT60*: speech-intelligibility, clarity and
reverberation measures. *BS.1116*: the ITU-R listening-room recommendation whose early-reflection limit (-10 dB) is
used here. *Hot sub run*: the sub test repeated at higher level. *Dolby Amaze*: Dolby's Atmos demo clip. *Bar test*: a
kit for comparing the rig with a soundbar.
