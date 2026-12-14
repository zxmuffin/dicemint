<!-- doc-class: living -->
# Security policy

## Threat model

Dicemint generates passphrases locally and has no network features:

- the application never opens a socket, never checks for updates and never
  sends telemetry;
- entropy comes from the Python `secrets` module, which reads the operating
  system CSPRNG; `random` is never used for word selection;
- the wordlists are embedded in the package, so a run does not depend on
  files that could be modified between installs;
- the only output path is the clipboard or the on-screen field — nothing is
  written to disk.

Out of scope: the security of the operating system, of the clipboard manager,
and of the destination site where the passphrase is used.