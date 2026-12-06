# Silence-FirewallAudit

> Read-only Windows firewall profile status using PowerShell, or offline supplied profile JSON for testing.

Part of Silence Toolkit. Version 1.0.0 · MIT · Author: Silence.

## Quick start

Python 3.11 or newer. On Windows, double-click `run.cmd` after installing Python and any requirements, or run:

```cmd
py -3 -m pip install -r requirements.txt
py -3 main.py
```

Input: Press Enter for Windows or Supply Profile JSON. Use `--target` to supply it without the interactive prompt.

`--report output.html` selects a new output file; `--json` also saves JSON. Reports work offline and are saved locally. No automatic uploads.

## Tests and builds

`python -m unittest discover -s tests -v`

Windows CI configuration is provided under `.github/workflows/ci.yml`. It tests and packages the CLI using PyInstaller, then uploads a CI artifact. This archive does not contain a compiled Windows EXE or a verified Windows build.

## Limitations

This is a baseline implementation, not a certified security product. Only the features described above are implemented. Review report limitations. Use only files, systems, and test data you are authorized to examine. No exploitation, remote scanning, or credential collection.
