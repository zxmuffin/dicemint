<!-- doc-class: living -->
# Dicemint

[![PyPI](https://img.shields.io/pypi/v/dicemint.svg?cacheSeconds=60)](https://pypi.org/project/dicemint/)
[![Python versions](https://img.shields.io/pypi/pyversions/dicemint.svg?cacheSeconds=60)](https://pypi.org/project/dicemint/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)

Dicemint is a lightweight desktop app for Windows and Linux that turns everyday words into strong, memorable passphrases using the Diceware method.

![Dicemint window](https://raw.githubusercontent.com/zxmuffin/dicemint/master/screenshot.png)

## Highlights

- **Three built-in wordlists** — EFF’s Long Wordlist (7,776 words) for maximum strength, plus two short lists (1,296 words each) that are easy to type on a phone or read aloud.
- **6 to 12 words per phrase** with your choice of separator.
- **Length limit mode** for websites that cap how many characters a password can have.
- **Password requirements mode** for forms that insist on specific character types.
- **Batch generation** to create several passphrases at once.
- **Live strength meter** that updates as you type or adjust settings, reflecting the actual pool of data used to build the phrase.
- **Offline and easy to audit** — runs completely locally using your operating system's cryptographic generator, with a compact 3-module codebase and zero external runtime dependencies.

## Installation

| Platform | How to install |
|---|---|
| Windows | Download `Dicemint.exe` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) — no Python required |
| Linux | `pipx install dicemint` — adds a `dicemint` command to your `PATH` |
| Debian / Ubuntu (.deb) | `dicemint_<version>_all.deb` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) |
| Any OS (PyPI) | `pip install dicemint` |

### Windows

1. Download `Dicemint.exe`.
2. Open it. If SmartScreen pops up, click **More info → Run anyway** (the executable is not code-signed).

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

Requires Python 3.10 or newer. Official Windows installers from python.org already include Tk, while Linux distributions usually package it separately. If anything is missing, Dicemint shows a clear message instead of crashing with a traceback.

## How the live strength meter works

The header above the result shows character count and estimated strength, with a bar below it on a 40–160 bit scale.

The main reading comes from the wordlist you selected. Any extra bits added by password policy rules are shown separately as a distinct tail on the bar. When **Length limit** is active, only the portion of the wordlist that still fits within the cap is counted — so the meter stays honest about the real strength of the phrase you got.

## Handling sites with password length caps

Turn on **Length limit** and choose a maximum between 40 and 100 characters. In this mode Dicemint fits as many complete words as possible inside that budget.

## Password requirements: a quick note

Use **Password requirements** only to satisfy strict sign-up forms that ask for "at least one uppercase letter," "at least one digit," or "at least one special character."

- **Don't rely on these toggles for security.** Real strength comes from word count and wordlist size.
- Want a stronger passphrase? Add another word rather than another rule.
- If a site doesn't enforce extra rules, leave all options off.

## Privacy and security

- No network requests, no auto-updates, and no telemetry.
- Words are chosen via Python's `secrets` module (backed by the OS cryptographic RNG).
- Wordlists are bundled directly inside the package (compressed and encoded), so generation doesn't depend on mutable external files.
- Nothing is written to disk, output stays on screen (or in your batch list) and goes to the clipboard only when you copy it. After copying, the passphrase is hidden; click the field to show it again.

## Known limitations

- The `.deb` package relies on your system's `python3` and `python3-tk` rather than shipping a bundled runtime.
- Clipboard managers and other background tools on your computer can read copied text; the app cannot prevent that.
- The Windows build isn't code-signed, so first launch will trigger a SmartScreen prompt.

## License

The code is released under the MIT License ([`LICENSE`](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)). The bundled wordlists are published by the Electronic Frontier Foundation under CC BY 3.0—see [`THIRD_PARTY_NOTICES.md`](https://github.com/zxmuffin/dicemint/blob/master/THIRD_PARTY_NOTICES.md). Inclusion of these lists does not imply EFF endorsement.

## Disclaimer

- The code was written by an AI assistant.
- Product scope, interface layout, and design decisions were set and reviewed by a human.