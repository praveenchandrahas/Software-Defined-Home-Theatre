# Release process and CI

How a release of a component, and of the whole theatre, is made; how to check one; and how to undo a bad one. The
scripts are described on [The packaging kit](dev/packaging-kit.md) and the workflows on
[Reusable workflows and CI](dev/workflows.md); this page is the procedure.

## Design

One shared kit in this repository, `packaging/kit/`, holds the logic. Each component repository holds only what is
its own: `packaging/deb.sh` (what the package contains), `scripts/ci-test.sh` (its tests), `scripts/ci-smoke.sh` (the
smoke test of the installed package), `VERSION`, `CHANGELOG.md`, and two thin workflows that call this repository's
`component-ci.yml` and `component-release.yml`, pinned to one full commit SHA. The same scripts run on a developer's
machine and in CI.

Every release is a **pre-release**. Nothing in the pipeline marks a release *latest*; promoting one is a manual
step, taken after the packages have been used.

### ci.yml (every push to main and every pull request)

Tests on Ubuntu 24.04 (and 22.04, informational), shellcheck and a Python syntax check, then the package built,
linted by lintian, installed in a clean `ubuntu:24.04` container, smoke-tested, removed and purged. Details:
[component-ci.yml](dev/workflows.md#component-ciyml).

### release.yml (a tag matching `v*`; or by hand with `dry_run`)

1. `ci`: the whole of ci.yml again.
2. `check`: the tag, `VERSION` and the newest changelog section agree.
3. `build`: the package is built **twice** and compared; source tarball; `SHA256SUMS`.
4. `attest`: build-provenance attestation of every file. Allowed to fail; the notes say whether it worked.
5. `publish`: `gh release create --prerelease --latest=false --verify-tag`.
6. `verify`: downloads what was published, checks it against `SHA256SUMS`, installs it in a clean `ubuntu:24.04` and
   runs the smoke test.

Started by hand, `dry_run` is the default: steps 1 to 3 and 6 run, step 6 on the build artifact, and nothing is
attested or published. A manual start without `dry_run` is refused: a real release always starts from a tag push.

### Main repository: orchestration

This repository's `release.yml` does not build the components. `orchestrate.sh` checks that **every** component
release named in `versions.lock` exists and that its `.deb` has the pinned sha256 (and matches that release's own
`SHA256SUMS`), builds the `sdht` meta package from the lock, and publishes `install.sh`, `versions.lock`, the meta
package, copies of the component packages and one `SHA256SUMS` as a pre-release. Everything `install.sh` downloads
therefore comes from one release and one checksum file. The `verify` job also runs `install.sh --dry-run` against the
released files.

### Hardening

Read-only token by default, write access for one job, actions pinned to full SHAs, no secrets, no
`pull_request_target`, no self-hosted runners, timeouts on every job. See
[Hardening](dev/workflows.md#hardening-in-the-ci-and-release-workflows).

## Cutting the next release

Components first, then this repository, because the umbrella's release checks that the component releases exist.

For each component that changed (linux-theater-dsp, Roomtone, seekthumbs, mpv-shelf, mpv-object-audio; Foyer uses the
same pipeline but is not in `versions.lock`):

1. Set `VERSION` (for example `0.1.1`).
2. Add a section at the top of `CHANGELOG.md`: `## [0.1.1] - YYYY-MM-DD`, then bullet points. Say plainly what is
   untested.
3. Run `scripts/ci-test.sh` and the kit's build locally:
   `bash ../Software-Defined-Home-Theatre/packaging/kit/build-deb.sh --out /tmp/dist`.
4. Merge through a pull request; wait for ci.yml to go green on `main`.
5. Optional but recommended: a dry run, `gh workflow run release --ref main -f dry_run=true`.
6. Tag and push: `git tag -a v0.1.1 -m "v0.1.1" && git push origin v0.1.1`.
7. Watch the run (`gh run watch`). It creates the pre-release.

Then here, naming every component, changed or not (it rewrites all the `deb` lines from the real releases):

```bash
packaging/kit/update-lock.sh linux-theater-dsp=v0.1.1 Roomtone=v0.1.0 seekthumbs=v0.2.0 mpv-shelf=v0.1.0 mpv-object-audio=v0.2.0
```

Then set `VERSION`, the `RELEASE=` line in `install.sh` and `sdht_version=` in `versions.lock` to the new version,
add a section to `RELEASES.md` (the changelog this repository releases from), merge with CI green, and tag `vX.Y.Z`.
`packaging/check-extra.sh` stops the release if `install.sh`, `versions.lock` and `VERSION` disagree, if a checksum is
still `PENDING`, or if fewer than five components are listed.

## Check a release

```bash
gh release download vX.Y.Z -R praveenchandrahas/Software-Defined-Home-Theatre
sha256sum -c SHA256SUMS --ignore-missing
gh attestation verify sdht_X.Y.Z_all.deb -R praveenchandrahas/Software-Defined-Home-Theatre   # only if the notes say attestations were made
```

To repeat the build yourself, check out the tag and run `packaging/kit/build-deb.sh`; the sha256 must match.

## Promoting a pre-release to a stable release (manual, by the author)

The pipeline never does this. When a release has been used on a real machine:

```bash
gh release edit v0.1.1 --repo praveenchandrahas/Software-Defined-Home-Theatre --prerelease=false --latest
```

Per repository, and only after running the packages yourself.

## Rolling back a bad release

- **Still a pre-release, nobody relies on it:** `gh release delete vX.Y.Z --cleanup-tag --yes`, fix, release a new
  version. Prefer a new number over reusing one that may have been downloaded.
- **Installed somewhere:** `sudo apt install ./older.deb` (add `--allow-downgrades` if apt asks), or
  `sdht-setup uninstall` and `sudo apt purge` (see [Packaging](packaging.md#uninstall)). No package touches your data.
- **Promoted:** `gh release edit TAG --prerelease=true`, then publish a fixed version.

## Testing the pipeline itself

`bash packaging/kit/actionlint.sh` lints every workflow. `bash scripts/ci-test.sh` runs this repository's tests: the
kit on a synthetic repository (byte-identical builds, version checks, release notes), `install.sh` against a fake
release with a stand-in apt, `check-installed.sh` in a throw-away home, and a check of every relative Markdown link.
See [Testing](dev/testing.md).

## What the author has to do

Things this pipeline cannot or must not do: create and publish a signing key (packages are unsigned), open a Flathub,
PPA or PyPI account (none is used), try the `.deb` files on a spare machine before the rig, push release tags, and
promote a pre-release by hand. Branch protection, GitHub Pages and other repository settings are left to the author.

## State of the first release (2026-11-02)

- The five component repositories each have a **v0.1.0 pre-release** (not "latest"). The author pushed the tags; the session that prepared the packaging could push branches but not tags (HTTP 403 from its git proxy, also for the API). Each tag run passed: tag/VERSION/changelog check, tests, build twice with identical SHA256, build-provenance attestation, release creation, and a final job that downloads the published files and checks them in a clean Ubuntu 24.04.
- `versions.lock` pins the five released .deb files by SHA256, each checked against its release's own SHA256SUMS.
- Ubuntu 22.04 is an informational CI job only; it fails in some repositories (older ffmpeg and python3-lupa than the tests assume). The cause was not chased because 22.04 is not a supported target.
- The main repository's v0.1.0 is pushed by the author the same way as the components: `git tag v0.1.0 && git push origin v0.1.0`.
- Lessons from the first CI runs, so they are not repeated: Docker's Ubuntu image leaves out `/usr/share/doc`, so nothing a test reads may be installed there; `apt purge` fails for a package that `remove` already erased (the kit uses `dpkg --purge`); the CI runner is not root, so tests that call `sudo` need a stub.
