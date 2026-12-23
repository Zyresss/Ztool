# ztool

Add any program on your computer to the Windows right-click menu. ztool creates a
`Ztool` submenu with your programs, for files, folders, folder backgrounds and drives.

## Use

1. Run `ztool.exe`. No installation or admin rights needed.
2. Click **Create Project**, pick the program, and save. An icon is optional: by default the program's own icon is used.
3. Right-click a file or folder and choose **Ztool > your program**.

Double-click a project to edit it. **Destroy Project** removes it from the menu; the program itself is not touched.

On Windows 11 the submenu is under **Show more options** (or Shift + right-click).

The menu keeps working when ztool is closed.

## Remove

Run `ztool.exe --uninstall` to remove the whole menu, then delete `ztool.exe` and the folder `%APPDATA%\ztool`.

## Good to know

- `ztool.exe` is not code-signed, so Windows SmartScreen may warn on first run.
- The program receives the clicked path as its only argument, so it must accept a file or folder on its command line.
- Right-clicking the empty background of a drive root (such as `D:\`) can pass a malformed path to some programs. Right-click the drive itself instead.

## Develop

Requires Windows and Python 3.11 or later. Running from source needs no packages.

```powershell
python main.py            # run
python -m unittest        # test
python -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File build.ps1    # build dist\ztool.exe
```

To release a new version, change `__version__` in `ztool/__init__.py` and build again.
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the code is organised.
