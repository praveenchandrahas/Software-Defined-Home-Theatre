# The repositories

It is one project in nine repositories (split from a single repository on 2026-10-25, history preserved in each; mpv-shelf was added on 2026-10-26, Spatial-Lab, written new, on 2026-11-08, the 3D player on 2026-12-21 and Foyer on 2026-12-22).
This one, **sdht**, is the front door: the build log, documentation, results and graphs. Each repository now also has its own docs site (install
and usage reused from that repository's own README, not duplicated here).

| Repository | What it is | Docs site |
|---|---|---|
| **[sdht](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre)** (this one) | documentation, build log, measurements' results and graphs, `preflight` health report, `clone-all.sh` / `test-all.sh` / `check-installed.sh`, the figure scripts, the intro film's source | you're on it |
| **[linux-theater-dsp](https://github.com/praveenchandrahas/linux-theater-dsp)** | `eq` / `theater-route` (PipeWire routing), `set-eq.py` (CamillaDSP profiles: bass EQ, delays, trims, bass management), the stereo and 5.1-bed upmixers (`upmix.py`), the adaptive ambience engine (`upmix_engine.py`) with its offline test harness (`tools/upmixtest`), the systemd units, router tests | [docs](https://praveenchandrahas.github.io/linux-theater-dsp/) |
| **[mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio)** | installer and wrapper for the live Atmos / DTS:X player (Omniphony, harletty-bridge, patched mpv) | [docs](https://praveenchandrahas.github.io/mpv-object-audio/) |
| **[seekthumbs](https://github.com/praveenchandrahas/seekthumbs)** | seek-bar thumbnails for a read-only film library (an rclone or debrid mount): built when you play a film, as a batch, or from a local web page where you tick the films and start, pause and stop; one set shared by the releases of a film; and the mpv viewer script; and thumbnails for a film streamed over http(s), built while it plays and dropped when mpv closes (since 2026-11-26). Now (2026-11-08): about 1.7 MB read per thumbnail and 88 to 315 s per 4K film on the author's rig, from tens to hundreds of MB and 12 to 25 minutes or more before | [docs](https://praveenchandrahas.github.io/seekthumbs/) |
| **[mpv-shelf](https://github.com/praveenchandrahas/mpv-shelf)** | a Netflix-style film browser inside mpv (poster grid, Continue Watching, search, title pages) over the same library folder; plays by file path | [docs](https://praveenchandrahas.github.io/mpv-shelf/) |
| **[Roomtone](https://github.com/praveenchandrahas/Roomtone)** | `autocal` (measure the room through CamillaDSP and propose a correction), test signals, recording procedures and analysers (sweep, sub, dialogue, reflections, soundbar comparison, second-sub drift), microphone calibration (`miccal.py`), REW data, the local control page (live per-speaker levels on a 5.1.2 plan, EQ and profile controls, an autocal page) and the mpv status overlay (key **C**) | [docs](https://praveenchandrahas.github.io/Roomtone/) |
| **[Spatial-Lab](https://github.com/praveenchandrahas/Spatial-Lab)** | an interactive 3D test bench: drag a sound object around a model of the room in a web page and hear it move on the real speakers (VBAP panning in 3D including the heights, distance cues, per-speaker delay and polarity for phantom-image demonstrations, correlated against decorrelated noise, preset and recorded paths, an identify-each-speaker mode); a local Python engine plays through PipeWire either straight to the interface or through CamillaDSP, starts muted and has a level ceiling. Needs none of the other repositories. Has its own `.deb` (release page of that repository, not part of the `sdht` meta package) | [docs](https://praveenchandrahas.github.io/Spatial-Lab/) |
| **[mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking)** | the 3D player, `mpv-object-audio-3d`: the same mpv as `mpv-object-audio` with four patches and an FFmpeg build that decodes MVC, so 3D Blu-ray (MVC) plays as full-resolution frame-packed HDMI 1.4 3D, and side-by-side or over-under files switch the display into 3D too. It plays from a normal Plasma desktop by borrowing the projector through a DRM lease and handing it back afterwards, with Atmos through Omniphony as usual. `mpv-object-audio` hands 3D films and discs to it on its own (since 2026-12-21) | no docs site yet (README) |
| **[Foyer](https://github.com/praveenchandrahas/foyer)** | a light catalogue for the library in the browser (`http://127.0.0.1:8686`, one Python process, standard library only): films, series, demos, 3D and the project's own intro films; posters and details from TMDB; search and filters by genre, cast, picture and sound format; Continue Watching (shared with mpv-shelf), My List, and jumps to famous scenes, found by itself from a built-in scene book or, with your own key, placed by Gemini Vision. It picks the best version of each film from its actual audio tracks (an original DTS-HD MA mix over an added Atmos remix, for example) and plays through `mpv-object-audio`. Installs as a web app; runs as a user service (since 2026-12-22) | no docs site yet (README) |

![One project, nine repositories: every component placed in the repository that holds it](img/ecosystem-map.png)

*Every component in the repository that holds it. Grey boxes are other people's software or hardware.*

**Spin-off: [Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code).** Not part of the theatre's stack: a kit and playbook for making short films the way the two showcase films here were made (a person directs, an AI writes the Blender code; one timeline, hidden-join long takes, HDR10, a cost-capped GPU render). The intro film and film II (*One Drop*) in this repository are its showreel; they keep their own copies of the tools.

**Why not just EasyEffects or PipeWire's upmix?** They target standard layouts and sit outside the room correction; this rig is 5.1.2 with measured
per-speaker delays, trims and EQ, so the upmixer is written as CamillaDSP blocks in front of that chain. The comparison, and what the upmixers do
not do, is in the [linux-theater-dsp docs](https://praveenchandrahas.github.io/linux-theater-dsp/).

Clone them all side by side with `./scripts/clone-all.sh` (they find each other by folder name; `SDHT_WORKSPACE` overrides). Details:
[docs/repo-split.md](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/repo-split.md) in the repository.

**Words used across these sites.** *Remux*: a lossless copy of a disc's video and audio streams in a new file.
*Bed* and *heights*: the five ear-level speakers and the two ceiling speakers. *LFE*: the sub channel. *VBAP*: the panning method Omniphony uses to
place objects between speakers. *OSC*: the network control protocol Omniphony uses. *LR4*: a 24 dB per octave crossover filter. *`drone2`*,
*`thump20x`*, *`tight20x`*: named bass EQ presets (`drone2` is the one in use). *Standing profile*: the settings applied at every start. *STI*,
*C50*, *RT60*: speech-intelligibility, clarity and reverberation measures. *BS.1116*: the ITU-R listening-room recommendation whose early-reflection
limit (-10 dB) is used here. *Hot sub run*: the sub test repeated at higher level. *Dolby Amaze*: Dolby's Atmos demo clip. *Bar test*: a kit for
comparing the rig with a soundbar.
