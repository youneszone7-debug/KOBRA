from dataclasses import dataclass
from pathlib import Path
import cv2
import numpy as np

@dataclass
class Match:
    name: str
    score: float
    center: tuple[int, int]
    box: tuple[int, int, int, int]

class Detector:
    def __init__(self, config, templates_dir="templates"):
        self.cfg = config["detector"]
        self.root = Path(templates_dir)
        self.templates = {}
        self._load_templates()

    def _load_templates(self):
        for path in self.root.glob("*.png"):
            img = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if img is not None:
                self.templates[path.stem] = img

    def detect(self, frame):
        found = {}
        for name, template in self.templates.items():
            roi_cfg = self.cfg.get("rois", {}).get(name)
            x0, y0 = 0, 0
            search = frame
            if roi_cfg:
                x0, y0, w, h = map(int, roi_cfg)
                search = frame[y0:y0+h, x0:x0+w]
                if search.size == 0:
                    continue

            threshold = self.cfg.get("thresholds", {}).get(
                name, self.cfg.get("default_threshold", 0.88))
            scales = self.cfg.get("multi_scales", [1.0])
            best = None

            for scale in scales:
                tw = max(1, int(template.shape[1] * scale))
                th = max(1, int(template.shape[0] * scale))
                if tw > search.shape[1] or th > search.shape[0]:
                    continue
                resized = cv2.resize(template, (tw, th))
                result = cv2.matchTemplate(search, resized, cv2.TM_CCOEFF_NORMED)
                _, score, _, loc = cv2.minMaxLoc(result)
                if best is None or score > best[0]:
                    best = (float(score), loc, tw, th)

            if best and best[0] >= threshold:
                score, (x, y), w, h = best
                box = (x0+x, y0+y, w, h)
                found[name] = Match(name, score,
                                    (box[0] + w//2, box[1] + h//2), box)
        return found

    def ocr_detect(self, frame, config):
        """Optional OCR fallback. Returns detected state names, never click coordinates."""
        if not config.get("ocr", {}).get("enabled", False):
            return set()
        try:
            import pytesseract
            text = pytesseract.image_to_string(frame).lower()
        except Exception:
            return set()
        hits = set()
        for state, words in config["ocr"].get("keywords", {}).items():
            if any(word.lower() in text for word in words):
                hits.add(state)
        return hits
