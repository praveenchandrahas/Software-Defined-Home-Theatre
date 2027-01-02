# Using the theatre

The theatre is a Linux computer doing a receiver's job. A film plays in **mpv-object-audio**, which renders the sound
objects to eight speaker channels. A small **router** links those channels through **CamillaDSP**, which applies the
room correction, and on to a 7.1 USB audio interface and the amplifiers. You browse the library in **Foyer** (in the
browser) or **mpv-shelf** (inside the player), switch the correction with **`eq`** or the **status page**, and measure
the room with **Roomtone**.

## Where to start

1. **[The parts](../repos.md)**: what each repository does, and which of them you need.
2. **[Install](install.md)** the packages, CamillaDSP and the player.
3. **[First setup](first-setup.md)**: describe your speakers, start CamillaDSP and the router, play a first film and
   check that it goes through the room correction.
4. Then:

| I want to… | Read |
|---|---|
| watch a film, switch the correction on and off, see what the rig is doing | [Day to day](daily.md) |
| choose a bass preset or an upmix flavour, start and stop the services | [Presets, upmix and services](../runbook.md) |
| measure my room and apply a correction | [Day to day: measuring the room](daily.md#measuring-the-room) |
| play a Stremio stream in the theatre's player | [Stremio streams in the player](../stremio-handoff.md) |
| fix no sound, no correction, a page that won't open | [Troubleshooting](../troubleshooting.md) |
| look up a command | [Commands](commands.md) |
| know which file holds what, which port is whose, what runs as a service | [Files, ports and services](files.md) |
| know exactly what each package installs, and remove everything | [Packages and the installer](../packaging.md) |
| rebuild the author's rig on a new machine | [Rebuild checklist](../rebuild-checklist.md) |

## What you need

| | Required | Optional |
|---|---|---|
| **Computer** | x86-64 Linux; Ubuntu 24.04 or a derivative (the author runs Kubuntu 24.04) with PipeWire and WirePlumber | |
| **Audio out** | A multichannel audio interface that PipeWire shows as one sink with a channel per speaker (the author uses a 7.1 USB interface for 5.1.2), and amplifiers | |
| **DSP** | [CamillaDSP](https://github.com/HEnquist/camilladsp) 4.x (the installer fetches 4.1.3) | |
| **Player** | The Omniphony player stack, installed by `mpv-object-audio-install` into your home folder | The 3D player (built from source) |
| **Films** | A folder of films (a local disk or a network mount) | A WebDAV address for the same folder, for seekthumbs and Foyer |
| **Measuring** | | A measurement microphone on a second audio device, for Roomtone |
| **Online** | | A TMDB key, for posters in Foyer and mpv-shelf |

The speaker delays, trims and bass EQ that ship with the router are the author's, measured in one room. On any other
room they are wrong until you [measure yours](daily.md#measuring-the-room).

!!! note "What has been checked, and where"
    CI checks that every package installs, passes its simulated tests and removes cleanly on a fresh Ubuntu 24.04. The
    rig checks (sound through the DAC, the picture on the projector, each feature of Foyer) are listed, with dates, in
    [Status](../status.md).
