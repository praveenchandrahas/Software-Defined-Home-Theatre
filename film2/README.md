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
- `cloud/`: the 15-minute GPU cost test for the final render on a rented GPU (capped at US$7 for the whole film).
- `rig/rattle_sweep.py`: bass bursts at rising frequency and level, to find what rattles. `rig/grade_test.py`: frames at
  three mastering choices, to pick the grade for the projector.

Status (2026-12-03): the one-shot draft (M1.8) is approved and merged; the GPU cost test (M3a) and the final picture
and sound are still to do. The final has not been rendered or watched on the rig yet.

The method, made general for anyone's film, is now its own repository:
[Movie as Code](https://github.com/praveenchandrahas/Movie-as-Code). This film stays here as its showreel.
