# Developing the theatre

The theatre is several small programs around three that carry the sound: the player, PipeWire and CamillaDSP. Most of
the code is shell and standard-library Python, with numpy and scipy where signals are processed, some Lua inside mpv
and plain JavaScript in the pages. There is no build step except the 3D player's.

## Get everything running in ten minutes

```bash
git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre
./Software-Defined-Home-Theatre/scripts/clone-all.sh      # every repository, side by side
cd Software-Defined-Home-Theatre
bash scripts/ci-test.sh                                    # this repository's tests: temporary folders only
bash packaging/kit/build-deb.sh --repo ../linux-theater-dsp --out /tmp/dist   # build any component's package
```

`scripts/test-all.sh` runs every repository's tests; read [Testing](testing.md) before running it on a machine that
is also a theatre.

## Where to read next

| To… | Read |
|---|---|
| see the signal path and the control path, and what talks to what over which socket, port or file | [How it fits together](architecture.md) |
| see the audio path in detail: the channel map, the router's states, the boot order | [The audio path in detail](../architecture.md) |
| work on more than one repository, and know what is shared | [Working across the repositories](workspace.md) |
| find a script in this repository | [Code map](code-map.md) |
| package a component, or change the kit | [The packaging kit](packaging-kit.md) |
| change CI or the release pipeline | [Reusable workflows and CI](workflows.md) |
| cut a release | [Release process](../release-process.md) |
| write and run tests | [Testing](testing.md) |
| match the house style | [Conventions](conventions.md) |

Each component's own site has its developer part: linux-theater-dsp, Roomtone, seekthumbs, mpv-shelf,
mpv-object-audio, Spatial-Lab and Foyer are listed on [The parts](../repos.md).

## Ground rules

- **The signal path is sacred.** Only the router makes routing links, only `set-eq.py` and `autocal apply` write
  CamillaDSP's configuration. Everything else reads, or switches through `eq` and theater-ctld.
- **Never leave silence.** Make before break; fall back to the direct route.
- **Nothing at install time.** Packages place files; the user runs the setup, with `--dry-run` first.
- **Local only.** Pages listen on `127.0.0.1` and need a token to change anything.
- **Records stay honest.** [Status](../status.md) says what ran on the real rig, with dates; CI green is not a claim
  about the room.
