# Design Document: eSim Automated Tool Manager

## 1. Goals
Automate installation, version control, updating, dependency checking and configuration of the
external tools eSim relies on, on Linux, macOS and Windows, with a simple CLI and an audit log.

## 2. Architecture
```
                 +------------------+
                 |     cli.py       |  user commands
                 +--------+---------+
        +---------+-------+--------+-----------+
        v         v                v           v
   installer   updater          deps.py     config.py
        \         |                ^           |
         \        v                |           |
          +--> backends.py   (uses version.py + registry.py)
                  |
        apt | dnf | pacman | brew | choco | winget   logger.py (used by all)
```
**Layers**
- *Presentation* – `cli.py`: argparse sub-commands, table output, exit codes.
- *Domain logic* – `installer.py`, `updater.py`, `deps.py`, `config.py`.
- *Infrastructure* – `backends.py` (package managers), `version.py` (subprocess + regex),
  `platform_info.py`, `logger.py`.
- *Data* – `registry.json`: declarative tool metadata; extending the tool set needs no code.

## 3. Modules
| Module | Responsibility |
|---|---|
| registry | Load `Tool` dataclasses: binaries, `version_cmd`, `version_regex`, `min_version`, `requires`, per-manager `packages`, `manual_url` |
| platform_info | Detect OS; choose first available manager (Linux: apt>dnf>pacman, macOS: brew, Windows: winget > choco) or user override |
| backends | Common `Backend` interface: `install(pkg, version)`, `upgrade(pkg)`, `candidate_version(pkg)`; handles sudo and dry-run |
| version | Locate binary on PATH, run version command, regex-parse, numeric tuple comparison |
| deps | System checks (manager, privileges, disk, network) and per-tool prerequisite checks with clear FAIL messages |
| installer | Install flow (below) incl. version pinning and post-install verification |
| updater | Compare installed vs. repository candidate version; upgrade only when newer |
| config | Detect paths, persist JSON config, generate `esim_env.sh/.bat` for PATH / `ESIM_TOOL_PATHS` |
| logger | Console output plus persistent `tool_manager.log` with timestamps |

## 4. Install flow
1. Look up tool in registry (unknown -> error listing valid names).
2. Detect installed version; if >= `min_version` (and equals pinned version if given) -> **skip**.
3. Check prerequisite tools (`requires`).
4. Resolve package manager and package name; if none -> report the manual download URL.
5. Run backend install (`--dry-run` only prints commands).
6. **Verify**: re-detect on PATH, confirm >= `min_version`, warn if pinned version differs.
7. Log result.

## 5. Update flow
`check` queries each backend for the candidate version (`apt-cache policy`, `brew info --json`,
`choco search`, `pacman -Si`, `dnf repoquery`) and compares with installed. `upgrade` runs the
backend upgrade only for tools with `candidate > installed`.

## 6. Compatibility and version control
- Platform differences are isolated in backends and the registry's per-manager package map.
- `min_version` guards compatibility with eSim; `--tool-version` pins exact versions where the
  manager supports it (apt, dnf, choco). pacman/brew warn and install latest.

## 7. Error handling
Every failure path logs a specific reason (missing manager, missing sudo, offline, package not
available, installed-but-not-on-PATH, too-old version) and returns a non-zero exit code.

## 8. Security
Commands are executed as argument lists (no shell), so tool names cannot inject commands;
packages come only from the registry and the system's own package manager (signed repos).

## 9. Future work
Tool-specific config templates (e.g., ngspice `.spiceinit`), GUI (PyQt, matching eSim), registry
hosted remotely with signature check, pip/conda sources for Python libraries, parallel installs,
rollback on failure.
