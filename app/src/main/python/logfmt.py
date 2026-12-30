"""Reference-parity console log formatting (Guild Glory style).

Extracted from the reference app's console pipeline
(`p1.AbstractC0715o` in the decompiled APK):

    line = "[" + time(HH:MM) + "]  " + level.padEnd(7) + message

    e.g.   [21:43]  BOOT   Developer Rushi core online
           [21:44]  MATCH  Group 1 · Finished
           [21:43]  WARN   Game server rate-limited (HTTP 429) · retry in a few minutes

Levels used by the reference: BOOT, INFO, RUN, WARN, READY, MATCH, INGAME,
SYNC, ERROR. Duplicate lines (same level+message, whitespace collapsed) are
dropped, exactly like the reference console does.
"""

import re
import time

LEVELS = ("BOOT", "INFO", "RUN", "WARN", "READY", "MATCH", "INGAME", "SYNC", "ERROR")

# Reference regexes (translated from the decompiled matchers).
RE_RATE_LIMIT = re.compile(r"rate limited\s*\(HTTP\s*429\)|too many requests|HTTP 429", re.I)
RE_LOGIN_INCOMPLETE = re.compile(r"Login incomplete", re.I)
RE_HONOR_UNAVAILABLE = re.compile(r"Honor unavailable|sign-in network error", re.I)

_PREFIX_STRIP = re.compile(r"^\s*\[?(?:INFO|SUCCESS|WARN|WARNING|ERROR|DEBUG)\]?[\s:|\-–]+")


def strip_level_prefix(text):
    """`[INFO] foo` / `WARN: foo` jaise engine prefixes hata do."""
    return _PREFIX_STRIP.sub("", text or "", count=1)


def fmt(level, message, ts=None):
    """Ek console line reference format me."""
    lvl = (level or "INFO").upper()
    if lvl == "WARNING":
        lvl = "WARN"
    lvl = lvl[:7]
    stamp = ts or time.strftime("%H:%M")
    return "[" + stamp + "]  " + lvl.ljust(7) + " " + str(message)


def classify(message):
    """Native engine line → level (reference classifier ka simplified roop)."""
    m = (message or "").lower()
    if RE_RATE_LIMIT.search(m):
        return "WARN"
    if "429" in m or "too many requests" in m:
        return "WARN"
    if "skipped" in m or "login incomplete" in m:
        return "WARN"
    if "honor unavailable" in m or "honour unavailable" in m:
        return "WARN"
    if "offline" in m or "relaunch" in m:
        return "SYNC"
    if "finished" in m or "match #" in m or "entering arena" in m:
        return "MATCH"
    if "landed" in m:
        return "INGAME"
    if "launched" in m or "starting" in m:
        return "RUN"
    if "ready" in m and "account" in m:
        return "READY"
    if "error" in m or "fail" in m or "failed" in m:
        return "ERROR"
    return "INFO"


def pretty_region_list(regions):
    out = [str(r).upper() for r in regions if r]
    return ", ".join(out)


def mode_label(mode):
    m = (mode or "BR_RANK").upper()
    if m in ("BR_CLASSIC", "CLASSIC", "BR CLASSIC"):
        return "BR Classic"
    if m in ("CS_RANK", "CS", "CS RANK"):
        return "CS Rank"
    return "BR Ranked"


def mode_risk_line(mode):
    """Reference UI ke exact risk labels."""
    m = (mode or "BR_RANK").upper()
    if m in ("BR_CLASSIC", "CLASSIC", "BR CLASSIC"):
        return "Classic Battle Royale Honor Low Risk"
    if m in ("CS_RANK", "CS", "CS RANK"):
        return "CS Rank Honor Risk"
    return "Ranked Battle Royale Honor Risk"
