import argparse
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import signal
import threading
import time
import yaml
import cv2

from capture import FrameSource
from detector import Detector
from actions import ActionEngine

STOP = threading.Event()
PAUSE = threading.Event()

# Only these clearly identified transitions are automated.
ACTION_ORDER = ["party_confirm", "quest_select", "next_quest", "replay", "retry"]
STOP_STATES = {"tickets_empty", "stamina_empty", "connection_retry",
               "rank_up", "daily_notice", "event_notice"}

def setup_logging():
    log = logging.getLogger("bbsbot")
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    file_handler = RotatingFileHandler("automation.log", maxBytes=1_000_000,
                                       backupCount=3, encoding="utf-8")
    file_handler.setFormatter(fmt)
    log.addHandler(console)
    log.addHandler(file_handler)
    return log

def save_error_frame(frame):
    Path("debug").mkdir(exist_ok=True)
    name = f"debug/error_{int(time.time())}.png"
    cv2.imwrite(name, frame)
    return name

def hotkeys():
    try:
        from pynput import keyboard
        def on_press(key):
            if key == keyboard.Key.f12:
                STOP.set()
                return False
            if key == keyboard.Key.f10:
                if PAUSE.is_set():
                    PAUSE.clear()
                else:
                    PAUSE.set()
        listener = keyboard.Listener(on_press=on_press)
        listener.daemon = True
        listener.start()
    except Exception:
        pass

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    log = setup_logging()
    hotkeys()
    signal.signal(signal.SIGINT, lambda *_: STOP.set())

    source = FrameSource(cfg)
    detector = Detector(cfg)
    actions = ActionEngine(cfg)

    limits = cfg["limits"]
    fps = max(0.5, float(cfg["capture"].get("fps", 3)))
    interval = 1.0 / fps
    started = time.monotonic()
    last_change = started
    last_signature = None
    stable = {}
    loops = 0
    last_frame = None

    log.info("Started. F12 = stop; F10 = pause/resume; Ctrl+C = stop.")
    try:
        while not STOP.is_set():
            now = time.monotonic()
            if now - started > limits["max_runtime_seconds"]:
                log.warning("Maximum runtime reached.")
                break
            if loops >= limits["max_loops"]:
                log.info("Maximum loop count reached.")
                break
            if PAUSE.is_set():
                time.sleep(0.2)
                continue

            frame = source.grab()
            last_frame = frame
            matches = detector.detect(frame)
            ocr_hits = detector.ocr_detect(frame, cfg)
            states = set(matches) | ocr_hits

            signature = tuple(sorted(states))
            if signature != last_signature:
                last_signature = signature
                last_change = now
                log.info("Detected states: %s", ", ".join(sorted(states)) or "none")

            # Stop rather than dismiss or interact with unexpected notices/popups.
            stop_hit = states & STOP_STATES
            if stop_hit:
                log.warning("Safety stop: %s", ", ".join(sorted(stop_hit)))
                break

            if now - last_change > limits["no_change_timeout_seconds"]:
                log.error("No visible state change watchdog triggered.")
                break

            # Require repeated template detection before acting. OCR-only detections
            # are intentionally informational and never provide tap coordinates.
            for name in ACTION_ORDER:
                if name in matches:
                    stable[name] = stable.get(name, 0) + 1
                else:
                    stable[name] = 0

                required = int(cfg["timing"].get("state_stability_frames", 2))
                if stable[name] >= required:
                    if actions.tap_match(matches[name]):
                        log.info("Tapped %s (confidence %.3f)", name, matches[name].score)
                        if name in {"next_quest", "replay", "retry"}:
                            loops += 1
                        time.sleep(float(cfg["timing"].get("transition_wait_seconds", 1.5)))
                    stable[name] = 0
                    break

            time.sleep(interval)
    except Exception:
        log.exception("Fatal automation error.")
        if last_frame is not None and limits.get("screenshot_on_error", True):
            log.error("Saved debug screenshot: %s", save_error_frame(last_frame))
        raise
    finally:
        log.info("Stopped. Completed loop counter: %d", loops)

if __name__ == "__main__":
    main()
