"""Build in a new folder. Reads only hash-pinned map data from the release ZIP."""
import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from zipfile import ZipFile

from native_runtime import assemble

ROOT = Path(__file__).resolve().parent
FILES = ("editor.py", "canvas.py", "router.py", "comparison.py",
         "register_view.py", "export_diagram.py", "pack_map.py", "launch.cs")
# SHA-256 of the sorted, compact JSON object mapping data paths to file digests.
DATA_SHA256 = "d42e1b6f4ec46d4cb9a3764a07ca48047e388ea8381d141eff12998519dd29e6"


def take_data(archive, dest):
    with ZipFile(archive) as z:
        if len(set(z.namelist())) != len(z.namelist()):
            raise ValueError("Duplicate paths in the archive")
        catalog = z.getinfo("Legal Map/manifest.json")
        if catalog.file_size > 2_000_000:
            raise ValueError("Unexpected manifest size")
        manifest = json.loads(z.read(catalog))
        data = {k: v for k, v in manifest["sha256"].items()
                if not k.startswith("runtime/")
                and Path(k).suffix in (".pdf", ".png", ".jsonl", ".json", ".drawio")}
        digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode())
        if digest.hexdigest() != DATA_SHA256:
            raise ValueError("Data manifest does not match this source release")
        total = 0
        for name, expected in data.items():
            item = z.getinfo("Legal Map/" + name)
            total += item.file_size
            target = (dest / name).resolve()
            if total > 500_000_000 or not target.is_relative_to(dest):
                raise ValueError("Unexpected map data")
            raw = z.read(item)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch for {name}")
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_bytes(raw)
        return data


def check_window(folder):
    env = {k:v for k,v in os.environ.items()
           if not k.startswith(("QT_", "PYTHON"))}
    env["QT_QPA_PLATFORM"] = "offscreen"
    cmd = """
from editor import QApplication, Window
app = QApplication([])
window = Window()
window.resize(1100,740)
window.show()
app.processEvents()
assert not window.grab().isNull()
print(len(window.nodes), 'cards. Qt window ready.')
"""
    subprocess.run([folder/"runtime/python.exe", "-B", "-c", cmd],
                   cwd=folder, env=env, timeout=120, check=True)


def build(archive, output):
    if (sysconfig.get_platform() != "win-amd64" or sys.implementation.name != "cpython"
        or sys.version_info[:3] != (3,14,10) or sys.prefix == sys.base_prefix
        or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise RuntimeError("Use a standard Windows x64 CPython 3.14.10 virtual environment")
    for package in ("PySide6-Essentials", "shiboken6"):
        if version(package) != "6.12.1":
            raise RuntimeError(f"Expected {package} version 6.12.1")
    csc = Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if not csc.is_file():
        raise FileNotFoundError("Install .NET Framework with its C# compiler")
    if output.exists():
        raise FileExistsError("Choose a new output folder. Existing work is never overwritten.")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        app = Path(temp) / "map"
        app.mkdir()
        hashes = take_data(archive, app)
        for name in FILES:
            shutil.copyfile(ROOT/name, app/name)
        assemble(app/"runtime")
        subprocess.run([csc,"/nologo","/noconfig","/target:winexe","/platform:x64",
                        "/reference:System.dll","/reference:System.Windows.Forms.dll",
                        "/debug-","/optimize+","/out:Legal Map.exe","launch.cs"],
                       cwd=app,check=True)
        check_window(app)
        if hashlib.sha256((app/"Working map.json").read_bytes()).hexdigest() != hashes["Working map.json"]:
            raise RuntimeError("Map changed during build test")
        app.rename(output)
    print("Build complete. Open Legal Map.exe in the output folder.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.archive.resolve(), args.output.resolve())

