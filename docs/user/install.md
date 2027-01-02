# Install

The theatre installs in three layers, and they are kept apart on purpose:

1. **Packages** (`.deb`, installed with `sudo apt`): commands, code and user units under `/usr`. Installing them
   starts nothing and writes nothing into your home folder.
2. **Per-user setup** (`sdht-setup`, run as yourself): enables the services for your user and puts the player scripts
   into the mpv folders. Every setup command has `--dry-run`.
3. **Other people's software**: CamillaDSP (fetched by `install.sh` from its official release, into your home folder)
   and the player stack (fetched by `mpv-object-audio-install`, into your home folder). Neither is redistributed here.

Everything is built and tested for **Ubuntu 24.04** on x86-64. Releases are pre-releases: try them on a spare machine
or a throw-away user first.

## The packages

=== "The installer (recommended)"

    Download `install.sh` and `SHA256SUMS` from one [release](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/releases),
    check it, read it, look at the plan, then run it. Don't pipe it from `curl` into a shell.

    ```bash
    TAG=v0.3.0
    B=https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/releases/download/$TAG
    curl -fLO $B/install.sh && curl -fLO $B/SHA256SUMS
    sha256sum -c SHA256SUMS --ignore-missing     # must say: install.sh: OK
    less install.sh
    bash install.sh --dry-run                    # the plan; fetches only SHA256SUMS and versions.lock
    bash install.sh                              # asks before it downloads, and again before sudo
    ```

    In order, it:

    1. downloads `SHA256SUMS` and `versions.lock` of that release, and every package from the same release;
    2. checks each file against `SHA256SUMS` (any mismatch stops it before anything is installed);
    3. runs **one** `sudo apt-get install -y ./…deb` with the five components and the `sdht` meta package (no sudo
       for anything else, and none if you are root);
    4. installs CamillaDSP 4.1.3 from [its release](https://github.com/HEnquist/camilladsp/releases/tag/v4.1.3) into
       `~/.local/bin` after checking the sha256 pinned in `versions.lock` (skipped if that version is already on your
       `PATH`);
    5. checks, but never downloads, the player stack;
    6. prints the next steps.

    | Option | Does |
    |---|---|
    | `--dry-run`, `-n` | Show the plan; download nothing else and change nothing |
    | `--yes`, `-y` | Don't ask (the plan is still shown) |
    | `--no-camilladsp` | Skip CamillaDSP |
    | `--camilla-dir DIR` | Put `camilladsp` in `DIR` instead of `~/.local/bin` |
    | `--release TAG` | Install another release than the one this copy of the script belongs to |
    | `--keep` | Keep the download folder |

=== "The packages by hand"

    Every umbrella release carries copies of the component packages. Download them and `SHA256SUMS` from the
    [release page](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/releases), then:

    ```bash
    sha256sum -c SHA256SUMS --ignore-missing
    sudo apt install ./linux-theater-dsp_0.1.0_all.deb ./roomtone_0.1.0_all.deb ./seekthumbs_0.2.0_all.deb \
                     ./mpv-shelf_0.1.0_all.deb ./mpv-object-audio_0.2.0_all.deb ./sdht_0.3.0_all.deb
    ```

    One component works on its own, except `roomtone`, which needs `linux-theater-dsp`. CamillaDSP is then yours to
    install (the PipeWire build of 4.1.3 is what the rig runs).

=== "From the repositories"

    For development, or to follow `main`. Clone everything side by side:

    ```bash
    git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre
    ./Software-Defined-Home-Theatre/scripts/clone-all.sh     # the others, next to it
    ```

    Each repository then has its own installer, which puts copies into `~/.local/bin` and units into
    `~/.config/systemd/user` (linux-theater-dsp: `scripts/install-autoroute.sh`; Roomtone: `gui/install-ctld.sh`;
    mpv-shelf: `install-shelf.sh`; seekthumbs: `seekthumbs.py install-viewer`; mpv-object-audio:
    `scripts/object-audio-install.sh`). Don't mix this with the packages: hand-installed copies hide the packaged ones
    (see [Packages](../packaging.md#hand-installed-copies-can-hide-the-packaged-ones)).
    `scripts/check-installed.sh` compares hand-installed copies with the repositories, read-only.

## The player stack

The `mpv-object-audio` package holds only the wrapper and its installer. Run the installer as yourself:

```bash
mpv-object-audio-install deps          # prints one apt line of libraries and tools; run it
mpv-object-audio-install --dry-run     # what it would download and write
mpv-object-audio-install               # install, or update to the latest releases
mpv-object-audio-install status        # what is installed, and a silent test
```

It downloads the newest releases of the mpv-omniphony player, Omniphony's engine and harletty-bridge's decoders,
checks each against the sha256 GitHub publishes, assembles them next to the installed version and plays a silent
test tone: only if the engine and all three bridges load does it replace the installed version, keeping the old one
in `~/.local/opt/mpv-object-audio/previous`. If it stops with a `chmod go-w …` line, run that line: the engine refuses
decoders in a folder that another account could write to. `GITHUB_TOKEN` lifts GitHub's rate limit; `OA_MPV_TAG`,
`OA_OMNIPHONY_TAG` and `OA_BRIDGE_TAG` pin older releases if the newest ones don't match.

## Separate downloads

These are not in the umbrella release. Each has its own release page and `SHA256SUMS`.

| Part | Get it | Then |
|---|---|---|
| **Foyer** | `foyer_0.1.0_all.deb` from [Foyer's releases](https://github.com/praveenchandrahas/foyer/releases) (a pre-release); `sudo apt install ./foyer_*_all.deb` | its [install guide](https://praveenchandrahas.github.io/foyer/) |
| **Spatial-Lab** | `spatial-lab_0.1.1_all.deb` from [Spatial-Lab's releases](https://github.com/praveenchandrahas/Spatial-Lab/releases); `sudo apt install ./spatial-lab_*_all.deb` | `spatial-lab check`, then `spatial-lab serve` |
| **The 3D player** | built from source into its checkout: [mpv-3d-framepacking](https://github.com/praveenchandrahas/mpv-3d-framepacking) (`build-ffmpeg-mvc.sh`, then `build-mpv-3d.sh`; `sudo ./install-lease-setup.sh` once, to play from the desktop) | put `mpv-object-audio-3d` on your `PATH` if you want `mpv-object-audio` to hand 3D over by itself |

## Then

Go on to [First setup](first-setup.md): the speaker layout, the CamillaDSP service, the per-user setup and a first
film.

## Remove it

```bash
sdht-setup uninstall                  # stops and disables the user services, takes the mpv scripts out
mpv-object-audio-install remove       # the player stack (keeps ~/.config/mpv-object-audio)
sudo apt purge sdht linux-theater-dsp roomtone seekthumbs mpv-shelf mpv-object-audio
rm ~/.local/bin/camilladsp            # only if install.sh put it there
```

Your layout, measurements, thumbnails, shelf history and CamillaDSP configuration are left alone; the list is on
[Packages](../packaging.md#uninstall).
