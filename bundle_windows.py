#!/usr/bin/env python3
"""Resolve Windows PE imports completely, without parsing partial stream chunks."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from collections import deque

IMPORT = re.compile(r"^\s*DLL Name:\s*([^\r\n]+?)\s*$", re.IGNORECASE | re.MULTILINE)


def imported_names(binary):
    data = subprocess.check_output(["objdump", "-p", str(binary)])
    return IMPORT.findall(data.decode("utf-8", errors="replace"))


def bundle(folder, runtime, system, imports=imported_names):
    pending = deque()
    copied = set()
    seen = set()
    system_dirs = [system / "System32", system]

    def require(name, parent):
        if Path(name).name != name or "\\" in name:
            raise RuntimeError(f"Invalid DLL name {name!r} imported by {parent}")
        key = name.casefold()
        if key.startswith(("api-ms-win-", "ext-ms-win-")):
            return
        if key in seen:
            return
        seen.add(key)
        target = folder / name
        if target.is_file():
            pending.append(target)
        elif any((d / name).is_file() for d in system_dirs):
            # Never redistribute Windows system binaries.
            return
        elif (runtime / name).is_file():
            shutil.copy2(runtime / name, target)
            copied.add(name)
            pending.append(target)
            print(f"Bundled {name} (required by {parent})")
        else:
            raise RuntimeError(f"Missing dependency {name} imported by {parent}")

    # SDL2 compatibility loads SDL3 dynamically, so include it explicitly.
    require("SDL3.dll", "SDL2 compatibility runtime")
    for path in sorted(folder.glob("*.exe")):
        pending.append(path)
    for path in sorted(folder.glob("*.dll")):
        require(path.name, "existing package")
    while pending:
        binary = pending.popleft()
        for name in imports(binary):
            require(name, binary.name)
    print(f"Dependency audit complete: {len(seen)} unique DLL names, {len(copied)} copied.")
    return copied


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--runtime", type=Path, default=Path("/ucrt64/bin"))
    args = parser.parse_args()
    system = Path(subprocess.check_output(
        ["cygpath", "-u", os.environ.get("SystemRoot", r"C:\Windows")],
        text=True).strip())
    assert (args.folder / "libresprite.exe").is_file(), "libresprite.exe missing"
    assert (args.runtime / "SDL3.dll").is_file(), "SDL3.dll missing from UCRT64"
    bundle(args.folder, args.runtime, system)


if __name__ == "__main__":
    main()
