#!/usr/bin/env python3
"""Audit whether embedded app extensions support their containing iOS application.

Usage: python scripts/check_extension_compatibility.py /path/to/Facet.app
This is a read-only build check; it never edits an app or its extensions.
"""

from __future__ import annotations

import argparse
import plistlib
import sys
from pathlib import Path


def version(value: object) -> tuple[int, ...]:
    if not isinstance(value, str) or not value:
        raise ValueError(f"invalid MinimumOSVersion: {value!r}")
    parts = value.split(".")
    if any(not part.isdecimal() for part in parts):
        raise ValueError(f"invalid MinimumOSVersion: {value!r}")
    return tuple(int(part) for part in parts)


def minimum_os(bundle: Path) -> tuple[str, tuple[int, ...]]:
    plist_path = bundle / "Info.plist"
    with plist_path.open("rb") as stream:
        info = plistlib.load(stream)
    raw = info.get("MinimumOSVersion")
    return str(raw), version(raw)


def audit(app: Path) -> list[str]:
    if not app.is_dir() or app.suffix != ".app":
        raise ValueError(f"expected an .app directory: {app}")
    raw_app_version, app_version = minimum_os(app)
    findings = [f"App {app.name}: minimum iOS {raw_app_version}"]
    for extension in sorted((app / "PlugIns").glob("*.appex")):
        raw_extension_version, extension_version = minimum_os(extension)
        if extension_version > app_version:
            findings.append(
                f"INCOMPATIBLE {extension.name}: minimum iOS {raw_extension_version} "
                f"exceeds containing app minimum iOS {raw_app_version}"
            )
        else:
            findings.append(f"OK {extension.name}: minimum iOS {raw_extension_version}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="Path to a built iOS .app directory")
    args = parser.parse_args(argv)
    try:
        findings = audit(args.app)
    except (OSError, ValueError, plistlib.InvalidFileException) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for finding in findings:
        print(finding)
    return 1 if any(item.startswith("INCOMPATIBLE ") for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
