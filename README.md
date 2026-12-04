# CyNX

[![Cynthia](https://img.shields.io/github/v/release/serenagrace/cynthia?label=Cynthia)](https://github.com/serenagrace/cynthia)
[![Tests](https://github.com/serenagrace/cynx/actions/workflows/tests.yml/badge.svg)](https://github.com/serenagrace/cynx/actions/workflows/tests.yml)

CyNX is Cynthia's optional Nintendo Switch control plugin. It supports
Bluetooth through NXBT and wired control through the separately installed
[CyNX Wired](https://github.com/serenagrace/cynx-wired) service. CyCV is
optional; fresh, confident scene results enable safe CV-assisted actions.

## Installation

Install the libraries needed to build NXBT's Python dependencies. For Bluetooth
control, also install BlueZ and its compatibility utilities:

```bash
# Debian / Ubuntu
sudo apt install bluez libdbus-1-dev libglib2.0-dev pkg-config

# Arch Linux
sudo pacman -S bluez bluez-utils bluez-deprecated-tools dbus glib2 pkgconf
```

Make sure Bluetooth is enabled and `hciconfig`, `hcitool`, and `sdptool` are
available. Wired control instead requires the separate CyNX Wired service.
Install Cynthia with Python 3.11 and add this entry to `plugins.toml`:

```toml
plugins = ["serenagrace/cynx"]
```

Shorthand requires Cynthia 2.0.3 or later. Merge entries into your existing
`plugins` array. Older hosts require explicitly named `[[plugins]]`
entries with full GitHub URLs.

Install plugins as the non-root owner of Cynthia's virtual environment and
restart Cynthia. Existing `nxbt` and `cynx` configuration and permissions
remain in effect. Store `CYNX_PASSPHRASE` in the working-directory `.env`,
never on the drive.

With CyAPI enabled, CyNX provides `/api/inputs` and `/pane/inputs` for
macro-published controller inputs. Set `cynx.api_enabled` or
`cynx.overlay_enabled` to false to disable either feature; both default to
true. With CyCapture present, delayed inputs follow the web and OBS timing.

## Development

Install the Python 3.11 development dependencies, then run
`env/bin/pre-commit install --install-hooks` to enable formatting checks on
commits and pushes. Activate `env` before running `bin/black.sh` to format the
project.

Licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
