# Build Legal Map on Windows

The [web archive](https://prisonrecords.github.io/index.html#records) works without an installation. The editable desktop map runs offline on a Windows x64 PC. Its EXE launches Python and Qt from the same folder. Keep the whole folder together.

[Download Windows x64](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v2/Legal-Map-Windows.zip) · [Runtime sources](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v2/Legal-Map-Sources.zip)

Extract the entire Windows ZIP into a writable folder. The launcher is unsigned. The distributed app uses the [Microsoft Visual C++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) on the host. The data archive below is for building your own copy.

## Requirements

- Standard [CPython 3.14.10](https://www.python.org/downloads/windows/) for Windows x64, with the Python launcher, standard library and pip. Use the regular build with the GIL enabled.
- .NET Framework 4.8 with the x64 C# compiler. The build was tested with compiler file version 4.8.9221.0.
- [PySide6-Essentials and shiboken6](native-requirements.txt), both pinned to 6.12.1.
- The source for this edition and **Legal-Map-data.zip** from the matching [release](https://github.com/PrisonRecords/prisonrecords.github.io/releases/tag/map-v2). Keep the ZIP intact. No executable from a release is needed.

## Build

1. Download the [map-v2 source](https://github.com/PrisonRecords/prisonrecords.github.io/archive/refs/tags/map-v2.zip) and extract it to a short writable path.
2. Open the extracted `desktop` folder containing `build_native.py`. Save [Legal-Map-data.zip](https://github.com/PrisonRecords/prisonrecords.github.io/releases/download/map-v2/Legal-Map-data.zip) in that folder. Leave the data ZIP compressed.
3. Open PowerShell in that folder. Run `Get-FileHash .\Legal-Map-data.zip -Algorithm SHA256` and compare the result with `bc4f10564cea66e7bd07202b15c823b81cca1dc00f920e92b8e517d7647d447d`. If it differs, stop and check the download.
4. Run the commands below one at a time. Stop on any error. Choose a new output folder. If working from a clone, keep the environment, archive and output outside tracked files.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r native-requirements.txt
.\.venv\Scripts\python.exe -B build_native.py Legal-Map-data.zip LegalMap
```

The builder verifies the names and SHA-256 hashes of 444 data files. It copies the editor source from this checkout, collects the portable runtime from the environment and compiles `launch.cs`. It renders the editor offscreen and checks that the saved map is unchanged. Expect **581 cards. Qt window ready.** A manifest mismatch means the source and data need checking. Do not bypass the check.

## Test the desktop app

Open `LegalMap\Legal Map.exe`. Double-click a state, select a card, press **Ctrl+T** to trace connections and open a cited PDF. Local records work offline. Web links connect to external publishers.

Edits save to **Working map.json** in the output folder. A standalone ZIP includes edits, documents and executable code. Review it before sharing. Keep private notes, environments and build output out of commits. Build a new edition in a separate folder so existing edits survive.

## What's included

The source covers the launcher, Qt editor and packaging tools. The build uses published Python and Qt binaries. Expect different executable hashes across builds. The launcher is unsigned. If your organization blocks it, use the web archive.

The data ZIP contains the board, diagrams, ledgers, portraits, source PDFs and a manifest. A matching checksum verifies the files against this edition. It cannot establish that a claim in a record is true.

For personal builds, see the included runtime notices. Before distributing binaries, review [Qt licensing](https://www.qt.io/licensing/open-source-lgpl-obligations), [Python licensing](https://docs.python.org/3/license.html) and other dependency terms. Preserve applicable notices, corresponding source access and recipients’ ability to replace the libraries.

