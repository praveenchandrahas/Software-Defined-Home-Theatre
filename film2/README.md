# Wavefront film II: One Drop

A 109 second showcase of the whole rig in one continuous camera shot: a drop of light leaves the screen, rises through
the night rain into a storm, falls with the rain into a river, runs down a gorge to the sea at sunset, climbs to the
edge of space at sunrise and dives home to the screen; then the Wavefront title. Picture in HDR10, sound pre-panned to
the rig's 5.1.2 layout. The plan, storyboard and decisions are in the project notes; this folder holds the code.

- `timeline.py`: every time, position and level picture and sound share. Scenes overlap where the frame is filled
  (dark, cloud, spray, haze) and `assemble.py` crossfades them there (the hidden joins).
- `blender/`: the scenes as Python scripts for Blender (`bpy` 5.3), rendered to scene-linear EXR (1.0 = 100 nits).
  `python3 blender/render.py sky --frames 20 --res 640x360 --samples 32 --out out` renders one small frame.
- `sound/`: the mix, panned with Spatial-Lab's VBAP engine to the rig's speakers; `tools/fetch_thunder.py` fetches the
  CC0 thunder recordings it uses.
- `assemble.py`: frames and mix to HDR10 and SDR files with chapters, and a report (missing frames, flashes).
- `.github/workflows/film2.yml`: draft renders on GitHub's runners; it runs when `render.json` changes.
- `cloud/`: the 15-minute GPU cost test (`gpu-test.sh`) and the final render (`render-film.sh`, `render_film.py`) on a
  rented NVIDIA GPU: checks the GPU and the disk first, resumes, checksums each finished scene, backs up to Google Drive
  as it goes, stops itself at the spending cap and stops its own instance at the end.
- `rig/rattle_sweep.py`: bass bursts at rising frequency and level, to find what rattles. `rig/grade_test.py`: frames at
  three mastering choices, to pick the grade for the projector.

Status (2026-12-03): rendered. The final 1920 x 1080 picture (Cycles at 192 samples, Eevee at 64 for the room and the
landing) took about 7.5 hours on one rented RTX 4090 and cost about US$2.94 (US$3.25 with the GPU tests), under a cap
of US$6.50. The HDR10 and SDR files with the 8-channel 5.1.2 mix are in the
[film2-v1 release](https://github.com/praveenchandrahas/SDHT-Cinematic-Demos/releases/tag/film2-v1). The gorge was
8x slower than the other scenes on the GPU until its Ambient Occlusion node was removed (see `blender/scenes/gorge.py`).

The method, made general for anyone's film, is now its own repository:
[Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code). This film stays here as its showreel.
