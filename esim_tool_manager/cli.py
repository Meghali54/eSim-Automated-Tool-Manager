"""Command-line interface."""
import argparse
import sys

from . import __version__, config, logger
from .deps import system_checks, tool_dependencies
from .installer import Installer
from .platform_info import detect_manager, os_name
from .registry import load_registry
from .updater import Updater


def _table(headers, rows):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print(fmt.format(*["-" * w for w in widths]))
    for r in rows:
        print(fmt.format(*[str(x) for x in r]))


def _names(args, registry):
    names = list(registry) if getattr(args, "all", False) or not args.tools else args.tools
    bad = [n for n in names if n not in registry]
    if bad:
        sys.exit(f"Unknown tool(s): {', '.join(bad)}. Known: {', '.join(registry)}")
    return names


def cmd_list(args, reg):
    inst = Installer(reg, args.manager)
    rows = []
    for n, t in reg.items():
        st = inst.status(t)
        state = "OK" if st["meets_min"] else ("OLD" if st["version"] else "MISSING")
        rows.append((n, st["version"] or "-", t.min_version, state, st["path"] or "-"))
    print(f"Platform: {os_name()}   Package manager: {detect_manager(args.manager) or 'none'}\n")
    _table(["TOOL", "VERSION", "MIN", "STATUS", "PATH"], rows)


def cmd_deps(args, reg):
    bad = False
    for c in system_checks(args.manager):
        print(f"[{'OK' if c.ok else 'FAIL'}] {c.name}: {c.detail}")
        bad |= (not c.ok and c.fatal)
    for n in _names(args, reg):
        for c in tool_dependencies(reg[n], reg):
            print(f"[{'OK' if c.ok else 'FAIL'}] {n} needs {c.name}: {c.detail}")
            bad |= not c.ok
    return 1 if bad else 0


def cmd_install(args, reg):
    if not args.dry_run and any(not c.ok and c.fatal for c in system_checks(args.manager)):
        print("Environment check failed; run 'check-deps' for details.")
        return 1
    names = _names(args, reg)
    inst = Installer(reg, args.manager, args.dry_run)
    results = [inst.install(n, args.version if len(names) == 1 else None) for n in names]
    return 0 if all(results) else 1


def cmd_update(args, reg):
    up = Updater(reg, args.manager, args.dry_run)
    names = _names(args, reg)
    if args.check_only:
        rows = [(r["name"], r["installed"] or "-", r["available"] or "?",
                 "UPDATE" if r["update"] else "up-to-date") for r in up.check(names)]
        _table(["TOOL", "INSTALLED", "AVAILABLE", "STATE"], rows)
        return 0
    return 0 if up.upgrade(names) else 1


def cmd_configure(args, reg):
    script = config.configure(reg)
    print(f"Source this file to use the tools with eSim: {script}")
    return 0


def cmd_log(args, reg):
    print(logger.tail(args.lines))
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="esim-tm", description="eSim Automated Tool Manager")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--manager", choices=["apt", "dnf", "pacman", "brew", "choco", "winget"],
                   help="force a package manager")
    p.add_argument("--registry", help="path to a custom registry.json")
    sub = p.add_subparsers(dest="command", required=True)

    def add(name, fn, help_, tools=True):
        sp = sub.add_parser(name, help=help_)
        sp.set_defaults(func=fn)
        if tools:
            sp.add_argument("tools", nargs="*", help="tool names (default: all)")
            sp.add_argument("--all", action="store_true")
        return sp

    add("list", cmd_list, "show installed tools, versions and status", tools=False)
    add("check-deps", cmd_deps, "check system and tool dependencies")
    s = add("install", cmd_install, "install tools")
    s.add_argument("--tool-version", dest="version", help="exact version (single tool only)")
    s.add_argument("--dry-run", action="store_true")
    s = add("update", cmd_update, "check for / apply updates")
    s.add_argument("--check-only", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    add("configure", cmd_configure, "record tool paths and write env script", tools=False)
    s = add("log", cmd_log, "show recent actions", tools=False)
    s.add_argument("-n", "--lines", type=int, default=30)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    logger.get_logger(args.verbose)
    reg = load_registry(args.registry)
    return args.func(args, reg) or 0
