# eSim Automated Tool Manager (`esim-tm`)

Python CLI (standard library only, Python >= 3.8) that installs, version-checks, updates and
configures the external tools eSim depends on (Ngspice, KiCad, GHDL, Verilator, Icarus Verilog, Python).

**Screening-task requirements covered:** Tool Installation Management, Update & Upgrade System,
Dependency Checker, User Interface (CLI + action log), and Configuration Handling.
Optional features: Linux/macOS/Windows support and apt / dnf / pacman / Homebrew / winget / Chocolatey integration.

## Setup
```bash
unzip esim-tool-manager.zip && cd esim-tool-manager
python3 --version                 # needs >= 3.8, no pip packages required
python3 -m esim_tool_manager --help
# optional: pip install -e .      # gives you the `esim-tm` command
```

## Usage
| Command | What it does |
|---|---|
| `python3 -m esim_tool_manager list` | Installed tools, versions, minimum required, status, path |
| `python3 -m esim_tool_manager check-deps [tools]` | Package manager, sudo, disk space, network, tool prerequisites |
| `python3 -m esim_tool_manager install ngspice kicad` | Install tools (skips ones already satisfying the minimum version) |
| `python3 -m esim_tool_manager install ngspice --tool-version 42` | Version pinning (apt, dnf, choco) |
| `python3 -m esim_tool_manager install --all --dry-run` | Show what would run, change nothing |
| `python3 -m esim_tool_manager update --check-only` | Installed vs. available versions |
| `python3 -m esim_tool_manager update` | Upgrade tools that have updates |
| `python3 -m esim_tool_manager configure` | Save tool paths to `~/.esim_tool_manager/config.json` and write `esim_env.sh` / `esim_env.bat` |
| `python3 -m esim_tool_manager log -n 50` | Recent actions (installs, updates, errors) |

Global flags: `-v` verbose, `--manager apt|dnf|pacman|brew|choco|winget`, `--registry my_registry.json`.
Set `ESIM_TM_HOME` to change where config/log are stored.

## Testing
```bash
python3 -m unittest discover -s tests -t .     # unit tests
python3 -m esim_tool_manager install ngspice --dry-run   # safe demo, no changes
python3 -m esim_tool_manager install ngspice             # real install (needs sudo on Linux)
python3 -m esim_tool_manager list                        # verify version detected
```
Source the generated env script to put tools on PATH for eSim: `source ~/.esim_tool_manager/esim_env.sh`.

## Adding a tool
Add an entry in `esim_tool_manager/registry.json` (binary names, version command + regex,
minimum version, per-package-manager package names). No code changes needed.

## Layout
```
esim_tool_manager/
  cli.py          argument parsing + output
  registry.py/.json  declarative tool definitions
  platform_info.py   OS + package-manager detection
  backends.py     apt/dnf/pacman/brew/choco adapters
  version.py      detect + parse + compare versions
  deps.py         dependency checker
  installer.py    install + post-install verification
  updater.py      update check + upgrade
  config.py       paths/env configuration
  logger.py       console + file logging
docs/DESIGN.md    architecture / design document
```

## Windows notes
- Uses **winget** (built into Windows 10/11) by default, falling back to Chocolatey. Check with `winget --version`.
- Only KiCad and Python have winget packages in the registry; other tools print a manual download link.
- Open the terminal as Administrator for installs. KiCad's `bin` folder is found automatically even if not on PATH.
