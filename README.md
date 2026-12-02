# CyNX

[![Cynthia](https://img.shields.io/github/v/release/serenagrace/cynthia?label=Cynthia)](https://github.com/serenagrace/cynthia)
[![Tests](https://github.com/serenagrace/cynx/actions/workflows/tests.yml/badge.svg)](https://github.com/serenagrace/cynx/actions/workflows/tests.yml)

CyNX is Cynthia's optional Nintendo Switch control plugin. It supports
Bluetooth through NXBT and wired control through the separately installed
[CyNX Wired](https://github.com/serenagrace/cynx-wired) service. CyCV is
optional; fresh, confident scene results enable safe CV-assisted actions.

The plugin requires Python 3.11 and a Cynthia build with plugin support.
Add this entry to `plugins.toml`:

```toml
[[plugins]]
name = "cynx"
repository = "https://github.com/serenagrace/cynx.git"
```

Install plugins as the non-root owner of Cynthia's virtual environment and
restart Cynthia. Existing `nxbt` and `cynx` configuration and permissions
remain in effect. Store `CYNX_PASSPHRASE` in the working-directory `.env`,
never on the drive.

For development, install `.[dev]`, run `pre-commit install`, and run
`python -m pytest`. Offline tests use simulated controllers and services.

To bump the package version, run `python bin/bump_version.py patch` (or
`minor`, `major`, or an explicit `X.Y.Z`); add `--dry-run` to preview it.

Licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
