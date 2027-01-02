# Working across the repositories

Each repository stands on its own: it builds, tests and releases by itself. A few things cross between them, and
those are what this page is about.

## The workspace

```bash
git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre
./Software-Defined-Home-Theatre/scripts/clone-all.sh      # clones or fast-forwards the rest, next to it
```

`clone-all.sh [FOLDER]` puts every repository side by side (by default in the folder that holds this one) and
fast-forwards those already there; it never merges or resets. `SDHT_OWNER` clones from a fork. The repositories find
each other **by folder name**, so keep the names it uses:

| Folder | Repository |
|---|---|
| `Software-Defined-Home-Theatre` (any name) | this one |
| `linux-theater-dsp` | linux-theater-dsp |
| `mpv-object-audio` | mpv-object-audio |
| `seekthumbs` | seekthumbs |
| `mpv-shelf` | mpv-shelf |
| `roomtone` | Roomtone (an older `theater-measurement` folder is still recognised) |
| `spatial-lab` | Spatial-Lab |
| `mpv-3d-framepacking` | the 3D player |
| `foyer` | Foyer |

`SDHT_WORKSPACE` (the folder that holds them) overrides the lookup for `test-all.sh`, `check-installed.sh`,
`preflight` and the figure scripts.

## What crosses between repositories

| Coupling | Between | Kept in step by |
|---|---|---|
| `layout.py`, the speaker-layout loader | linux-theater-dsp (`scripts/layout.py`, the copy of record) and Roomtone (`autocal/layout.py`) | Roomtone's `tests/test_layout_sync.py` fails if a sibling checkout is found and the two differ |
| `set-eq.py` | linux-theater-dsp; run by Roomtone's autocal to build a proposal | autocal finds it by `SET_EQ`, then `../linux-theater-dsp/scripts/set-eq.py`; packaged, `/usr/lib/linux-theater-dsp/set-eq.py` |
| `eq status --json` (schema 1) and the `eq` actions | linux-theater-dsp; read by theater-ctld, the mpv overlay, preflight | theater-ctld's tests check its mode and flavour names against the router's |
| the names of profiles, flavours and modes | the router, theater-ctld, Foyer | by hand |
| the IPC socket path | the players, the router, Foyer | the same default everywhere, one variable (`THEATER_MPV_SOCK`) |
| `history.json` | mpv-shelf writes, Foyer reads | by hand |
| `~/.config/seekthumbs/config.ini` | seekthumbs and mpv-shelf | by hand |
| Spatial-Lab's layout | Spatial-Lab's own file, not Roomtone's | by hand: a change in the room has to be made in both |
| the packaging kit and the reusable workflows | this repository; used by six components | each component pins one commit of this repository (see [Reusable workflows](workflows.md)) |
| `versions.lock` | this repository; names the five packaged components' releases | `update-lock.sh` from the real releases; the release checks every checksum |

## Making a change that crosses

1. Change the repository that owns the interface first (the table above), with its tests, and merge it.
2. Then the consumers. Their CI checks out siblings from `main` (`fetch-deps.sh --mode main`), so they see the change
   once it is merged.
3. If the packaging kit or a reusable workflow changed, move each component's pinned SHA (both `uses:` lines and
   `kit_ref`) in a pull request of its own, and watch its CI.
4. For a release of the whole, release the changed components, then update `versions.lock` and release this
   repository ([Release process](../release-process.md)).

## Checking the installed copies

If you install from checkouts (the repositories' own installers copy into `~/.local/bin`, the mpv folders and
`~/.local/share/theater-ctld`), `scripts/check-installed.sh` compares those copies with the repositories and prints the
command that would update each. It only reads. `--diff` shows the differences. It says nothing about packaged files.
