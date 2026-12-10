import math

import records
from records import new_id

APP = "sorat"
KEYS = ('rides',)


def initial():
    return {"app": APP, "rides": []}


def parse_backup(text):
    return records.check(text, APP, KEYS)


def distance(a, b):
    """Metres between two (lat, lon) points."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 12742000 * math.asin(math.sqrt(h))


class Meter:
    def __init__(self):
        self.km = self.top = self.speed = self.moving = 0.0
        self.last = None

    def add(self, lat, lon, speed, accuracy, seconds):
        """One GPS fix; speed in m/s (may be None), seconds is the fix time."""
        if accuracy is not None and accuracy > 30:
            return
        point = (lat, lon)
        if self.last is None:
            self.last = (point, seconds)
            return
        gap = seconds - self.last[1]
        if gap <= 0:
            return
        step = distance(self.last[0], point)
        value = speed if speed is not None and speed >= 0 else step / gap
        if value > 90:  # over 320 km/h is a GPS jump
            self.last = (point, seconds)
            return
        self.speed = value * 3.6
        if value > 1:  # ignore GPS drift while standing
            self.km += step / 1000
            if gap < 15:
                self.moving += gap
            self.top = max(self.top, self.speed)
        self.last = (point, seconds)

    def average(self):
        return self.km / (self.moving / 3600) if self.moving else 0.0
