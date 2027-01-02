# Conventions

The house style across the repositories, as the code and the records show it. This repository has no CLAUDE.md or
CONTRIBUTING file; Foyer's [conventions](https://praveenchandrahas.github.io/foyer/) follow the same lines.

## Safety of a running theatre

- **Read-only by default.** Checks (`preflight`, `check-installed.sh`, `sdht-setup check`, `eq status`) change
  nothing. A script that changes something says so in its header and in its output.
- **A dry run for everything that installs or changes.** `install.sh --dry-run`, every `*-setup --dry-run`,
  `theater-set-eq --dry`, `autocal run --dry`. The dry run prints `would run: …` lines, and a test checks it changes
  nothing.
- **Never silence.** Routing is make before break and falls back to the direct route; a failed configuration check
  leaves the old one live (`nothing changed`).
- **Ask before anything risky.** theater-ctld answers risky switches with `409` and a question; autocal's apply is a
  60-second trial that undoes itself; Spatial-Lab starts muted under a level ceiling.
- **Local only.** Pages bind `127.0.0.1`, check the `Host` header and refuse cross-origin writes; writes need a
  token.

## Packaging

- Nothing at install time: no maintainer script enables, starts or writes into a home folder. The per-user step is a
  separate command, run by the user.
- Files under `/usr` only; user units in `/usr/lib/systemd/user`; `Architecture: all`.
- Reproducible builds, checked twice on every release. Pre-releases only; promotion is by hand.
- Other people's software (CamillaDSP, Omniphony, harletty-bridge, mpv-omniphony) is fetched from its own releases
  and checked by sha256, never bundled. No package name carries a trademark.

## Workflows

- `permissions: contents: read` at the top; third-party actions pinned to full SHAs with the version in a comment;
  no secrets beyond `GITHUB_TOKEN`; `persist-credentials: false`; timeouts on every job.
- The logic lives in scripts that also run on a developer machine; a workflow only calls them.

## Code

- Shell with `set -euo pipefail` where it fits, shellcheck-clean at `warning`; a header comment that gives the usage
  and says what the script changes.
- Python from the standard library where it can be; numpy and scipy only where the signal processing needs them.
  Module docstrings say what the file is, and the code map is built from them.
- Messages name what happened and what to do next, in plain words: `Config check FAILED, nothing changed:`,
  `Fell back to a direct route so you still have sound (no EQ).`
- The author's room-specific values (the interface's name, delays, trims, EQ) live in one place and are replaced by
  the layout file and measurements for anyone else.

## Writing

- Plain short sentences, British spelling ("colour", "centre"), a technical word explained where it first appears.
- **Honest about evidence.** "Measured" means measured; "verified" means measured and confirmed by a recording or by
  listening on real material. Say who checked what, and when. Untested is said plainly, in changelogs too.
- **Records are dated and not rewritten.** Status entries, tuning logs, decisions and resource logs keep what was
  known on their date; a later finding is a new dated entry or a marked correction.
- Nothing private: no credentials, no account details, no home paths beyond the examples already published.
- Each site is to have a user part and a developer part, written from the code; a change that changes behaviour updates
  them in the same pull request, and `mkdocs build --strict` must pass.

## Authorship

The tuning decisions, measurements and listening are the author's. Much of the code and the first drafts of the
documents were written with an AI assistant, and the records say so; see [Script ages](../script-ages.md).
Licence: Apache-2.0 for every repository.
