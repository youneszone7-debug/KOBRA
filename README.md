# Bleach: Brave Souls UI automation scaffold

This is a conservative, screen-only desktop/Android UI automation scaffold.
It does not read process memory, inject DLLs, inspect game files, or modify game data.

## Setup

1. Use Python 3.10+ and create a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. For OCR fallback, install the Tesseract OCR application separately and ensure
   `tesseract` is on PATH. OCR detections are informational only; they never cause taps.
4. For Android/emulator use, enable ADB debugging and verify `adb devices`.
   Set both `capture.source: adb` and `input.backend: adb`.
5. For desktop use, set `capture.source: mss` and `input.backend: desktop`.
   Keep the game window visible and at a stable resolution.

## Create templates

Capture each visible button/state separately, at the same UI scale used during play:

```bash
python capture_templates.py --name party_confirm
python capture_templates.py --name quest_select
python capture_templates.py --name loading
python capture_templates.py --name auto_battle
python capture_templates.py --name stage_clear
python capture_templates.py --name rewards
python capture_templates.py --name next_quest
python capture_templates.py --name replay
python capture_templates.py --name retry
python capture_templates.py --name tickets_empty
python capture_templates.py --name stamina_empty
python capture_templates.py --name connection_retry
python capture_templates.py --name rank_up
python capture_templates.py --name daily_notice
python capture_templates.py --name event_notice
```

Template filenames (without `.png`) are state names. Set ROIs and confidence
thresholds in `config.yaml`; coordinates are relative to the captured frame.
Start with conservative thresholds and test against screenshots before enabling
input. A template match is only as reliable as the screenshot/template quality.

## Run

```bash
python main.py
```

- `F12`: stop
- `F10`: pause/resume
- `Ctrl+C`: stop from terminal
- `pyautogui`'s corner failsafe is also enabled for desktop input.

The loop is intentionally limited and conservative: it stops on empty ticket/
stamina indicators and on detected notices or connection dialogs rather than
trying to dismiss unknown popups. The watchdog also stops when the screen state
does not change for the configured interval.

## Important limitations

- This is a starting scaffold, not a guaranteed working bot. UI layouts, localization,
  scaling, animation, and emulator dimensions affect matching accuracy.
- `loading`, `auto_battle`, `stage_clear`, and `rewards` are detected for monitoring;
  the script does not attempt to infer or manipulate hidden game state.
- Check the game's current Terms of Service and publisher rules before using
  automation. Repetitive input automation may violate rules, trigger anti-cheat
  systems, or risk account restrictions. Use at your own discretion.
- Do not use this with purchases, account credentials, or unattended long-running
  sessions. Test in a safe, supervised environment first.

## Build a Windows EXE without installing Python locally

A GitHub Actions workflow is included in `.github/workflows/build-windows.yml`.
Follow `BUILD_WINDOWS.txt`: upload this project to a GitHub repository, run the
workflow, then download the `BBSQuestAutomation-Windows` artifact. The build is
performed on a hosted Windows machine, so your PC does not need Python. Keep the
EXE, `config.yaml`, and `templates/` together after extracting the artifact.
OCR is disabled by default because Tesseract is a separate optional install.
