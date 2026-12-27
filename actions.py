import random
import subprocess
import time

class ActionBackend:
    def tap(self, x, y):
        raise NotImplementedError

class DesktopBackend(ActionBackend):
    def __init__(self):
        import pyautogui
        self.pg = pyautogui
        self.pg.FAILSAFE = True

    def tap(self, x, y):
        self.pg.click(x=int(x), y=int(y))

class ADBBackend(ActionBackend):
    def __init__(self, serial=None):
        self.serial = serial

    def tap(self, x, y):
        cmd = ["adb"]
        if self.serial:
            cmd += ["-s", self.serial]
        cmd += ["shell", "input", "tap", str(int(x)), str(int(y))]
        subprocess.run(cmd, check=True, timeout=10)

class ActionEngine:
    def __init__(self, config):
        icfg = config["input"]
        self.backend = (ADBBackend(icfg.get("adb_serial"))
                        if icfg["backend"] == "adb" else DesktopBackend())
        self.radius = int(icfg.get("click_radius", 0))
        self.jitter = float(icfg.get("jitter_seconds", 0))
        self.cooldown = float(config["timing"]["tap_cooldown_seconds"])
        self.last_action = 0.0

    def tap_match(self, match):
        now = time.monotonic()
        if now - self.last_action < self.cooldown:
            return False
        x, y = match.center
        # Small bounded offsets prevent repeated exact-coordinate clicks.
        x += random.randint(-self.radius, self.radius)
        y += random.randint(-self.radius, self.radius)
        time.sleep(random.uniform(0, self.jitter))
        self.backend.tap(x, y)
        self.last_action = time.monotonic()
        return True
