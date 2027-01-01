#!/usr/bin/env python3
"""Update the collector's temporary application from the integrated fork."""
import ast
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

API = "https://api.github.com/repos/PeterSuh-Q3/OpCore-Simplify/commits/main"
ARCHIVE = "https://codeload.github.com/PeterSuh-Q3/OpCore-Simplify/zip/{}"
LIMIT = 64 * 1024 * 1024


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "OpCore-Collector"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Update exceeds size limit")
    return data


def install(root):
    sha = json.loads(fetch(API))["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid commit identifier")
    with tempfile.TemporaryDirectory(prefix="opcore-update-", dir=str(root.parent)) as temp:
        stage = Path(temp) / "source"
        stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(fetch(ARCHIVE.format(sha)))) as archive:
            total = 0
            for entry in archive.infolist():
                path = PurePosixPath(entry.filename)
                if len(path.parts) < 2:
                    continue
                relative = PurePosixPath(*path.parts[1:])
                if relative.is_absolute() or ".." in relative.parts or entry.is_dir():
                    continue
                if relative.parts[0] not in ("Scripts", "OpCore-Simplify.py", "updater.py", "LICENSE"):
                    continue
                if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Symbolic link in update")
                total += entry.file_size
                if total > LIMIT:
                    raise ValueError("Expanded update exceeds size limit")
                destination = stage.joinpath(*relative.parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(archive.read(entry))
        for name in ("OpCore-Simplify.py", "updater.py", "Scripts/report_selection.py",
                     "Scripts/gathering_files.py", "Scripts/kext_maestro.py"):
            if not (stage / name).is_file():
                raise ValueError("Missing update file: " + name)
        source = (stage / "OpCore-Simplify.py").read_text(encoding="utf-8")
        if not all(marker in source for marker in ("--collector-report", "--collector-acpi", "--collector-output")):
            raise ValueError("Update lacks collector integration")
        gathering = (stage / "Scripts/gathering_files.py").read_text(encoding="utf-8")
        if 'dortania_builds_data["OpenCorePkg"]["versions"][0]' not in gathering:
            raise ValueError("Update lacks automatic OpenCorePkg selection")
        for file in stage.rglob("*.py"):
            ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
        # Rename the complete runtime tree only after all checks pass.
        previous = Path(temp) / "previous"
        os.rename(root, previous)
        try:
            os.rename(stage, root)
        except Exception:
            os.rename(previous, root)
            raise
    print("OpCore-Simplify updated from integrated fork: " + sha[:12])


if __name__ == "__main__":
    try:
        install(Path(sys.argv[1]))
    except Exception as error:
        print("Update unavailable; using bundled OpCore-Simplify: {}".format(error), file=sys.stderr)
