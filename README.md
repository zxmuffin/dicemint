<!-- doc-class: living -->
# Dicemint

[![PyPI](https://img.shields.io/pypi/v/dicemint.svg)](https://pypi.org/project/dicemint/)
[![Python versions](https://img.shields.io/pypi/pyversions/dicemint.svg)](https://pypi.org/project/dicemint/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)

Dicemint is a small desktop app for Windows and Linux that builds memorable
passphrases from ordinary words using the Diceware method. Everything runs
locally: the app never opens a socket, never checks for updates, never sends
telemetry and never writes a generated passphrase to disk.

![Dicemint window](https://raw.githubusercontent.com/zxmuffin/dicemint/master/screenshot.png)

## Highlights

- **Three EFF wordlists, embedded in the package** — EFF Long Wordlist
  (7776 words, 5 dice per word, the strongest choice), EFF Short Wordlist #1
  (1296 short words, easy to type on a phone) and EFF Short Wordlist #2
  (1296 words with unique prefixes, easy to dictate).
- **6 to 12 words per phrase** (8 by default) with a configurable separator,
  which may also be empty.
- **Length limit mode** for sites that cap password length — fits as many
  whole words as possible into 40–100 characters and never truncates a
  phrase.
- **Password requirements mode** for sites that demand a capital letter, a
  digit or a special symbol. Formal compliance only: real strength still
  comes from the word count.
- **Live entropy estimate** with a strength bar from 40 to 160 bits. The
  counter reflects the data chunk the phrase was actually generated from, and
  bits added by the password policy are counted separately.
- **Keyboard-friendly**: `Enter` rolls a new phrase, `Ctrl+C` copies it
  outside text fields.
- **Offline and auditable**: entropy comes from the Python `secrets` module
  (OS CSPRNG); the app is a single 3-module codebase with no runtime
  dependencies outside the standard library.

## Install

| Platform | How |
|---|---|
| Windows | `Dicemint.exe` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) — no Python required |
| Linux (recommended) | `pipx install dicemint` — adds a `dicemint` command to `PATH` |
| Debian / Ubuntu (.deb) | `dicemint_<version>_all.deb` from the [latest release](https://github.com/zxmuffin/dicemint/releases/latest) |
| Any OS, from PyPI | `pip install dicemint` |

Release assets:

| File | Platform | Notes |
|---|---|---|
| `Dicemint.exe` | Windows 10/11, x64 | Single-file build, no Python required |
| `dicemint_<version>_all.deb` | Debian / Ubuntu | Needs `python3` and `python3-tk` from the distro |
| `dicemint-<version>-py3-none-any.whl` | Any OS with Python 3.10+ | Installs a `dicemint` command |
| `dicemint-<version>.tar.gz` | Any OS | Source distribution |
| `SHA256SUMS` | — | Checksums for every file above |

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

or, inside a virtual environment:

```bash
pip install dicemint
```

### From source

```bash
git clone https://github.com/zxmuffin/dicemint.git
cd dicemint
python -m pip install .
dicemint
```

Python 3.10 or newer is required. On Linux, Tk is a separate package
(`sudo apt install python3-tk` or `sudo dnf install python3-tkinter`); the
official Windows installers from python.org bundle Tk. If Tk is missing, the
app stops with an explicit message instead of a traceback.

## Verify your download

```bash
sha256sum -c SHA256SUMS
```

On Windows:

```powershell
Get-FileHash .\Dicemint.exe -Algorithm SHA256
```

## First run

You get a single window with three areas:

- **Phrase builder** — wordlist, word count and separator.
- **Password requirements** — optional checkboxes for sites that demand a
  capital letter, a digit or a special symbol.
- The result field — the finished phrase, its strength counter and a bar
  from 40 to 160 bits.

## Usage

1. Pick a wordlist. More words in the list means more strength per word:
   - **EFF Long Wordlist** — 7776 words, the strongest choice, recommended
     for critical accounts.
   - **EFF Short Wordlist #1** — 1296 short words, easy to type on a phone.
   - **EFF Short Wordlist #2** — 1296 words with unique prefixes, easy to
     dictate.
2. Set the word count from 6 to 12 (8 by default). Every extra word raises
   strength noticeably.
3. Change the separator if you like (a space by default; it may be empty).
4. Press **Roll the dice** or `Enter` for a new passphrase. The phrase also
   rebuilds itself whenever a parameter changes, except the wordlist:
   switching the wordlist clears the result.
5. Press **Copy** — the phrase goes to the clipboard and the button shows
   "Copied" for about a second. `Ctrl+C` works outside text fields.

The result header shows how many characters the phrase has and how strong it
is: `N chars · ≈M bits`. The bar under those numbers shows the margin on a
40–160 bit scale.

The main counter is derived from the size of the wordlist in use. Bits
coming from the password policy are counted separately and shown as a
distinct tail on the strength bar. With **Length limit** on, only the part of
the wordlist that fits the limit is used, and the counter accounts for that
reduced pool — in short, it reflects only the real entropy of the data chunk
the phrase was actually generated from.

## When a site limits password length

Turn on **Length limit** and pick a cap from 40 to 100 characters. The app
fits as many whole words as possible into the limit and never truncates a
phrase. The resulting strength stays visible — follow that number.

## Password requirements: the important part

The **Password requirements** section exists to pass formal checks on sites
that demand "at least one capital letter", "at least one digit" or "at
least one special symbol".

- **Do not use this section to gain strength.** Trust the plain wordlist
  number: how many words there are and how much entropy they carry. That
  is the real strength.
- The policy bonus (`≈K bits from policy`) is mostly visualisation, not a
  recommendation. It shows a small gain from character substitutions in an
  already chosen phrase.
- Need more strength — add another word, not another checkbox.
- If the site has no special-symbol rule, leave the set empty: then no
  symbol is added at all.

## Privacy and security

- No network access, no auto-update, no telemetry.
- Entropy source is the Python `secrets` module, which reads the operating
  system CSPRNG; `random` is never used for word selection.
- Wordlists are embedded into the package (gzip + base64 blobs), so a run
  does not depend on files that could change between installs.
- The only outputs are the on-screen field and the clipboard — nothing is
  written to disk.

Please report vulnerabilities through **Security → Report a vulnerability**,
not in a public issue. See
[`SECURITY.md`](https://github.com/zxmuffin/dicemint/blob/master/SECURITY.md)
for the full threat model.

## Troubleshooting

- **The app does not start or Windows blocks it.** In the SmartScreen window
  press "More info" → "Run anyway".
- **`Ctrl+C` does not copy the phrase.** Focus is probably inside a text
  field — use the **Copy** button.
- **`ModuleNotFoundError: No module named 'tkinter'`.** Tk is not installed
  for this Python; see Install above.

## Known limitations

- The Windows executable is unsigned, so SmartScreen will warn on first
  launch.
- The `.deb` depends on the distribution's `python3` and `python3-tk`; it
  does not bundle a Python runtime.
- The **Password requirements** checkboxes exist to satisfy sites with
  formal rules. They are not a meaningful strength boost — add another word
  instead.
- Clipboard managers or other software on the machine may capture copied
  passphrases; that is outside the app's control.

## Building from source

Development dependencies (PyInstaller, pytest):

```bash
python -m pip install -r requirements.txt
```

| Task | Command | Output |
|---|---|---|
| Regenerate the embedded wordlists | `python build_embed.py` | `dicemint_words.py` (generated, never edit by hand) |
| Build the Windows executable | `python build_exe.py` | `Dicemint.exe` in the repository root |
| Build the Debian package | `bash packaging/build-deb.sh` (needs `dpkg-deb`) | `dicemint_<version>_all.deb` |

The version lives in a single place — `__version__` in `dicemint_core.py`;
`pyproject.toml` reads it dynamically and the `.deb` control file is
rewritten from it during packaging. Pushing a `v*` tag runs the release
pipeline, which builds every artifact, attaches checksums and publishes to
PyPI.

## License

Code is MIT
([`LICENSE`](https://github.com/zxmuffin/dicemint/blob/master/LICENSE)). The
bundled wordlists are published by the Electronic Frontier Foundation under
CC BY 3.0 — see
[`THIRD_PARTY_NOTICES.md`](https://github.com/zxmuffin/dicemint/blob/master/THIRD_PARTY_NOTICES.md).
No endorsement by the EFF is implied.
