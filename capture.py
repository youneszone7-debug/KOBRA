import io
import subprocess
import numpy as np
import cv2
from PIL import Image
import mss

class FrameSource:
    def __init__(self, config):
        self.cfg = config["capture"]
        self.source = self.cfg.get("source", "mss")
        if self.source == "mss":
            self.sct = mss.mss()

    def grab(self):
        if self.source == "adb":
            raw = subprocess.check_output(["adb", "exec-out", "screencap", "-p"], timeout=10)
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        else:
            monitor = self.sct.monitors[int(self.cfg.get("monitor", 1))]
            region = self.cfg.get("region")
            if region:
                left, top, width, height = map(int, region)
                monitor = {"left": left, "top": top, "width": width, "height": height}
            frame = np.array(self.sct.grab(monitor))[:, :, :3]
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        return frame
