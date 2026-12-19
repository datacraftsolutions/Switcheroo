"""When it should be dark. Works offline: the place comes from the computer's time zone."""
import math
import os
import re
import time
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

ZONES = Path("/usr/share/zoneinfo")
DUSK, DAWN = 18 * 60, 6 * 60   # when the place is unknown


def minutes(text):
    """Minutes after midnight, from text such as 19:30."""
    m = re.fullmatch(r"(\d{1,2}):(\d\d)", str(text))
    if not m or int(m[1]) > 23 or int(m[2]) > 59:
        raise ValueError("Times must look like 19:30")
    return int(m[1]) * 60 + int(m[2])


def zone():
    """The time zone's name, such as Asia/Manila."""
    name = os.environ.get("TZ", "").lstrip(":")
    if "/" not in name:
        name = os.path.realpath("/etc/localtime")
    return name.split("/zoneinfo/")[-1]


@lru_cache(maxsize=4)
def place(name):
    """Latitude and longitude of a time zone's main city, or None."""
    try:
        for line in (ZONES / "tzdata.zi").read_text().splitlines():   # old names point to new ones
            part = line.split()
            if part[:1] == ["L"] and part[2] == name:
                names = (name, part[1])
                break
        else:
            names = (name,)
    except (OSError, IndexError):
        names = (name,)
    for table in ("zone.tab", "zone1970.tab"):
        try:
            rows = [r.split("\t") for r in (ZONES / table).read_text().splitlines() if not r.startswith("#")]
        except OSError:
            continue
        for want in names:
            for row in rows:
                if len(row) > 2 and row[2] == want:
                    return tuple(_degrees(s) for s in re.findall(r"[+-]\d+", row[1]))
    return None


def _degrees(text):
    sign, digits = -1 if text[0] == "-" else 1, text[1:]
    d = len(digits) - (2 if len(digits) <= 5 else 4)   # DDMM, DDDMM, DDMMSS or DDDMMSS
    rest = digits[d:]
    return sign * (int(digits[:d]) + int(rest[:2]) / 60 + int(rest[2:] or 0) / 3600)


def sun_is_up(moment, lat, lon):
    """Low-precision solar position, right to about a minute."""
    n = (moment.timestamp() - 946728000) / 86400   # days since noon on 1 January 2000
    g = math.radians(357.528 + 0.9856003 * n)
    ecliptic = math.radians(280.460 + 0.9856474 * n + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    tilt = math.radians(23.439 - 4e-7 * n)
    right = math.atan2(math.cos(tilt) * math.sin(ecliptic), math.cos(ecliptic))
    declination = math.asin(math.sin(tilt) * math.sin(ecliptic))
    hour = math.radians((280.46062 + 360.98564737 * n + lon) % 360) - right
    lat = math.radians(lat)
    height = math.asin(math.sin(lat) * math.sin(declination) + math.cos(lat) * math.cos(declination) * math.cos(hour))
    return math.degrees(height) > -0.833


def now():
    time.tzset()   # notice when someone travels
    return datetime.now().astimezone()


def dark_hours(options, moment=None):
    """(dark from, dark until) in minutes after midnight. None when the sun does not rise or set today."""
    if options["schedule"] == "times":
        return minutes(options["dark_from"]), minutes(options["dark_until"])
    spot = place(zone())
    if not spot:
        return DUSK, DAWN
    moment = moment or now()
    start = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    up = [sun_is_up(start + timedelta(minutes=i), *spot) for i in range(1441)]
    rise = next((i for i in range(1, 1441) if up[i] and not up[i - 1]), None)
    sets = next((i for i in range(1, 1441) if up[i - 1] and not up[i]), None)
    return None if rise is None or sets is None else (sets % 1440, rise % 1440)


def is_dark(options, moment=None):
    moment = moment or now()
    hours = dark_hours(options, moment)
    if hours is None:
        return not sun_is_up(moment, *place(zone()))
    start, end = hours
    at = moment.hour * 60 + moment.minute
    return start <= at < end if start <= end else at >= start or at < end
