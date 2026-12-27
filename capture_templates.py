"""Capture a screenshot and interactively save cropped PNG templates."""
import argparse
from pathlib import Path
import cv2
from capture import FrameSource
import yaml

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="config.yaml")
    p.add_argument("--name", required=True, help="e.g. retry, next_quest, tickets_empty")
    args = p.parse_args()
    with open(args.config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    frame = FrameSource(cfg).grab()
    cv2.imshow("Select template area, then press ENTER; ESC cancels", frame)
    x, y, w, h = map(int, cv2.selectROI("Select template area, then press ENTER; ESC cancels",
                                        frame, showCrosshair=True, fromCenter=False))
    cv2.destroyAllWindows()
    if w <= 0 or h <= 0:
        print("Cancelled.")
        return
    Path("templates").mkdir(exist_ok=True)
    out = Path("templates") / f"{args.name}.png"
    cv2.imwrite(str(out), frame[y:y+h, x:x+w])
    print(f"Saved {out}")

if __name__ == "__main__":
    main()
