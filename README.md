<!-- doc-class: living -->
# Dicemint

[![PyPI](https://img.shields.io/pypi/v/dicemint.svg?cacheSeconds=60)](https://pypi.org/project/dicemint/)
[![Python versions](https://img.shields.io/pypi/pyversions/dicemint.svg?cacheSeconds=60)](https://pypi.org/project/dicemint/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)

Dicemint is a small desktop app for Windows and Linux that builds memorable
passphrases from ordinary words using the Diceware method.

![Dicemint window](https://raw.githubusercontent.com/zxmuffin/dicemint/master/screenshot.png)

## Highlights

- **Three wordlists embedded** — EFF’s Long Wordlist of 7,776 words for  
  strong passphrases, plus two EFF's Short Wordlists of 1296 words each,
  convenient for typing on mobile device or dictating.
- **6 to 12 words per phrase** with a configurable separator.
- **Length limit mode** for sites that cap password length.
- **Password requirements mode** for sites demanding the password includes specific characters.
- **Batch generation** that provides a list of passphrases at once.
- **Live entropy estimate** with a strength bar that reflects passphrase
  strength based on the data chunk the phrase was actually generated from.
- **Offline and auditable** entropy comes from the Python `secrets` module
  (OS CSPRNG); the app is a single 3-module codebase with no runtime
  dependencies outside the standard library.

## Install

| Platform | How |
|---|---|
| Windows | `Dicemint.exe` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) — no Python required |
| Linux (recommended) | `pipx install dicemint` — adds a `dicemint` command to `PATH` |
| Debian / Ubuntu (.deb) | `dicemint_<version>_all.deb` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) |
| Any OS, from PyPI | `pip install dicemint` |

### Windows

1. Download `Dicemint.exe`.
2. Run it. If SmartScreen appears, choose **More info → Run anyway** (the
   binary is not code-signed).

### Debian / Ubuntu

```bash
sudo apt install python3-tk
sudo dpkg -i dicemint_<version>_all.deb
dicemint
```

### Fedora

```bash
sudo dnf install python3-tkinter
pipx install dicemint
```

### PyPI / pipx

```bash
pipx install dicemint
```

Python 3.10 or newer is required. Tk ships with the official Windows
installers from python.org but is a separate package on Linux; if it is
missing, the app stops with an explicit message instead of a traceback.

### Live entropy estimate explained

The result header shows how many characters the phrase has and how strong it
is. The bar under those numbers shows the margin on a 40–160 bit scale.

The main counter is derived from the size of the wordlist in use. Bits
coming from the password policy are counted separately and shown as a
distinct tail on the strength bar. With **Length limit** on, only the part of
the wordlist that fits the limit is used, and the counter accounts for that
reduced pool — in short, it reflects only the real entropy of the data chunk
the phrase was actually generated from.

## When a site limits password length

Turn on **Length limit** and pick a cap from 40 to 100 characters. The app
fits as many whole words as possible into the limit.

## Password requirements: the important part

The **Password requirements** section exists to pass formal checks on sites
that demand "at least one capital letter", "at least one digit" or "at
least one special symbol".

- **Do not use this section to gain strength.** Trust the plain wordlist
  number: how many words there are and how much entropy they carry. That
  is the real strength.
- Need more strength — add another word, not another checkbox.
- If the site has no password requrements, leave the set empty.

## Privacy and security

- No network access, no auto-update, no telemetry.
- Entropy source is the Python `secrets` module, which reads the operating
  system CSPRNG; `random` is never used for word selection.
- Wordlists are embedded into the package (gzip + base64 blobs), so a run
  does not depend on files that could change between installs.
- The only outputs are the on-screen phrase (or the batch list) and the
  clipboard — nothing is written to disk.

## Known limitations

- The `.deb` depends on the distribution's `python3` and `python3-tk`; it
  does not bundle a Python runtime.
- Clipboard managers or other software on the machine may capture copied
  passphrases; that is outside the app's control.
- The Windows build is not code-signed, so the first launch always goes
  through a SmartScreen warning.

## License

Code is MIT
([`LICENSE`](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)). The
bundled wordlists are published by the Electronic Frontier Foundation under
CC BY 3.0 — see
[`THIRD_PARTY_NOTICES.md`](https://github.com/zxmuffin/dicemint/blob/master/THIRD_PARTY_NOTICES.md).
No endorsement by the EFF is implied.

## Disclaimer

The code was written by an AI assistant. The design decisions, the GUI
layout and the product scope were defined and reviewed by a human.