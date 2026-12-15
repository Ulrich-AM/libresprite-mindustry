#!/usr/bin/env python3
"""Resolve Windows PE imports completely, without parsing partial stream chunks."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from collections import deque

IMPORT = re.compile(r"^[ \t]*DLL Name:[ \t]*([^\r\n]+?)[ \t]*\r?$", re.IGNORECASE | re.MULTILINE)


def resolve_dir(value, convert=None):
    """Accept both MSYS and native Windows paths, using the host's actual filesystem."""
    candidates = [str(value)]
    if convert is None:
        def convert(path, flag):
            return subprocess.check_output(["cygpath", flag, path], text=True).strip()
    for flag in ("-am", "-au"):
        try:
            candidates.append(convert(str(value), flag))
        except (OSError, subprocess.CalledProcessError):
            pass
    for candidate in candidates:
        path = Path(candidate)
        if path.is_dir():
            return path.resolve()
    raise RuntimeError(f"Directory {value!r} not found; tried {candidates!r}")


def imported_names(binary):
    # resolve_dir returns a native absolute path when using Windows Python.
    data = subprocess.check_output(["objdump", "-p", str(binary.resolve())])
    return IMPORT.findall(data.decode("utf-8", errors="replace"))


def bundle(folder, runtime, system, imports=imported_names, extra=("SDL3.dll",)):
    pending = deque()
    copied = set()
    seen = set()
    system_dirs = [system / "System32", system]

    def require(name, parent):
        if Path(name).name != name or "\\" in name or ":" in name:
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
        elif (runtime / name).is_file():
            shutil.copy2(runtime / name, target)
            copied.add(name)
            pending.append(target)
            print(f"Bundled {name} (required by {parent})")
        elif any((d / name).is_file() for d in system_dirs):
            # System libraries are provided by Windows.
            return
        else:
            raise RuntimeError(f"Missing dependency {name} imported by {parent}")

    # SDL2 compatibility loads SDL3 dynamically, so include it explicitly.
    for name in extra:
        require(name, "explicit runtime dependency")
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
    parser.add_argument("--runtime", default="/ucrt64/bin")
    parser.add_argument("--system", default=os.environ.get("SystemRoot", r"C:\Windows"))
    args = parser.parse_args()
    folder = resolve_dir(args.folder)
    runtime = resolve_dir(args.runtime)
    system = resolve_dir(args.system)
    print(f"Package: {folder}; UCRT64: {runtime}; Windows: {system}", flush=True)
    if not list(folder.glob("*.exe")):
        raise RuntimeError(f"No executable in {folder}")
    for name in ("SDL3.dll", "SDL2.dll", "libpixman-1-0.dll"):
        if not (runtime / name).is_file():
            raise RuntimeError(f"Required runtime {name} missing from {runtime}")
    bundle(folder, runtime, system, extra=("SDL3.dll", "SDL2.dll", "libpixman-1-0.dll"))


if __name__ == "__main__":
    main()
