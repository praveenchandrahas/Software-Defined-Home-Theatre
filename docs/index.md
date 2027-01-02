---
hide:
  - navigation
---

# Software-defined home theatre (Linux, Atmos 5.1.2)

![Software-Defined Home Theatre: the four parts of the project (mpv-object-audio, linux-theater-dsp, Roomtone, and the supporting utilities mpv-shelf and seekthumbs) around a 5.1.2 room. Illustrative artwork, not a photograph or a measurement.](img/cover.png)

**A Linux laptop in place of an AV receiver.** It decodes Dolby Atmos and DTS:X films live and renders their sound
objects to a 5.1.2 speaker layout; CamillaDSP, on the same laptop, does the room correction (bass EQ, delays, level
trims) that a receiver would; the amplifiers only amplify. A projector shows the picture, 3D Blu-rays play as
frame-packed 3D, and a page in the browser runs the film library and keeps a record of every showing.

It is one project in several repositories. This site ties them together: what each part does, how to install and use
the whole theatre, and how the parts fit for anyone changing them.

<div class="grid cards" markdown>

-   **Using the theatre**

    ---

    Install the packages, set up the room correction and the player, and watch a film. Day-to-day commands, what to
    do when there is no sound, and where everything lives.

    [:octicons-arrow-right-24: Start here](user/index.md)

-   **Developing the theatre**

    ---

    The signal path and the control path across the repositories, who talks to whom and over what, the shared
    packaging kit and workflows, releases and tests.

    [:octicons-arrow-right-24: For developers](dev/index.md)

</div>

## The parts

| Part | What it does |
|---|---|
| [mpv-object-audio](repos.md#mpv-object-audio) | The player: mpv with the Omniphony object renderer and the harletty-bridge decoders, installed from their releases, with the projector's picture settings |
| [linux-theater-dsp](repos.md#linux-theater-dsp) | Keeps the player routed through CamillaDSP, picks the room-correction profile for what is playing, and gives you the `eq` switch |
| [Roomtone](repos.md#roomtone) | Measures the room and proposes a correction (`autocal`); a local status and control page; a status overlay in the player |
| [Foyer](repos.md#foyer) | The front of house in the browser: the library, the best copy of each film, scenes and shows, and a record of what the room did |
| [seekthumbs](repos.md#seekthumbs) | Thumbnails on the player's seek bar, for a library on a slow network mount |
| [mpv-shelf](repos.md#mpv-shelf) | A poster-grid film browser inside the player |
| [Spatial-Lab](repos.md#spatial-lab) | A 3D listening test bench: drag a sound around the room and hear it on the real speakers |
| [mpv-3d-framepacking](repos.md#mpv-3d-framepacking) | A second player that sends 3D Blu-rays to the projector as frame-packed 3D |

## Install

On Ubuntu 24.04, download `install.sh` and `SHA256SUMS` from the
[latest release](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/releases), check and read it,
then run it:

```bash
sha256sum -c SHA256SUMS --ignore-missing
less install.sh && bash install.sh --dry-run && bash install.sh
```

The whole procedure, and the parts that are separate downloads, are on the [Install](user/install.md) page.

!!! warning "Experimental, one room, honest about it"
    This is a build log and a set of open tools, used every day in one room (about 10 x 10 ft, 5.1.2, a Logitech
    Z906 and two ceiling speakers, a BenQ W1070 projector). The packages are pre-releases; they install and remove
    cleanly on a fresh Ubuntu in CI, but nobody has tried them on a second machine. Every measurement was made at one
    seat with one microphone, and the analysis code was written with an AI assistant. Before relying on anything,
    read [Status and what's verified](status.md).

## Where to go next

- **[Using the theatre](user/index.md)**: install, first setup, day to day, troubleshooting, reference.
- **[Developing the theatre](dev/index.md)**: how the parts fit, the packaging kit, releases, tests.
- **[Status and what's verified](status.md)**: what has been measured and checked on the rig, and what is still open.
- **[The intro film](intro.md)**: an 85 second cinematic for the 5.1.2 rig, generated from code.

## Credits

This project is mostly glue and measurement. The hard part, decoding and rendering Atmos objects live on Linux, is the
work of others, and everything here stands on it:

- **[Omniphony](https://github.com/mgth/Omniphony)** by mgth: the object renderer (VBAP to any speaker layout), Omniphony
  Studio and the OSC control layer. **[mpv-omniphony](https://github.com/mgth/mpv-omniphony)** is the mpv integration
  used here.
- **[harletty-bridge](https://github.com/harletty/harletty-bridge)** by harletty: the decoder plugin (TrueHD and E-AC-3
  Atmos objects; its repository also carries DTS and DTS:X input support) that feeds Omniphony its objects.
- **[truehdd](https://github.com/truehdd/truehdd)** by Rainbaby, the open-source TrueHD Atmos decoder that the `harletty` decoder
  (inside harletty-bridge) is a fork of, per harletty's README.
- Also used: [mpv](https://mpv.io), [libplacebo](https://code.videolan.org/videolan/libplacebo), [PipeWire](https://pipewire.org),
  [CamillaDSP](https://github.com/HEnquist/camilladsp), [Room EQ Wizard](https://www.roomeqwizard.com), and
  [Cavern](https://github.com/VoidXH/Cavern) (used for offline rendering before the live path existed).
- **3D:** MVC decoding is Dom Cobley's (popcornmix) [FFmpeg `mvc_work` branch](https://github.com/popcornmix/FFmpeg/tree/mvc_work);
  disc access is [libbluray](https://code.videolan.org/videolan/libbluray). Film details and posters in Foyer come from
  [TMDB](https://www.themoviedb.org) (this product uses the TMDB API but is not endorsed or certified by TMDB).

The build log, every number and every graph are under [Records](status.md); the repository
[README](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre) tells the whole story on one page.
