# Earthdata Auto Resume

Windows tool for monitoring NASA Earthdata Download. When the download state changes to `Interrupted` and the `Resume` button appears, the tool automatically clicks `Resume`.

## Features

- Detects the `Earthdata Download` window.
- Prints status logs in the terminal.
- Recognizes two states:
  - `Downloading` + `Pause`: download is running.
  - `Interrupted` + `Resume`: download is interrupted and should be resumed.
- Automatically clicks `Resume` when interruption is detected.

## Run From Python

Install dependencies once:

```powershell
python -m pip install -r requirements.txt
```

Run:

```powershell
python earthdata_auto_resume.py --interval 3
```

Test without clicking:

```powershell
python earthdata_auto_resume.py --interval 3 --dry-run
```

## Build Windows EXE

Double-click `build_windows.bat`, or run:

```powershell
.\build_windows.bat
```

After building, the executable will be here:

```text
dist\EarthdataAutoResume.exe
```

Users can run the `.exe` directly. Keep Earthdata Download open while this tool is running.

## Upload To GitHub

1. Create a new GitHub repository, for example `earthdata-auto-resume`.
2. Open a terminal in this folder.
3. Run:

```powershell
git init
git add .
git commit -m "Initial Earthdata auto resume tool"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/earthdata-auto-resume.git
git push -u origin main
```

4. To share the `.exe`, create a GitHub Release and upload:

```text
dist\EarthdataAutoResume.exe
```

## Notes

- This tool is designed for Windows.
- If Earthdata Download is run as administrator, run this tool as administrator too.
- If the app UI language or button text changes, update the text constants in `earthdata_auto_resume.py`.
