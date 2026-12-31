# Overlay Studio

An app allowing you to make custom overlays for your device.

Overlay Studio is inspired by Rainmeter, offering a more flexible approach to creating, customizing and managing desktop overlays. Whether you prefer designing things yourself or using AI, Overlay Studio gives you the tools to bring your ideas to your desktop.

## Download

1. Download `OverlayStudio.exe` from the [Releases](../../releases) page.
2. Double-click it. No installer is needed.

The exe is not code-signed yet, so Windows SmartScreen may show "Windows
protected your PC". Click **More info** and then **Run anyway**. You can verify
the download with the SHA-256 listed in the release notes.

On first launch Overlay Studio sets itself up in `%APPDATA%\OverlayStudio`:

```
%APPDATA%\OverlayStudio\
  overlays\         the 6 bundled overlays
  CustomOverlays\   overlays you make in Studio
  settings.json     sound on/off + volume
  state.json        which overlays are currently enabled
```

Your overlays and settings live outside the app, so updating is just replacing the `.exe` with a newer one.

## Features

* **Home** - see every overlay, toggle it on/off, reset it.
* **Studio** - build an overlay by dragging characters, decorations and floors onto a desktop preview, then tune position, scale, rotation, opacity and animation.
* **AI Studio** - generate an overlay with an AI assistant, then import and validate it in one click.
* **Custom Overlays** - everything you made with Studio, saved, editable and deletable.
* **Background engine** - overlays keep running after you close the window; the app stays in the tray.

## AI Creation Guide

1. Open "AI Studio" and click "Copy Prompt".
2. Paste the copied prompt into your preferred AI assistant.
3. Describe what you want your overlay to look like, including its appearance, animations and behavior.
4. Let the AI generate the required project files.
5. Once the files are ready, import the generated folder into AI Studio.
6. Overlay Studio will check the files for errors.

## Error Handling

If something is wrong with the generated files, Overlay Studio will display an error message. Click **Copy Error** and paste the error report into the same AI assistant you used to generate the overlay. It can then identify and fix the reported issues.

Once the files pass validation, you can import and use your overlay.

## Build from source

Requires Windows, Python 3.11+ and the packages in `requirements.txt`.

```bash
pip install -r requirements.txt
python build_app.py
```

The result is a single `dist\OverlayStudio.exe`.

## Project

Overlay Studio is an ongoing project. New features, improvements and tools are being developed to make desktop customization more accessible and flexible.
