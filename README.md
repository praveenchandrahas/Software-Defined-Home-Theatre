![Software-Defined Home Theatre: the four parts of the project (mpv-object-audio, linux-theater-dsp, Roomtone, and the supporting utilities mpv-shelf and seekthumbs) around a 5.1.2 room. Illustrative artwork, not a photograph or a measurement.](docs/img/cover.png)

# Software-defined home theatre (Linux, Atmos 5.1.2)

[![ci](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/actions/workflows/ci.yml/badge.svg)](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/actions/workflows/ci.yml)
*The badge means: the packages build, install on a clean Ubuntu 24.04, pass the simulated tests and remove cleanly. It does not mean the software works on a real rig.*

**Docs site: https://praveenchandrahas.github.io/Software-Defined-Home-Theatre/**, with a [user guide](https://praveenchandrahas.github.io/Software-Defined-Home-Theatre/user/) (install the whole stack, first setup, day-to-day use, troubleshooting, commands, files and ports) and a [developer guide](https://praveenchandrahas.github.io/Software-Defined-Home-Theatre/dev/) (how the repositories fit together, the packaging kit and shared workflows, releases, testing). This README is the whole story on one page: the build log, the measurements and the graphs.

**At a glance.** A Linux laptop decodes Dolby Atmos files live and renders the objects to a 5.1.2 speaker layout; a Logitech Z906 plus
two ceiling speakers play them, and a projector shows the picture on a DIY screen with a 104 inch picture area. There is no AV receiver: CamillaDSP on the laptop does the
EQ, delays and trims, and the amplifiers only amplify. 3D Blu-rays play as frame-packed 3D from the same laptop, and Foyer, the theatre's front of house in the browser, runs the library and keeps a measured record of every showing.
**For:** people building a similar Linux Atmos setup, or checking how it was tuned. This is a build log and a set of open tools; pre-release, experimental and used on one rig, not a finished product.
**Needs:** Kubuntu 24.04, PipeWire, CamillaDSP, the Omniphony engine with harletty-bridge, the mpv-omniphony player, and a 7.1 USB interface (details under [Quick start](#quick-start-on-a-new-machine)).
**Built and run on:** a TIMI Mi NoteBook Ultra (Core i5-11300H, Iris Xe) with Ubuntu 24.04.5 and kernel 7.0.0-38, PipeWire 1.0.5, CamillaDSP 4.1.3, Omniphony engine v0.8.0, harletty-bridge v0.10.0 and mpv 0.42.0 (the player since 2026-12-20; before that v0.7.0, v0.9.0 and 0.41.0); every version is listed under [Versions on the reference laptop](#versions-on-the-reference-laptop).
**Status:** everything below was measured in one room with one microphone, at one seat (one run at five positions around it). "Measured" here means that; see [How much is measured?](#how-much-is-measured) and
[Uncertainty](#uncertainty) before relying on any number. The analysis code that produced the numbers was written with an AI assistant. It was checked against simulated rooms and REW exports and used on real recordings in the author's room, but it has not been repeated by another person or a second tool ([Authorship](#authorship-and-licence)).

Room: about 10 x 10 ft, light-controlled and acoustically treated, with no space behind the seat for rear speakers, so **5.1.2 is the
largest layout used here** (7.1.4 and 5.1.4 are deliberately not used).

## Credits

This project is mostly glue and measurement. The hard part, decoding and rendering Atmos objects live on Linux, is the
work of others, and everything here stands on it:

- **[Omniphony](https://github.com/mgth/Omniphony)** by mgth: the object renderer (VBAP to any speaker layout), Omniphony
  Studio and the OSC control layer. **[mpv-omniphony](https://github.com/mgth/mpv-omniphony)** is the mpv integration
  used here. Thank you for building it and for merging the packaging fix so quickly.
- **[harletty-bridge](https://github.com/harletty/harletty-bridge)** by harletty: the decoder plugin (TrueHD and E-AC-3
  Atmos objects; its repository also carries DTS and DTS:X input support) that feeds Omniphony its objects.
- **[truehdd](https://github.com/truehdd/truehdd)** by Rainbaby, the open-source TrueHD Atmos decoder that the `harletty` decoder
  (inside harletty-bridge) is a fork of, per harletty's README. Without that work, none of this would be possible.
- Also used: [mpv](https://mpv.io), [libplacebo](https://code.videolan.org/videolan/libplacebo), [PipeWire](https://pipewire.org),
  [CamillaDSP](https://github.com/HEnquist/camilladsp), [Room EQ Wizard](https://www.roomeqwizard.com), and
  [Cavern](https://github.com/VoidXH/Cavern) (used for offline rendering before the live path existed).
- **3D:** MVC decoding is Dom Cobley's (popcornmix) [FFmpeg `mvc_work` branch](https://github.com/popcornmix/FFmpeg/tree/mvc_work); disc access is [libbluray](https://code.videolan.org/videolan/libbluray). Film details and posters in Foyer come from [TMDB](https://www.themoviedb.org) (this product uses the TMDB API but is not endorsed or certified by TMDB).

How the Omniphony stack was built and debugged on this machine is in [docs/omniphony-debugging.md](https://github.com/praveenchandrahas/mpv-object-audio/blob/main/docs/omniphony-debugging.md).

## Install (pre-release, experimental)

Packaged for Ubuntu 24.04 as `.deb` files, with a one-script installer. Download, read, verify, run (do not pipe it into a shell):

```bash
TAG=v0.3.0; B=https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/releases/download/$TAG
curl -fLO $B/install.sh && curl -fLO $B/SHA256SUMS && sha256sum -c SHA256SUMS --ignore-missing
less install.sh && bash install.sh --dry-run && bash install.sh
```

It checks every download against `SHA256SUMS`, uses `sudo` only for one `apt-get install`, installs CamillaDSP 4.1.3 after checking its pinned checksum, and only *checks* for the player stack (other people's software). Details, the other install paths, uninstall, and what is deliberately not packaged: [docs/packaging.md](docs/packaging.md). How releases are made: [docs/release-process.md](docs/release-process.md).
The author has installed the packages on the rig laptop (owner's report, 2026-12-21; which packages and versions were not recorded); it has not been tried on any other machine, so try it on a spare one first. Packages are unsigned (checksums, and build-provenance attestations where available).

## The repositories

It is one project in nine repositories (split from a single repository on 2026-10-25, history preserved in each; mpv-shelf was added on 2026-10-26, Spatial-Lab, written new, on 2026-11-08, the 3D player on 2026-12-21 and Foyer on 2026-12-22). The map below shows how they fit. This one, **sdht**, is the front door: the build log, documentation, results and graphs.

| Repository | What it is |
|---|---|
| **[sdht](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre)** (this one) | documentation, build log, measurements' results and graphs, `preflight` health report, `clone-all.sh` / `test-all.sh` / `check-installed.sh`, the figure scripts, the intro film's source |
| **[linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp)** | `eq` / `theater-route` (PipeWire routing), `set-eq.py` (CamillaDSP profiles: bass EQ, delays, trims, bass management), the stereo and 5.1-bed upmixers (`upmix.py`), the adaptive ambience engine (`upmix_engine.py`) with its offline test harness (`tools/upmixtest`), the systemd units, router tests |
| **[mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio)** | installer and wrapper for the live Atmos / DTS:X player (Omniphony, harletty-bridge, patched mpv) |
| **[seekthumbs](https://github.com/praveenchandrahas/seekthumbs)** | seek-bar thumbnails for a read-only film library (an rclone or debrid mount): built when you play a film, as a batch, or from a local web page where you tick the films and start, pause and stop; one set shared by the releases of a film; and the mpv viewer script; and thumbnails for a film streamed over http(s), built while it plays and dropped when mpv closes (since 2026-11-26). Now (2026-11-08): about 1.7 MB read per thumbnail and 88 to 315 s per 4K film on the author's rig, from tens to hundreds of MB and 12 to 25 minutes or more before |
| **[mpv-shelf](https://github.com/praveenchandrahas/mpv-shelf)** | a Netflix-style film browser inside mpv (poster grid, Continue Watching, search, title pages) over the same library folder; plays by file path |
| **[Roomtone](https://github.com/praveenchandrahas/Roomtone)** | `autocal` (measure the room through CamillaDSP and propose a correction), test signals, recording procedures and analysers (sweep, sub, dialogue, reflections, soundbar comparison, second-sub drift), microphone calibration (`miccal.py`), REW data, the local control page (live per-speaker levels on a 5.1.2 plan, EQ and profile controls, an autocal page) and the mpv status overlay (key **C**) |
| **[Spatial-Lab](https://github.com/praveenchandrahas/Spatial-Lab)** | an interactive 3D test bench: drag a sound object around a model of the room in a web page and hear it move on the real speakers (VBAP panning in 3D including the heights, distance cues, per-speaker delay and polarity for phantom-image demonstrations, correlated against decorrelated noise, preset and recorded paths, an identify-each-speaker mode); a local Python engine plays through PipeWire either straight to the interface or through CamillaDSP, starts muted and has a level ceiling. Needs none of the other repositories. Has its own `.deb` (release page of that repository, not part of the `sdht` meta package) |
| **[mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking)** | the 3D player, `mpv-object-audio-3d`: the same mpv as `mpv-object-audio` with four patches and an FFmpeg build that decodes MVC, so 3D Blu-ray (MVC) plays as full-resolution frame-packed HDMI 1.4 3D, and side-by-side or over-under files switch the display into 3D too. It plays from a normal Plasma desktop by borrowing the projector through a DRM lease and handing it back afterwards, with Atmos through Omniphony as usual. `mpv-object-audio` hands 3D films and discs to it on its own (since 2026-12-21) |
| **[Foyer](https://github.com/praveenchandrahas/foyer)** | the theatre's front of house, in the browser (`http://127.0.0.1:8686`; one Python process, standard library only; heavier parts are optional local helpers started on demand). It runs the library: posters and details from TMDB, search and filters by picture and sound format, Continue Watching (shared with mpv-shelf), My List, and the best version of each film chosen from its actual audio tracks (an original DTS-HD MA mix over an added Atmos remix, for example), played through `mpv-object-audio`. It keeps a record of the room: a second-by-second score of what each speaker was sent and a receipt per showing, read from theater-ctld; sound lanes rendered offline from the file with Omniphony; a picture lane from the seekthumbs previews; the room drawn from Omniphony's measured layout; blind tests (EQ on/off, two upmix flavours); and a ticket wall of every showing with the room's records. It puts on a show: saved scenes (your own scene book, placed by thumbnail fingerprints, or Gemini Vision with your key), a reel, an evening programme with an interval, a five-minute guest tour with captions on the projector, a dimmed booth view, Spatial-Lab started from the room page, and a listening game on the real speakers. It understands the films, on this computer only: find a scene by describing it (SigLIP 2 or CLIP over the thumbnails), and, as research only, the cast named on a paused frame and one actor followed across the library (InsightFace). It reads theater-ctld, mpv and Omniphony's layout and switches only through theater-ctld's own actions; nothing of it is in the audio path. Much of the newest part is tested only with stand-ins (see [status](docs/status.md)) |

![One project, nine repositories: every component placed in the repository that holds it](docs/img/ecosystem-map.png)

*Every component in the repository that holds it. Grey boxes are other people's software or hardware. Redraw with `tools/make-ecosystem-map.py`.*

**Spin-off: [Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code).** Not part of the theatre's stack: a kit and playbook for making short films the way the two showcase films here were made (a person directs, an AI writes the Blender code; one timeline, hidden-join long takes, HDR10, a cost-capped GPU render). The intro film and film II (*One Drop*) in this repository are its showreel; they keep their own copies of the tools.

**Why not just EasyEffects or PipeWire's upmix?** They target standard layouts and sit outside the room correction; this rig is 5.1.2 with measured per-speaker delays, trims and EQ, so the upmixer is written as CamillaDSP blocks in front of that chain. The comparison, and what the upmixers do not do, is in the [linux-theater-dsp README](https://github.com/praveenchandrahas/linux-theater-dsp#how-this-differs-from-easyeffects-and-other-generic-upmixers-and-why-this-route).

Clone them all side by side with `./scripts/clone-all.sh` (they find each other by folder name; `SDHT_WORKSPACE` overrides). In the prose below, a path such as `scripts/set-eq.py` or `tools/sweeptest/` refers to the repository in the table that owns it. Details: [docs/repo-split.md](docs/repo-split.md).

![System overview, every component](docs/img/system-overview.png)

*Every component, hardware and software. Dashed boxes are items still to confirm (see [todo-fill-in](docs/todo-fill-in.md)).*

**Words used below.** *Remux*: a lossless copy of a disc's video and audio streams in a new file.
*Bed* and *heights*: the five ear-level speakers and the two ceiling speakers. *LFE*: the sub channel. *VBAP*: the panning method Omniphony uses to place objects
between speakers. *OSC*: the network control protocol Omniphony uses. *LR4*: a 24 dB per octave crossover filter. *`drone2`*, *`thump20x`*, *`tight20x`*:
named bass EQ presets (`drone2` is the one in use). *Standing profile*: the settings applied at every start. *STI*, *C50*, *RT60*: speech-intelligibility, clarity
and reverberation measures. *BS.1116*: the ITU-R listening-room recommendation whose early-reflection limit (-10 dB) is used here. *Hot sub run*: the sub test repeated
at higher level. *Dolby Amaze*: Dolby's Atmos demo clip, in which the author hears a buzz. *Bar test*: a kit for comparing the rig with a soundbar.

## The build

The path of a film, from file to ears:

1. **Library.** Remuxes (TrueHD or DD+ Atmos, DTS-HD MA) on a FUSE-mounted media library.
2. **Decode and render, live.** [`mpv-atmos`](https://github.com/praveenchandrahas/mpv-object-audio/tree/main/scripts/mpv-atmos) runs a patched mpv ([mpv-omniphony](https://github.com/mgth/mpv-omniphony)).
   The [harletty-bridge](https://github.com/harletty/harletty-bridge) plugin decodes the Atmos bitstream into PCM plus object metadata,
   and [Omniphony](https://github.com/mgth/Omniphony) renders the objects to the 5.1.2 layout with VBAP, in real time.
   Objects stay objects until the final speaker feeds are computed.
3. **Picture.** The same mpv decodes video with VAAPI and renders with libplacebo (`gpu-next`), tone-mapping HDR down to
   the projector's measured 60 nits and converting to the BT.709 / BT.1886 the projector expects.
4. **Routing.** The renderer writes 8 channels (48 kHz, float) into PipeWire. A small router service links them
   through CamillaDSP and falls back to a direct route if CamillaDSP is not ready.
5. **DSP.** CamillaDSP applies the bass EQ, per-speaker delays and level trims (details below).
6. **Output.** A 7.1 USB interface sends front L/R, centre, surrounds and LFE to the Z906 (analog direct inputs)
   and the two height channels to a separate Class-D amplifier driving two ceiling speakers.
7. **Display.** The BenQ W1070 projector (1080p DLP) shows the picture on the screen. A Fire Stick 4K Max is a second
   source: HDMI through a TD-876H splitter to the projector, TOSLINK to the Z906.

### Hardware

| Part | What it is |
|------|-----------|
| Computer | TIMI Mi NoteBook Ultra (Intel Core i5-11300H, 15.4 GB RAM, Intel Iris Xe graphics), running Kubuntu 24.04 (Ubuntu 24.04.5 LTS, kernel 7.0.0-38-generic, KDE Plasma on Wayland). It is the author's everyday laptop, not a dedicated media PC; a desktop is planned |
| Audio interface | Vantec 7.1 USB (C-Media class), analog 7.1 mode, 8 outputs |
| Bed speakers | Logitech Z906: front L/R, centre, two surrounds, sub |
| Height speakers | Two Samsung SWA-8500S speakers (the wireless surrounds of a Samsung HW-T670 soundbar system, now wired), on the ceiling, Salcon Class-D 2 x 50 W amplifier, no sub |
| Projector and screen | BenQ W1070; 16:9 screen with a 104 inch picture area (recorded earlier as 107 inch, which counted the border), from sanded, sprayed gypsum board with a matte black painted border, later extended with a 4 inch black velvet border |
| Measurement | Dayton iMM-6S microphone on a separate USB adapter, Room EQ Wizard |
| On hold | Custom subwoofer (JBL A1500HI, 75 L vented): not in the signal chain |

The full hardware table, channel map and diagrams are in [docs/architecture.md](docs/architecture.md); the full story is in
[docs/technical-writeup.md](docs/technical-writeup.md).

### How it was built

| When (2026) | Milestone |
|-------------|-----------|
| Jul | Offline Atmos rendering with Cavernize into 5.1.2 files; fixed silent height channels with an index-based channel map |
| Jul | Found Omniphony and harletty-bridge as the first live, object-preserving Atmos path on Linux |
| Aug | Prebuilt mpv-omniphony had no audio or video backends; rebuilt from source against mpv 0.41.0 with 24 patches |
| Aug | First live object rendering confirmed in Omniphony Studio (16 object trails, 8 channels out through PipeWire) |
| Aug to Sep | `mpv-atmos` wrapper, projector-tuned tone-mapping, overlay control; virtual bed layout path bug reported and merged upstream |
| Oct 19 to 21 | CamillaDSP stage: bass voicing, speaker alignment, auto-routing and an EQ on/off switch |
| Oct 23 | Verification sweeps through CamillaDSP: delays confirmed, heights bass-managed and tone-matched, sub range measured, dialogue and reflection kits built |
| Oct 24 | Reboot test of the standing profile, stereo and 5.1 upmix presets, automatic profile selection, adaptive-ambience prototype |
| Oct 25 | Split into separate repositories with history kept (five at first, six on Oct 26 with mpv-shelf) |
| Oct 26 | Status page and autocal page in Roomtone (live sound field, guided runs); seekthumbs builds when you play a film and shares one set across releases; mpv-shelf film browser added |
| Oct 27 | seekthumbs web page for choosing films to build; what a debrid mount costs per film measured (about 13 to 18 min for a 4K remux); mpv-shelf (Ctrl+b), the overlay `c` key and the seek-bar hover preview confirmed in real mpv; web page fixed to read one release per film |
| Oct 28 | Roomtone autocal's first real run, at five microphone positions: the bass checks failed (the positions disagreed and the 40 Hz signal was too close to the room noise), so it proposed no bass EQ and only delay changes of up to 0.9 ms, which were applied after a timed trial ([Roomtone](https://github.com/praveenchandrahas/Roomtone#a-real-run-what-the-five-position-measurement-showed)) |
| Oct 28 | seekthumbs reads over the debrid server's WebDAV address (per-film times in that queue were later reported by the owner as 12 to 15 minutes at best and over 25 minutes on average; the log-line figure of 3 to 4 minutes is withdrawn, see the changelog), a memory guard that respects a cgroup limit, and 400 px thumbnails by default; the page was killed by its memory limit twice that day (see the changelog); the sub's 6 to 7 ms offset judged inaudible as a delay |
| Nov 4 | The seek-bar hover stutter is gone with the full rig (Vantec and CamillaDSP in the path), on several files (owner's report; the instrumented confirming run was not repeated) |
| Nov 8 | seekthumbs: the data read per thumbnail cut from 5.7 to 1.4 MB on an H.264 remux and from 10.5 to 1.6 MB on a 4K HEVC remux (decode the seek keyframe's own packet and drain the decoder, instead of reading on until a frame comes out); frame timestamps equal to the old way on 60 of 60 and 10 of 10 checked thumbnails; the silent fallback from a failed WebDAV read to the mount removed (it had cost 47.6 GB on one film); a first batch of 14 films (5,566 thumbnails, 11 GB received in total, 88 to 315 s per film, no failed reads); Spatial-Lab added (a 3D test bench for the 5.1.2 room), its `.deb` installed on the rig laptop the same day |
| Nov 11 | Roomtone control page: the sound field is now a 3D view of the room (drag to turn it); watched on the rig (owner's report, 2026-12-21; date not recorded) |
| Nov 15 | Roomtone's real-scene test on one 60 s film scene, with microphone calibration: the scene's balance holds above 200 Hz, but the tool's self-check shows this scene cannot detect dialogue loss |
| Nov 16 | Spatial-Lab used with real sound on the rig (owner's report): it finds the USB interface and the CamillaDSP links and plays; the first listening found channels on the wrong speakers, fixed in 0.1.1, whose channel order is not yet confirmed |
| Nov 26 | seekthumbs: thumbnails for streamed films, built while the film plays and dropped when mpv closes; about 2 MB read per thumbnail, about 2 GB for a 157-minute 4K stream, no measurable effect on playback; confirmed on the rig with uosc |
| Dec 20 | Player updated to `mpv-object-audio` 0.2.0 (mpv 0.42, engine v0.8.0, bridges v0.10.0): engine and bridges load and render; on 2026-12-21 the same engine and bridges played through the DAC with frame-packed 3D on the projector, through the 3D player ([status.md](docs/status.md)) |
| Dec 21 | Frame-packed 3D: an MVC 3D Blu-ray (Atmos) and a half side-by-side film played from the Plasma desktop as frame-packed 3D on the projector, sound in sync, the projector back on the desktop afterwards ([mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking)); `mpv-object-audio` hands 3D films and discs to it, and opens `.iso` files |
| Dec 22 | [Foyer](https://github.com/praveenchandrahas/foyer), a browser catalogue for the library: best version chosen from the audio tracks, Continue Watching, My List, and 73 famous scenes to jump to (films, Game of Thrones, House of the Dragon); playback started from the page |
| Dec 29 | Foyer: a score (what each speaker was sent, second by second) and a receipt for every showing; it followed a real showing of The Martian on the rig, and its receipt said, correctly, that CamillaDSP gave no levels (the USB interface was unplugged), so no film has been recorded through the room correction yet. A picture lane on each film's page from the seekthumbs previews (all 102 films with thumbnails done within three minutes) and fixed questions to the library; the room drawn from Omniphony's measured layout; blind tests and an evening programme (tested with a stand-in rig only); and, as research only, the cast named on a paused frame (pauses in The Martian named four of its actors; the owner reports it works) ([Foyer](https://github.com/praveenchandrahas/foyer#what-the-room-did-scores-and-receipts)) |
| Dec 29 | Foyer, later the same day: Spatial-Lab started and stopped from the room page; a ticket wall and the room's records; a five-minute guest tour with captions shown by mpv on the projector; booth mode; "Where was that?", a listening game that moves a sound around the real speakers through Spatial-Lab; following one actor across the library (research only); find a scene by describing it, with the vectors copied to Google Drive while nothing plays. All tested with stand-ins only (a stand-in theater-ctld, player and models; "Where was that?" against a real Spatial-Lab with no sound card); none yet run on the rig ([Foyer](https://github.com/praveenchandrahas/foyer#status)) |

Every problem met on the way, with cause and fix, is in [docs/omniphony-debugging.md](https://github.com/praveenchandrahas/mpv-object-audio/blob/main/docs/omniphony-debugging.md).

### The `mpv-atmos` command

[`scripts/mpv-atmos`](https://github.com/praveenchandrahas/mpv-object-audio/tree/main/scripts/mpv-atmos) is a reference copy of the wrapper: `--ad=orender` with the engine and bridge paths,
VAAPI decode, `--vo=gpu-next` on Vulkan, `--target-peak=60 --tone-mapping=bt.2390`, a Mitchell downscaler with linear,
corrected downscaling, and debanding. [`scripts/mpv-atmos-overlay-off.lua`](https://github.com/praveenchandrahas/mpv-object-audio/blob/main/scripts/mpv-atmos-overlay-off.lua) switches the
trajectory overlay off at file load. Paths are from the author's machine; adjust them.

## Tuning and automation (the CamillaDSP stage)

The most measured part of the project, and the newest. A Z906 hands every channel's bass to its sub, which together with
the room gives one big bass hump near 60 Hz, so the stage is tuned from recordings made at the listening seat.

| Part | What it does | Where |
|------|--------------|-------|
| **Auto-routing** | Starts with the system, links mpv to CamillaDSP to the USB interface by itself, falls back to a direct route; `eq ensure` starts CamillaDSP and the router if they are down | `scripts/theater-route`, `scripts/install-autoroute.sh` |
| **EQ switch** | `eq off` / `eq on` / `eq toggle` / `eq status`: bypass all DSP instantly, mid-film | same script, installed as `eq` |
| **Preset switcher** | Writes the CamillaDSP config for a named bass preset plus alignment, heights processing and upmix, validates it, restarts the service and relinks. With no arguments it loads the **standing profile** | `scripts/set-eq.py`, `scripts/make-default.sh` |
| **Heights processing** | LR4 high-pass at 140 Hz on the heights, their bass summed into the LFE, fitted tone filters and a +1.0 dB trim (`--heights`, `--heights-tone`) | `scripts/set-eq.py` |
| **Upmix** | Stereo to 5.1.2 (fixed matrix, or adaptive with `stereo-ad`) and 5.1 bed to 5.1.2 (`--upmix=stereo\|stereo-ad\|bed[:flavour]`), three flavours each | `scripts/upmix.py` |
| **Adaptive ambience engine** | Streaming STFT process that separates direct sound from ambience and feeds only the ambience to the surrounds and heights; about 4 % of one core and 21 ms on the rear feeds only, per [runbook.md](docs/runbook.md) (not re-measured on the live rig); started by the router, falls back to the fixed matrix if it does not come up | `scripts/upmix_engine.py` (`eq engine`) |
| **Automatic profile** | Chrome playing selects the stereo upmix; for mpv the source is read over IPC (Atmos is film, 5.1 is bed, stereo is stereo upmix); idle is film | `scripts/theater-route` (`eq mode`, `eq source`) |
| **Measurement kits** | Chirp delay test, sweep test, sub test, dialogue test, early-reflection analysis, bar test, upmix evaluation | `tools/` (see layout below) |
| **Tests** | Router and config-generator tests (51 router checks) that need no audio hardware | `tests/run.sh` |

Current tuning is the **standing profile**, `./scripts/set-eq.py` with no arguments (`--set=drone2 --align --heights
--heights-tone`), installed by `scripts/make-default.sh` and applied by `eq ensure` whenever `mpv-atmos` starts:

- **`drone2`** bass preset: cut-only, strong thump with the 63 to 92 Hz drone tamed ([tuning-log](docs/tuning-log.md)).
- **`--align`**: per-speaker delays and trims so that the seven full-range speakers arrive within about 0.2 ms of each other at the seat in the first sweep run (the sub arrives 6 to 7 ms later; at this seat that is judged inaudible as a delay, so it is left as it is, though its phase against the bed at the crossover is still open; see A3 and [alignment](docs/alignment.md)).
- **`--heights`, `--heights-tone`**: the heights cannot reproduce bass, so it goes to the sub, and their tone is moved towards the bed's (about 1 dB rms closer; see A4).

![Predicted effect of drone2 at the seat](docs/img/bass-response-drone2.png)

![Verification summary](docs/graphs/10_verification_summary.png)

*Values as recorded in [status.md](docs/status.md) and [alignment.md](docs/alignment.md), from the 2026-10-23 sweep runs; the raw recordings are not in the repository.
The heights' bass "before" figure is the heights alone with no sub feed (41 dB rms per analysis bin, about 27 dB with 1/6-octave smoothing).*

The upmix presets are measured offline only, on synthetic test signals; on the rig they have been tried by ear on real material, and the adaptive ambience engine has run against real PipeWire (owner's report, 2026-12-21; dates, preferred flavours and rig latency or CPU not recorded). The adaptive ambience engine (`scripts/upmix_engine.py`, used by the stereo upmix by default, with an automatic fall-back to the fixed matrix) separates
instrument from ambience far better than the fixed side-signal matrix on synthetic harmonic notes, and no better on noise
([tools/upmixtest](https://github.com/praveenchandrahas/linux-theater-dsp/blob/main/tools/upmixtest/README.md)). The metric is the ambience kept in the surrounds minus the instrument leaking into them, in dB. It says nothing yet about music:

![Adaptive ambience vs fixed matrix](docs/graphs/11_upmix_adaptive_vs_fixed.png)

### Daily use

You do nothing: start `mpv-object-audio` (or the backup, `mpv-atmos`) and within half a second its channels are linked through CamillaDSP. This has been in daily use on the rig since early November 2026, through many reboots with the USB interface connected (the owner's report; dates not recorded), and it is also covered by simulated tests (see the table below).

```bash
eq status    # what is routed where right now, which preset is loaded
eq off       # bypass: bass EQ, delays and level trims all off
eq on        # back to the tuned sound
eq toggle    # flip, handy on a keyboard shortcut
```

More in [docs/runbook.md](docs/runbook.md); when something misbehaves, [docs/troubleshooting.md](docs/troubleshooting.md).

## How much is measured?

Claim by claim in [docs/status.md](docs/status.md) (updated 2026-12-29). "Measured" means measured with one microphone, at the seat unless a run says otherwise. In short:

| Measured, and confirmed by listening, a second run or daily use | Measured once, not confirmed afterwards | Not yet tested on the real system |
|---|---|---|
| Bass voicing (`drone2`), by recordings and listening | Level trims: within about 2 dB in each run, but the same speaker moves by up to about 2.5 dB between runs (mic position) | Rig latency and CPU of the adaptive ambience engine (it runs on the rig, but only its offline figures exist) |
| Speaker delays: the seven full-range speakers within 0.2 ms of FL in sweep run 1 (up to 0.6 ms in run 2, mic moved). **The sub arrives 6 to 7 ms after FL; left uncompensated (inaudible as a delay here, crossover phase open)** | Five-position autocal run (2026-10-28): delays adjusted by up to 0.9 ms from the five positions' means; the bass checks failed, so no bass EQ came from it, and no measurement after applying it | Spatial-Lab's channel order after the 0.1.1 fix |
| Live Atmos object rendering through the whole chain; DTS:X as objects on a real film; auto-routing, automatic profile switching and the `eq` switch, in daily use (owner-reported, dates not recorded) | Heights bass management: heights + sub within 2.6/2.7 dB rms of the bed over 40-400 Hz (the heights alone: 41 dB). Heights tone: 3.1/3.5 dB rms from the bed against 4.5/4.1, about 1 dB closer, inside the run-to-run noise. Trim lowered to +1.0 dB, not re-measured | Spatial-Lab's predicted image directions (computed from the speaker gains, not measured or listened to) |
| Services and standing profile start at boot (2026-10-24, away from the rig); rebooted with the interface connected many times since (owner) | Sub range: harmonics below 3 % down to about 40 Hz, usable to 36 Hz, nothing usable under 22 Hz | The intro film played on the rig (its files are measured; playback is not) |
| Lip-sync: the author's listening, not measured | Early reflections: FC and FR meet the ITU-R BS.1116 limit; FL and both heights exceed it by one reflection each; panel effect untested | The 2026-12-20 player binary through the DAC (its engine and bridges are confirmed through the DAC and the projector by the 3D player, 2026-12-21), and its level against `mpv-atmos` (it applies -8 dB dialogue normalisation; the old engine may not have) |
| Dialogue kit (2026-10-24): STIPA-style STI 0.79 to 0.83, dialogue 13 to 18 dB above the noise; centre has +5.7 dB boom and -3.3 dB presence; also the author's listening | Polarity: all speakers in phase | |
| Spatial-Lab plays with real sound through PipeWire on the rig (owner, 2026-11-16); the upmix presets by ear on real material, the adaptive engine on real PipeWire, Roomtone's 3D view and the `.deb` install on the rig (owner, 2026-12-21; dates not recorded) | Real-scene test (2026-11-15, one scene): balance holds above 200 Hz; that scene cannot detect dialogue loss | |
| seekthumbs: thumbnails for a streamed film built during playback with no dropped frames (2026-11-26); the hover stutter gone with the full rig (owner, 2026-11-04) | | |
| Frame-packed 3D from the Plasma desktop: an MVC 3D Blu-ray (Atmos) and a half side-by-side film (DTS 5.1) on the projector, A-V 0.000, the projector back on the desktop afterwards (2026-12-21); Foyer in the browser, starting and stopping playback (2026-12-22), and naming the cast on paused frames of The Martian (research only; owner, 2026-12-29) | | 3D: MV-HEVC files and MakeMKV's MVC-in-MKV (one such file decodes both eyes, not yet watched), the automatic 3D hand-over and the double-clicked `.iso` on the projector. Foyer: a scene jump watched on the projector, the M key that saves a scene, a film recorded through the room correction (none yet: the USB interface was unplugged at the first recorded showing), and a blind test or the evening programme on the rig (tested with a stand-in rig only) |

**Open:** a rattle or buzz in loud bass scenes. The author hears it as sub-cabinet rattle; steady tones at -14 dBFS do not
reproduce it, and the Dolby Amaze recording shows no fixed 100 Hz line that would separate cabinet rattle from a room mode. In the hot sub run the recording peaks at the same level on eight tones, which points at a limit in the
chain that has not been located. Since then the owner has run another bass test that found which frequencies and at what volumes cause the rattle, in the cabinet and in the room, and recorded it (reported 2026-12-30; results not yet written up here). The planned kit at -8 and -3 dBFS was not run ([tools/subtest](https://github.com/praveenchandrahas/Roomtone/blob/main/tools/subtest/README.md)).

## Uncertainty

One room, one seat (plus one five-position run around it, used only for delays), one microphone (a Dayton iMM-6S on its own USB clock), no absolute level calibration. The microphone was not in exactly the same spot between the two sweep runs, so
single frequency bins moved by 3 to 7 dB and one speaker's level by about 2.5 dB; read band averages, not single points. Differences under about 2 dB per band or 0.03 STI are within
repeatability. The capture chain caps at about -6 dBFS in the hot sub run, and its floor above 4 kHz may set the noise values. STI is a STIPA-style estimate without auditory masking, not a certified measurement. The
"after" bass curve in A1 is computed, not recorded. The analysis code (sweep, sub, dialogue, reflection and rattle analysers) was written with an AI assistant, checked against simulated rooms and REW exports, and used on real recordings in the author's room (a predicted against recorded bass change agreed within about 1 to 2 dB); it has not been repeated by another person or a second tool. Where a number matters, check it against
the raw REW exports in `data/rew/`.

## The intro film

[`intro/`](intro/) generates an 85 second original cinematic for this 5.1.2 rig, "A file becomes a room": HDR10 picture and sound from one score (shadow detail, object panning, a scope-to-16:9 opening, height channels, the Rec.709 gamut, HDR10 tone mapping, dynamics), a synthetic voice-over, and positions pre-rendered to speaker channels (not Dolby Atmos, no objects at playback). The video files are built from the source, not stored here. Checked by measuring the files; **not yet watched, listened to or played on the rig**. Details and stills: [docs/intro.md](docs/intro.md).

## Film II: One Drop

[`film2/`](film2/) holds *Wavefront: One Drop*, a 109 second single continuous shot: one drop of light leaves the screen, rises through a storm, falls into a river, runs down a gorge to the sea at sunset, climbs to the edge of space and dives home, then the Wavefront title. Picture in HDR10, sound pre-panned to this rig's 5.1.2 layout. The final 1920 x 1080 render (Cycles at 192 samples, Eevee for the room and the landing) took about 7.5 hours on one rented RTX 4090 and cost about US$2.94 (US$3.25 with the GPU tests), under a cap of US$6.50. The HDR10 and SDR files with the 8-channel mix are in the [film2-v1 release](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/releases/tag/film2-v1); a 360p preview and stills are in [Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code#showreel).

## Repository layout

```
docs/        the documentation (start with architecture.md and runbook.md); docs/graphs/ holds every graph, docs/img the diagrams
scripts/     preflight (read-only health report), collect-versions.sh, clone-all.sh, test-all.sh
intro/       the source of the 85 second intro film (docs/intro.md)
tools/       the figure and diagram generators: make-graphs.py, make-recording-graphs.py, make-verification-figures.py,
             make-architecture-diagram.py, make-system-overview.py, build-writeup-page.py
             (they read the other repositories: set-eq.py from linux-theater-dsp, REW data and analysers from Roomtone (formerly theater-measurement))
```

Everything else (router, upmix engine, player installer, thumbnails, measurement kits) is in the repositories listed above.

## Quick start on a new machine

An ordered list for rebuilding the whole rig on a new laptop or the planned desktop is in [docs/rebuild-checklist.md](docs/rebuild-checklist.md) (it also records which upstream release tags match the installed Omniphony and harletty-bridge, and how sure each match is). Two steps cover the software. Start from Kubuntu 24.04 (or another Ubuntu 24.04 derivative) with PipeWire running, the 7.1 USB interface plugged in, and [CamillaDSP](https://github.com/HEnquist/camilladsp/releases) installed as `/usr/local/bin/camilladsp` (not scripted yet; see [docs/installation.md](docs/installation.md)).

**1. The player: Omniphony, harletty-bridge and mpv-omniphony, as the `mpv-object-audio` command.**

```bash
git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre && ./sdht/scripts/clone-all.sh     # all repositories, side by side
cd mpv-object-audio
./scripts/object-audio-install.sh deps      # prints one apt line (a few tools and libraries); run what it prints
./scripts/object-audio-install.sh           # downloads the player, the engine and the decoder bridges as prebuilt releases; nothing is compiled
mpv-object-audio film.mkv                   # or right-click a film in Dolphin -> mpv-object-audio
```

Everything goes into `~/.local/opt/mpv-object-audio`; the installer stops, and leaves the installed version as it was, unless the new player loads the engine and all three bridges. Re-running it updates to the latest releases and keeps the replaced version in `previous/`. [`mpv-object-audio`](https://github.com/praveenchandrahas/mpv-object-audio/tree/main/scripts/mpv-object-audio) carries the video settings described under [The `mpv-atmos` command](#the-mpv-atmos-command) and is independent of `mpv-atmos`. The installer also adds a Dolphin right-click submenu (play, fullscreen, play with log, show streams) and an "Open with" entry. `scripts/object-audio-install.sh status` and `remove` do what they say. Details and caveats: [docs/installation.md](docs/installation.md#mpv-object-audio-the-omniphony-player-stack-2026-10-25).

**Optional: seek-bar thumbnails for a film library.** As of 2026-11-08 it reads about 1.7 MB per thumbnail (14 films, 5,566 thumbnails, 0.4 to 1.8 GB and 88 to 315 s per film), where earlier builds read tens to hundreds of MB per thumbnail and took 12 to 25 minutes or more per 4K film; the table below and the seekthumbs README give the before and after and what is still open. The figures in the rest of this paragraph are the earlier history. [seekthumbs](https://github.com/praveenchandrahas/seekthumbs) makes small preview thumbnails (about 1 MB per film at the old 240 px width; the default is now 400 px, roughly 2 to 3 times that, not yet measured on a real film; kept in a local folder) and a replacement `thumbfast.lua` shows them on the mpv seek bar without opening the film a second time. It builds them when you first play a film (gently, next to the playback) or as a batch; releases of the same film share one set, and `skip_tv` / `exclude` leave out what you do not want. There is also a local web page (`seekthumbs.py serve`) where you tick the films you want, start, pause, resume and stop, and watch the speed, the network use, the time per film and the coverage. On the owner's debrid mount one 4K remux took 18 minutes to build in a batch pass (wake 4 min, probe 2 min, read 12 min at 0.5 thumbnails/s), mostly latency: the first touch of a cold file took 24 s to 4 min, reads elsewhere in the file about 1.5 s each, and 8 parallel reads were only about 1.1-2 times faster than one after another. Reading through the debrid server's WebDAV address instead of the mount (2026-10-28) changed the failure rate (no failed reads in the films whose logs were checked) but, by the owner's account, not yet the time: no film in that queue finished in under 12 to 15 minutes and the average was over 25 (an earlier version of this paragraph said 3 to 4 minutes, from log lines; that is withdrawn). One film stalled for a visible reason (it took 17 minutes: Decypharr logged 503s and then a `bytes_limit_reached` refusal and disabled the account; the refusal came from Decypharr's side, since Stremio, DebridMediaManager and Real-Debrid's own download page kept working meanwhile, and the owner has unlimited bytes at Real-Debrid with only the 250 calls a minute and a fair-use policy as known limits; the queue's volume, about 65 MB received per thumbnail, is the likely trigger, and what Decypharr's limit is remains unknown). On 2026-11-08 a 1080p H.264 remux build read 1.4 MB per thumbnail instead of 5.7 MB, and a 4K HEVC remux 1.6 MB, with a keyframe-flush read (see the seekthumbs README); the old open-ended reads that averaged 65 MB are the cost that settings and bounded reads are meant to remove; the page is meant for choosing a set; the README lists the measurements and what they do and do not show. The hover preview has been confirmed in real mpv with uosc (2026-10-27); the on-play build trigger and the rest of the viewer have so far been run only against a mocked mpv. Setup and caveats are in its README.

| | Before | Now (2026-11-08) |
|---|---|---|
| Data read per thumbnail | 46 to 211 MB through the mount (two builds measured: 46 MB on a 43.8 GB film, 211 MB on a 4K on-play build); 5.7 to 10.5 MB over bounded HTTP reads (two films) | **1.7 MB on average, 5.8 MB at worst** (14 films, 5,566 thumbnails) |
| Data received per film | 47.6 GB and about 99 GB on two builds through the mount | **0.4 to 1.8 GB** |
| Time per 4K film | 12 to 15 minutes at best and over 25 on average in the October queue (the owner's account); about 18 minutes for the first 4K build through the mount | **88 to 315 s**; 2 minutes on average over 25 films in the second batch (about 33 minutes for the whole first batch of 14, with 13 more releases aliased in seconds) |
| Failed reads | 101 of 300 through the mount in one test; stalls and an account block in the queue | 0 of 5,566 in the first batch; 94 of 4,150 (2.3 %) in 10 films of the second, all in 4 films hit by bursts of connection resets |
| Failed films | a silent fallback to the mount hid them (and cost 47.6 GB) | Real-Debrid's WebDAV answers 503 "Service is temporarily unavailable" for some releases (4 in the first batch, 11 of 28 probes in the second) while the same file reads through the mount; they are recorded with the status and body and retried after 1 h, doubling to 12 h, never read through the mount |

*How to read this:* the columns are not a controlled comparison. The worker count, the read method and several other things changed between them, and the "before" figures are single builds. The big steps were reading over HTTP instead of the mount, bounded reads, and the keyframe flush (decode the seek keyframe's own packet and drain the decoder instead of reading on until a frame comes out), which on the same 4K film cut the read from 10.5 to 1.6 MB per thumbnail. The frames matched the old way on all 70 thumbnails that were checked (frame timestamps, not pixels), and the owner viewed the thumbnails of one 4K Dolby Vision film and found them correct.

*Streams (2026-11-26).* A film streamed over http(s) has no place in the library, so seekthumbs now builds its thumbnails while it plays (`install-viewer --live`): one every 10 s, the gaps halved so the bar fills evenly, raw frames the viewer shows without starting any program, all dropped when mpv closes. On a 157-minute 4K HDR10 stream (74.6 GB) that was about 2 MB read per thumbnail and about 2 GB for the whole film, 1 to 2 thumbnails a second at 8 parallel reads, and mpv's cache and dropped frames did not change while it ran; the owner confirmed the thumbnails on the seek bar with uosc. Bursts of dropped connections are waited out rather than ending the build. Details in the [seekthumbs docs](https://praveenchandrahas.github.io/seekthumbs/usage/). How the author's Stremio hands its streams to `mpv-object-audio` (a Chrome profile, a playlist watcher) is in [docs/stremio-handoff.md](docs/stremio-handoff.md).

*Not pursued:* throughput levels off at about 3 to 4 reads a second whether 10 or 16 reads run in parallel, and the cause was never established (the process used about one core in two `htop` snapshots, a single-process limit being the untested guess). At the owner's 200 Mbps line a film now takes about 2 minutes, so there is nothing to gain by finding out. *Still open:* why Real-Debrid's WebDAV refuses certain releases (see the second batch in the seekthumbs README); the connection-reset bursts and the lost thumbnails they cause; Dolby Vision profile 5, older PyAV builds and a pixel-level comparison are untested.


**Optional: a film browser in mpv.** [mpv-shelf](https://github.com/praveenchandrahas/mpv-shelf) (Ctrl+b) browses the same library folder as a poster grid with Continue Watching, search and title pages (posters and synopses from TMDB with your own free key; works without), groups releases into one card per film, and plays by file path so seekthumbs and the Atmos wrapper keep working. Version 1; like the viewer above it was tested against a mocked mpv, and on 2026-10-28 the owner reported the TMDB key configured, the scan run and everything working on the rig (no details recorded). It was installed on the rig on 2026-10-27 (635 files became 195 entries); the first TMDB run was cut short by a dropped TLS handshake and now retries, and the owner confirmed the same evening that Ctrl+b opens it in real mpv (posters and playback from a card not yet reported).

**Optional: frame-packed 3D.** [mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking) builds a second mpv (`build-ffmpeg-mvc.sh`, then `build-mpv-3d.sh`) that plays 3D Blu-ray discs (MVC) and side-by-side or over-under files as frame-packed HDMI 1.4 3D, with Atmos through Omniphony. `sudo ./install-lease-setup.sh` installs the one root helper that lets it borrow the projector from the Plasma desktop (it lists what it installs; `--uninstall` removes it). Then `mpv-object-audio-3d FILE-or-DISC.iso`, or just `mpv-object-audio`, which hands 3D over by itself. **Evidence level:** played on the rig on 2026-12-21 (an MVC disc with Atmos, and a half side-by-side film), on Intel Iris Xe with Plasma 5.27 and a BenQ W1070 only. **Limits:** 1080p frame packing tops out at 24 frames a second, so high-frame-rate 3D drops frames; discs must be unencrypted; a disc seeks backwards only within mpv's cache (`bd3d.py mux` saves a freely seekable file); Plasma 6 (the 26.04 upgrade) is not yet checked.

**Optional: the front of house in the browser.** [Foyer](https://github.com/praveenchandrahas/foyer) lists the same library at `http://127.0.0.1:8686` with posters, search and filters, Continue Watching shared with mpv-shelf, My List, and saved scenes to jump to (from your own scene book, placed by picture fingerprints so they land right in any cut, or, if you give it a Gemini key, placed by Gemini Vision from the film's frames: that sends the title, synopsis and a few small frames per scene to Google; Foyer no longer ships a scene book of its own); it chooses each film's best version from its audio tracks rather than its size, so an original mix wins over an added remix. `foyer service` installs it as a user service that starts at boot; `foyer restart`, `foyer status` and `foyer logs` look after it. Since 2026-12-29 it also writes down what each speaker was sent while a film plays (a *score*, read from theater-ctld's level stream) with a *receipt* per showing (how the file arrived, stalls, dropped frames, each speaker's loudest peak, clipped samples, and "not measured" for anything not read); shows a film's score on its page as a picture lane (relative brightness and colour of the seekthumbs previews, not light on the screen) and four sound lanes, Screen, Surrounds, Ceiling and Sub; answers fixed questions about the library (brightest or most colourful stretch, longest near-black, which is the W1070's weak spot, most sound overhead, biggest quiet-to-loud jump, longest deep bass); draws the room from Omniphony's measured layout; runs blind tests (one scene under EQ on and off, or two upmix flavours, in an order only Foyer knows, levels matched through mpv's volume from round 2) and an evening programme (the reel, then the film, with an interval in a quiet stretch once the film has a score); and, as research only (InsightFace's model licence), names the cast in a paused frame. Foyer only reads theater-ctld and mpv; every switch is one of theater-ctld's own actions, made with the player closed during a blind test. Details: [Foyer's README](https://github.com/praveenchandrahas/foyer#what-the-room-did-scores-and-receipts).
**Evidence level:** used in Chrome on the rig and starts and stops playback in `mpv-object-audio` (2026-12-22); its tests pass; the screenshots in its README use a made-up library. Of the 2026-12-29 additions: the recorder followed a real showing of The Martian, whose receipt said, correctly, that CamillaDSP gave no levels (the USB interface was unplugged), so the sound lanes and sound questions are still empty and no film has been recorded through the room correction; the picture lanes and picture questions ran over the 102 films with thumbnails; the cast was named on pauses in The Martian (the owner reports it works), and portrait tests on three films named 253 of 255 correctly, with no name from another film's cast; blind tests and the programme have run only against a stand-in theater-ctld and player. Open: [status.md](docs/status.md#checks-still-to-do).

**2. The DSP and routing: CamillaDSP profile, router and the `eq` command.**

```bash
cd ../linux-theater-dsp                         # the upmixers are part of this repository
./scripts/make-default.sh                   # writes and loads the standing profile, installs the router and `eq`, enables the services
```

Then run `../sdht/scripts/preflight` (read-only health report) before the first film. Speaker layout, Omniphony's own configuration and the room-specific numbers (delays, trims, EQ) are the owner's and must be re-measured for any other room; see [docs/runbook.md](docs/runbook.md).

*Status:* step 1 was run on the rig on 2026-10-25 (engine v0.7.0 and bridges v0.9.0 loaded; an Atmos TrueHD clip and a DTS:X clip played and were heard; DTS:X decoding as objects was later confirmed by the owner on a real DTS:X film (the date of that play was not recorded; the checklist item was ticked off on 2026-10-29)). On 2026-12-20 the installer, which no longer compiles mpv, replaced that player with engine v0.8.0, bridges v0.10.0 and mpv 0.42; an Atmos and a DTS:X clip started the object renderer, with no sound output and no window, so sound through the DAC and the picture on the projector are still to be checked on this version. Not recorded for either version: the level against `mpv-atmos` (the new engine applies a -8 dB dialogue normalisation on the Atmos clip); see [docs/todo-fill-in.md](docs/todo-fill-in.md) and `scripts/preflight playing` / `compare`.

## Versions on the reference laptop

Recorded on the rig: the laptop and the system parts on 2026-10-24 (`scripts/collect-versions.sh`), the current player on 2026-12-20 (its installer's `VERSIONS` file), and file checksums on 2026-11-01 (`scripts/capture-pins.sh`). Paths, sizes and checksums are in [docs/installation.md](docs/installation.md#2-player-stack) and [docs/rebuild-checklist.md](docs/rebuild-checklist.md#pins-recorded-on-the-rig).

| Part | Version |
|------|---------|
| Laptop | TIMI Mi NoteBook Ultra: Intel Core i5-11300H, 15.4 GB RAM, Intel Iris Xe (VAAPI driver iHD 24.1.0, Mesa Vulkan 25.2.8) |
| Operating system | Kubuntu 24.04: Ubuntu 24.04.5 LTS, kernel 7.0.0-38-generic, KDE Plasma on Wayland |
| Audio | PipeWire 1.0.5 (48 kHz, quantum 1024), WirePlumber 0.4.17, CamillaDSP 4.1.3 (05e9cfc) |
| Player in use: `mpv-object-audio` (installed 2026-12-20) | Omniphony engine (liborender) v0.8.0, ABI 0.12; harletty-bridge v0.10.0, bridge API 0.6.0 (built against Omniphony commit 353e135); mpv-omniphony release `mpv-v0.8.0`, mpv v0.42.0-75-g65d88ee54, upstream's AppImage, unpacked |
| Its predecessor (2026-10-25 to 2026-12-20) | engine v0.7.0, ABI 0.12; harletty-bridge v0.9.0, bridge API 0.6.0; Omniphony commit 55af2c5; mpv-omniphony commit b84a7c7, mpv v0.41.0-72-ge006f5ca0, built from source |
| Backup player: `mpv-atmos` (kept, not updated) | liborender 0.3.0 from omniphony-studio 0.4.2; a harletty-bridge build with bridge API 0.3.0 (it carries no version number); mpv 0.41.0 with the mpv-omniphony patches, built 2026-08-02 against FFmpeg 6.1.1 and libplacebo 6.338.2 |
| Measurement | Room EQ Wizard 5.31.3 |

Neither player uses an `mpv.conf`: the options are passed by the wrapper scripts. `mpv-object-audio` keeps its own configuration folder, `~/.config/mpv-object-audio`, so it does not share key bindings or scripts with plain mpv.

Still not recorded: the contents of the shared engine configuration `~/.config/omniphony/config.yaml`, and a version listing taken with the USB interface plugged in and a film playing (the 2026-10-24 run had neither). The full checklist is [docs/todo-fill-in.md](docs/todo-fill-in.md).

### Resource use

Measured 2026-10-28 and 29 with [`scripts/resource-log`](https://github.com/praveenchandrahas/Roomtone/blob/main/scripts/resource-log). Two short runs on small local files (Atmos, DTS:X) and one 10-minute run streaming a 71 GB 4K Dolby Vision remux from the Decypharr mount. Small files: no xruns or drops, mpv 19 % and 48 % of one core, CamillaDSP load under 4.5 %. 4K stream: decoder drops 0, 7 display-path drops, A/V sync max 32 ms, mpv 22 % of one core and about 1 GB, GPU render engine 40 % and video decode 5 %, 51 C (max 65 C) without throttling, RAM 6.6 GB; the network pull averaged 166 Mbit/s against the film's 61 Mbit/s average bitrate. **The 37 PipeWire xruns and 116 CamillaDSP buffer-empty lines in that run** were the first in any run. Lined up by time and with the owner's account: clean for the first 6 minutes bar two isolated lines; an xrun cluster at 364 to 398 s (mpv's audio stream 25 of the 37, mpv CPU up to 64 %) while he hovered over the seek bar, which he noticed as an A/V stutter; and 7 short buffer-empty episodes at 512 to 581 s, with no xruns, while he skipped 10 s at a time (a flush at each seek is expected). A 2-minute repeat reproduced the hover stutter (110 s clean, then mpv at up to 101 % of a core, 14 dropped frames and 16 xruns); the old seek-bar viewer sent an overlay on every mouse move and has been changed, but three retests still stuttered (the last, 12:46, after re-installing the script: 14 dropped frames and 58 xruns in 16 s, mpv at 65 to 102 % of a core, no network traffic or I/O stall involved); which mpv thread carries the load is the next measurement (`resource-log` now records it) and the cause is not settled, though the owner reports the stutter itself gone on real playback as of 2026-11-04 (full rig, multiple files — see [docs/status.md](docs/status.md) for the closing note). Also open: the buffer-level probe has never read above 0, and there is no longer run or latency measurement. Figures: [load](docs/graphs/21_resource_load_by_run.png), [dropouts](docs/graphs/22_resource_dropouts_by_run.png), [data cost](docs/graphs/23_stream_and_thumbnail_cost.png), [the 4K run over time](docs/graphs/24_4k_run_over_time.png), [the hover repeat](docs/graphs/25_hover_run_over_time.png), [the second hover test](docs/graphs/26_hover2_run_over_time.png), [the third](docs/graphs/27_hover3_run_over_time.png); details and caveats in [docs/status.md](docs/status.md#resource-log-2026-10-29-4k-remux-streamed-from-the-mount).
The checks still to do at the rig are in [docs/status.md](docs/status.md#checks-still-to-do).

**Optional: a 3D listening test bench.** [Spatial-Lab](https://github.com/praveenchandrahas/Spatial-Lab) (added 2026-11-08) is for *listening* to the room rather than measuring it. A web page shows a model of the room with the seven speakers placed from the author's measured directions; dragging an object around (or playing a preset or recorded path) moves a pink-noise burst, or a loaded audio file, across the real speakers. A local Python engine does the panning (VBAP over the speaker directions, including the two heights), distance cues (level, air absorption, optional Doppler), per-speaker trim, delay and polarity (for phantom-image, precedence and comb-filtering demonstrations) and correlated against decorrelated copies (image width), and plays eight channels through PipeWire either straight to the USB interface (**Direct**, with optional distance alignment) or into `camilladsp-capture` (**Through**, so the room correction applies). It starts muted, clamps the master level to a ceiling (-40 dBFS until the author raises it), fades in over 3 s, mutes on Esc and when the page goes away, never sends anything to the sub output, and listens on 127.0.0.1 only. **Evidence level:** 30 automated tests pass (panning maths, level ceiling, fade-in, panic, watchdog, polarity, delay, decorrelation, server security, uploads, recordings), and the page ran in a headless browser (connects, live readouts, dragging moves the object). **On the rig:** the author has run it with real sound on the rig (reported 2026-11-16; earlier dates not recorded): `check` finds the USB sink and the CamillaDSP links, the engine starts on the author's `pw-cat`, and the page makes sound through the speakers. The first round found the channels on the wrong speakers and no easy way to send the object to the heights; 0.1.1 links by port index and adds speaker buttons, an Elevation slider and click-a-speaker, **not yet confirmed on the rig**. **Not yet done:** a recorded Direct-against-Through comparison, and anything about whether the imaging sounds as predicted (its predicted image directions are calculated, not measured); mic-based verification is deferred. The heights' distance, the ceiling height and the surround distance (the author's 3 ft against about 5 ft implied by the CamillaDSP delay and trim) are provisional in its layout file. It reads its own layout file, not Roomtone's; sharing one layout file is not done. It has its own `.deb` on its release page (installed by the author on 2026-11-08 and in use on the rig); it is not in the `sdht` meta package. Details: [docs/spatial-lab.md](docs/spatial-lab.md) and the Spatial-Lab README.

**Safety.** The sweeps and tone tests play loud, sustained low frequencies: start low, keep the sub away from your ears, and note that high-level tones can damage drivers. The height amplifier and speaker wiring are mains-powered and
should only be rebuilt by someone who knows what they are doing.

## Authorship and licence

The tuning decisions, measurements, listening tests and the build itself are the author's. The scripts, the analysis code and first drafts of these documents were written with Claude (Anthropic) in working sessions from 2026-10-20 (most of the code in the first five days, the status page, autocal, seekthumbs and mpv-shelf in the days after, and Spatial-Lab on 2026-11-08).
No script can be shown to be older than 2026-10-20; three early scripts and the `mpv-atmos` option block (dated Sep 2026 by its own header) were in hand before the code was written up here, and who wrote the option block is not settled by the repositories. The evidence and its limits are in [docs/script-ages.md](docs/script-ages.md). This includes the code that produces the numbers: the sweep, sub, dialogue (STI) and reflection analysers and the rattle detector. It has been checked against simulated rooms and against the REW exports, and it has been used on real recordings in the author's room (a predicted against recorded bass change agreed within about 1 to 2 dB).
It has not been repeated by another person or a second analysis tool.

**Licence: [Apache License 2.0](LICENSE)**, for all nine repositories. It lets anyone use, change and redistribute the work, including commercially, and it carries an explicit patent grant and a "no warranty" clause. Most of the project is integration of other people's software
(Omniphony, truehdd, CamillaDSP, PipeWire, mpv, ffmpeg and others); those keep their own licences and are not relicensed by this one. Where this project's code is combined with GPL software (Omniphony, CamillaDSP, mpv, and the harletty-bridge decoder libraries are GPL — see the next sentence), the combined program you run is GPL-covered,
but nothing in these repositories copies their code, so Apache-2.0 for the scripts is consistent. A third-party table is in the [mpv-object-audio README](https://github.com/praveenchandrahas/mpv-object-audio#licences-of-what-it-installs). **Checked 2026-11-04:** mpv-omniphony is GPL-3.0-or-later; harletty-bridge is more subtle — its own repository LICENSE is Apache-2.0, but the actual bridge libraries it builds and ships (the ones this project loads) are GPL-3.0-or-later as combined works (they link Omniphony's GPL `bridge_api`), by harletty-bridge's own stated terms. Apache-2.0 at the top of that repository describes most of its source, not the binaries you run.
Dolby, Dolby Atmos, DTS and DTS:X are trademarks of their owners; this project is not affiliated with or endorsed by them, and contains no copyrighted films, decoders or encoded media.

**What is public.** Everything except credentials. There are none in the repositories (they were scanned before publication); keep it that way: never commit tokens, `rclone.conf`, or anything under `~/.config` with secrets.

## Adapting this to your system

The files describe one particular rig and contain paths, names and numbers from it: a home-folder path, the Vantec 7.1 USB interface and its PipeWire node names, the speaker layout (5.1.2 with a Z906 and ceiling heights), delays, trims and EQ measured in one room, and the library and rclone mount paths.
**Change these to match your own system before running anything.** The delays, trims and EQ in particular are only valid for that room and must be re-measured for yours ([docs/runbook.md](docs/runbook.md)). Scripts that install anything say so before they do, and `scripts/check-installed.sh` and `scripts/preflight` only read.

## Checking the install and the tests

- `scripts/check-installed.sh [--diff]` compares the scripts installed in `~/.local/bin` with the repository copies. It is read-only: it writes nothing, installs nothing, uses no network and no `sudo`; when something differs it only prints the command you could run.
- Each repository has a GitHub Actions workflow (`.github/workflows/test.yml`) that runs its tests on GitHub's servers with read-only permissions and no secrets. It never touches your machine; your machine is not connected to GitHub in any way by this.

## Appendix: the main graphs

All twenty-one graphs are in [docs/graphs/](docs/graphs/) (index and sources in its [README](docs/graphs/README.md)); these are the nine
that matter most. Every figure says in its caption which parts are real REW data, which are computed from the filter definitions
in `scripts/set-eq.py`, and which are values quoted from the measurement reports. Figures 03, 06, 07, 08, 08b and 12 to 19 are drawn from the raw recordings by
`tools/make-recording-graphs.py` (the recordings themselves are not in the repository).

### A1. The bass problem and the drone2 fix

![Bass before and after](docs/graphs/01_bass_before_after.png)

The Z906 sends every channel's bass to its sub, and the room adds a strong mode at 56 to 63 Hz, so the seat sees a peak about 35 dB over the 300 to 400 Hz level at 63 Hz (about 31 dB averaged over 50 to 70 Hz, as quoted in fig 09). `drone2` takes about 6 dB off the peak and about 13 dB off the 63 to 92 Hz drone region, and keeps
the thump on purpose. The "after" curve is the sweep plus the exact filters, computed, not recorded.

### A2. Prediction against recording

![drone2 predicted vs recorded](docs/graphs/03_drone2_predicted_vs_recorded.png)

Tenet "freeport", direct against `drone2`, aligned on the part of the signal the EQ does not touch. The recorded band changes follow the filter curve with 1.4 dB rms
mismatch (the 40 Hz band is 3 dB deeper than predicted); neither recording clips.

### A3. Alignment: delays and trims

![Timing and level](docs/graphs/15_timing_and_level.png)

Redrawn from the recordings. The seven full-range speakers arrive within 0.26 ms (run 1) and 0.62 ms (run 2) of each other, against about 4.7 to 4.9 ms before the delays (two reconstructions of the same quantity); levels sit within about 2 dB in each run, and the same speaker
moves by up to about 2.5 dB between runs. The "before" arrivals are the measured ones minus the applied delay. **The sub (LFE) arrives 6 to 7 ms after the front left** (group delay near 15 ms at 50 to 100 Hz), yet its delay is
still kept equal to FL's. That offset is judged too small to hear as a timing error at this seat (about 2 m of path, nothing like an echo, and well under published audibility limits for group delay at these frequencies); what it can still change is how the sub and the bed add around the crossover, which is open. See [status](docs/status.md).

### A4. Heights: tone-match and bass management

![Heights tone](docs/graphs/12_heights_tone_before_after.png)

![Heights bass](docs/graphs/13_heights_bass.png)

The ceiling speakers have no output below about 125 Hz, so their bass is sent to the sub, and three fitted filters pull their tone towards the bed
(from 4.5 / 4.1 to 3.1 / 3.5 dB rms against the bed, 170 Hz to 12.5 kHz in the sweep analyser's report; the figure's own 1/6-octave smoothing gives 4.7 / 4.2 to 3.0 / 3.4). The mic moved a little between the two runs and single bins move 3 to 7 dB, so this is a
modest improvement of about 1 dB, inside the run-to-run noise, not a precise match. The bass curves line up with the bed by construction, since the sub plays the heights' bass; that shows the bass management works as designed, not that the bass is right.

### A5. The sub and the room modes

![Sub range and distortion](docs/graphs/06_sub_range_and_distortion.png)

![Hot sub run](docs/graphs/17_hot_sub_run.png)

"Clean" means harmonics below -30 dB (3 %), the analyser's own scale: about 2 % at 40 Hz at -14 dBFS, 5 % at 36 Hz (usable), 14 to 16 % at 25 to 31 Hz, nothing usable under 22 Hz. Compression is about 2 to 3 dB at 22 to 25 Hz and none above 35 Hz. The stepped-tone rattle hunt flags nothing (`16_rattle_hunt.png`);
the loud-scene buzz is still open ([status](docs/status.md)). In the hot run the recording peaks at the same level on eight tones from 31.5 to 71 Hz, which points at a limit in the chain
rather than a rattle; the recording cannot say where, and it means the distortion figures rest on a capture chain that is only shown to be clean up to the -14 dBFS test level.

### A6. Dialogue

![Dialogue](docs/graphs/07_dialogue.png)

Real recording of the dialogue kit in the room (dlg1.wav). The STIPA-style estimate is 0.79 with the measured noise (0.83 for the room alone), which is in the "excellent" band of the STI scale (above 0.75). Dialogue sits 13 to 18 dB above the room noise
in every octave band (uncalibrated levels). The phantom centre (FL + FR) scores 0.81 against 0.79 for the real centre, which is the same within repeatability (0.03). The centre speaker is not flat: +5.7 dB at 100 to 200 Hz and -3.3 dB at 2 to 4 kHz against 500 to 1000 Hz.

### A7. Early reflections

![Early reflections](docs/graphs/08_early_reflections.png)

Measured on sweep run 2: centre (-14.1 dB) and front right (-13.8 dB) meet the ITU-R BS.1116 limit of -10 dB; the front left exceeds it with one reflection at 5.1 ms (-8.4 dB, which is within the repeatability of the method),
and both heights have one almost as strong as the direct sound (-1.3 and -0.6 dB at 3.6 and 3.8 ms). The BS.1116 limit is written for ear-level listening rooms; applying it to ceiling speakers is a stretch, so read the heights as "strong early reflection", not "fail". There is no panels-off baseline yet, so this shows where the energy is, not what the panels do.
The summary bar chart is `08b_early_reflections_summary.png`.

### Also in the folder

| File | Shows |
|---|---|
| `02_filter_sets.png` | Predicted response of each bass preset, and the predicted bass-to-mids balance on the two test items |
| `09_before_after_summary.png` | Bass hump, bed level spread, arrival spread and the heights' bass gap, before and after |
| `10_verification_summary.png` | Delays, levels and heights results of the 23 Oct sweep runs |
| `11_upmix_adaptive_vs_fixed.png` | Adaptive ambience prototype against the fixed matrix (offline only) |

| `08b_early_reflections_summary.png` | Strongest early reflection per speaker |
| `14_tone_each_speaker.png` | Tone of each of the seven speakers against the bed |
| `16_rattle_hunt.png` | Stepped-tone rattle hunt |
| `18_amaze_buzz.png` | Dolby Amaze clip spectra |
| `19_presets_recorded_vs_predicted.png` | `thump20x` and `tight20x`, recorded against predicted |
| `20_room_modes.png` | Room modes in the LFE sweep, with the sub-range values quoted from the report |

Regenerate with `python3 tools/make-graphs.py`, `python3 tools/make-verification-figures.py` and, with the recordings, `python3 tools/make-recording-graphs.py --help` (numpy, scipy and matplotlib).
