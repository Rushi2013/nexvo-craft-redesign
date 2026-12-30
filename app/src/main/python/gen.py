# -*- coding: utf-8 -*-
"""
NEXVO MODS — Guest Account Generator (OB61 TURBO / v5.1)
Engine: KAIYO X GEN — OB61 TURBO ALL-SERVER STRICT + HOST FALLBACK
Flow: guest:register -> token:grant -> MajorRegister -> ChooseRegion ->
      MajorLogin -> GetLoginData ; single-id lock verify per region.
All accounts are named NEXVO1, NEXVO2, NEXVO3 ... (sequential).
Proxy pool from proxies.txt (per-worker rotate). Region "ALL" = all servers.
"""

import os, sys, json, uuid, random, secrets, time, hmac, hashlib, warnings, socket, threading, ipaddress, queue, string, base64, re
import requests, urllib3
from datetime import datetime
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

warnings.filterwarnings("ignore")
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
socket.setdefaulttimeout(6)
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

class _NullConsole:
    width = 80
    def print(self, *a, **k):
        return None
console = _NullConsole()
PRI, SEC, AMB, TXT, MUT = "#00E676", "#448AFF", "#FFC400", "#E0E0E0", "#9E9E9E"

AES_KEY = b'4>!?DMF*4U+:T$.4'
AES_IV  = b'tru1*eN!tIC.b}j~'
DEFAULT_AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
DEFAULT_AES_IV  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
APP_VERSION = "2.136.1"
CLIENT_VERSION = "1.135.4"
CLIENT_VERSION_CODE = "2019118645"
RELEASE_TAG = "OB56"
UNITY_VERSION = "2018.4.12f1"
UNITY_UA = f"UnityPlayer/{UNITY_VERSION} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
EQUIP_UNITY_VERSION = "2022.3.47f1"
EQUIP_UA = "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"

CURRENT_DIR = os.environ.get("NEXVO_DATA_DIR") or os.path.dirname(os.path.abspath(__file__))
GEN_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
TOKEN_CACHE_FILE = os.path.join(CURRENT_DIR, "token_cache.json")
GEN_FILE = os.path.join(CURRENT_DIR, "gen_last.json")


def _resolve_proxy_file():
    for _d in (CURRENT_DIR, GEN_DIR):
        _p = os.path.join(_d, "proxies.txt")
        try:
            if os.path.exists(_p) and os.path.getsize(_p) > 0:
                return _p
        except Exception:
            pass
    return os.path.join(GEN_DIR, "proxies.txt")


PROXY_FILE = _resolve_proxy_file()
OWNER = "@kaiyo19"
BRAND = "KAIYO X GEN"
BIO_TEXT = "KAIYO X GEN | @kaiyo19"

REGIONS = {
    "IND":"hi","BD":"bn","PK":"ur","ME":"ar","MENA":"ar","ID":"id","VN":"vi","TH":"th",
    "TW":"zh","SG":"en","LK":"en","CIS":"ru","RU":"ru","EU":"en","EUROPE":"en",
    "US":"en","USA":"en","NA":"en","BR":"pt","SAC":"es","CA":"en","MX":"es","LATAM":"es","AMERICA":"en"
}
REGION_LANG = {
    "BD":"bn","IND":"hi","IN":"hi","PK":"ur","SG":"en","ID":"id","ME":"ar","MENA":"ar",
    "CIS":"ru","RU":"ru","TH":"th","EU":"en","EUROPE":"en","US":"en","USA":"en",
    "SAC":"es","LK":"en","VN":"vi","BR":"pt","NA":"en","TW":"zh","CA":"en","MX":"es",
    "LATAM":"es","AMERICA":"en"
}
REGION_IP = {
    "IND":["49.36.0.0/14","117.192.0.0/12","106.51.0.0/16","27.107.0.0/16","103.241.0.0/16","182.64.0.0/11"],
    "BD":["27.147.128.0/17","37.111.192.0/19","114.130.0.0/17","115.127.0.0/17"],
    "PK":["39.32.0.0/11","111.68.96.0/19","182.176.0.0/12"],
    "ME":["2.88.0.0/13","5.100.0.0/14","37.104.0.0/13","94.200.0.0/13"],
    "MENA":["2.88.0.0/13","5.100.0.0/14","37.104.0.0/13"],
    "ID":["36.64.0.0/11","101.255.0.0/16","114.120.0.0/13","180.240.0.0/12"],
    "VN":["1.52.0.0/14","14.160.0.0/11","27.64.0.0/12","113.160.0.0/12"],
    "TH":["1.46.0.0/15","27.55.0.0/16","49.228.0.0/15","171.96.0.0/13"],
    "TW":["1.160.0.0/12","36.224.0.0/12","114.24.0.0/12"],
    "SG":["116.12.0.0/14","118.189.0.0/16","119.56.0.0/16"],
    "LK":["112.134.0.0/16","119.235.0.0/16"],
    "CIS":["2.92.0.0/14","5.136.0.0/13","31.128.0.0/12"],
    "RU":["2.92.0.0/14","5.136.0.0/13","31.128.0.0/12"],
    "EU":["2.16.0.0/12","5.144.0.0/14","62.0.0.0/12","80.0.0.0/11"],
    "EUROPE":["2.16.0.0/12","5.144.0.0/14","62.0.0.0/12","80.0.0.0/11"],
    "US":["3.0.0.0/9","8.0.0.0/12","24.0.0.0/10"],
    "USA":["3.0.0.0/9","8.0.0.0/12","24.0.0.0/10"],
    "NA":["3.0.0.0/9","8.0.0.0/12","24.0.0.0/10"],
    "CA":["3.0.0.0/9","24.0.0.0/10","99.224.0.0/11"],
    "MX":["187.128.0.0/10","201.128.0.0/10"],
    "LATAM":["186.0.0.0/10","190.0.0.0/11","200.0.0.0/11"],
    "BR":["177.0.0.0/13","186.192.0.0/12","189.0.0.0/11","200.96.0.0/12"],
    "SAC":["186.0.0.0/10","190.0.0.0/11","200.0.0.0/11"],
    "AMERICA":["3.0.0.0/9","8.0.0.0/12","186.0.0.0/10"],
}

AMERICA_REGIONS = {"AMERICA","US","USA","NA","BR","SAC","CA","MX","LATAM"}
LOGIN_REGION_OVERRIDES = {"BR":"SAC","CA":"NA","MX":"SAC","LATAM":"SAC","USA":"US"}
_CHOOSE_ALIASES = {
    "USA":"US","NA":"US","AMERICA":"US","EUROPE":"EU","CIS":"RU",
    "IND":"IND","IN":"IND","MENA":"ME","LATAM":"SAC","CA":"NA","MX":"SAC"
}
SPOOF_IP_HEADERS = str(os.environ.get("SPOOF_IP_HEADERS","1")).strip().lower() not in ("0","false","no","off")

OAUTH_HOSTS = [
    "https://100067.connect.garena.com",
    "https://ffmconnect.ppmainecoonghj.com",
    "https://connect.garena.com",
]

XOR_KEY = [0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
           0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30]

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af8"
    "4a41edcd3558556ec10f24f46c93ac64ca41a16732c46a2cb071246a79b89290"
    "32f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e1a0d80819fef8aab"
    "f03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb"
    "8ffc0517ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdb"
    "d66534d5a061359cdfd1fb680cd37918df9fdb3cf7d80067b0a3506c90063cf6"
    "2b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821be800883"
    "abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe"
    "2ec41ceb880cd86249eb71693f79f0bccf9e590c3fae12519fe08c7a1905d092"
    "7690109e0df28574bb14847225db1a59230e6662ed7730e15ff9a6c815cb41b4"
    "20edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f7"
    "4862f82c21d6694bac53f8ce80312a30068a6276a641c19b11d0305c6fe2f531"
    "ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d4171e38f9ac0b173"
    "f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86"
    "c976591a9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc6759"
    "36391312f688f89627845df222a91156555225be36f9714a0ba50246d0f003bd"
    "a3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c14396544a930b9"
    "8ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4"
    "629612287d4ee3ec5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe"
    "5d4872b2e98e651510c971667f3aca8b59f3e9d50e43"
)
FIELD_108 = bytes.fromhex(
    "474752450101010082020000243aa1bf13554be33f0200f6d1767341689308bc"
    "b2ea6977a24ad323be3aad7b0f970045730779eb3f10f98ec4545e7fc20809af"
    "d8b9ac72e102d368fd113c6fdf63de2e115e752baf5f9de63ba60fcfad85e322"
    "d3b8f43f0acf550f20197c806017da72975385ac1b7b60af2a62d17c2cdd4d00"
    "bd79ba4f3ee333332f616c8ac050469ca0da21d28f747dfc1f4341d4cde7dc5a"
    "5b68077ae3193ce4b5af27f051136e7e89730aba2eee8815a8543347bbbb1cd2"
    "bec50fea4f3854a446515374517da113d03a6d5ba41fa40e92a210818dc16330"
    "162541af3cfbb64f959294ddfaffb6a2786008888443b5b62de9a66f935dfcb8"
    "131549899b44ba189660b994e37b05e11f1e6c8a87382334c77c5e6dc12dded7"
    "bdedb9162a20c67b8a68cd796eee4b1d4ccba7afbfb4f333dbd8c2e1244026b9"
    "3dceeb1e105c3ab5b8fc8a81b621a2fa4bb5c6ce3419f5f4a774a5d36d6e4f5a"
    "b1696320b06f00d15df1708f97c45d74fa320492ef57f3efecdc9a2c55e72f42"
    "3db2d801f0c2601f1d4840bd25154d8343af2213fdef18a0e8d8b3465e25a9c7"
    "d53fe048ba8df26ce698a67ae0417f44dd5f0a4800b191e335189b63a9a2e861"
    "bb2906a8965f7c600d2cd30fdc7f3ff76ca3a665236af3d8468e7e97abff75e7"
    "fa5c777e06f94fb7dec27e5895dbb1482c5edac0d152dc2980ca67861198eb4f"
    "c98192a460a4e84f36301bcda484ba20c7732a525581407670ca265c5515971f"
    "44a50b58f0ea226e0a6c787c471d8159933b973781354425723baba8ac941f92"
    "3980b361db944ae691bad32f7cfc0985516e102c9d6f8beab6952eda6109c423"
    "1439f2962a1698b9d5340b25d7c54eeeb3181f29727d5eea11d841344d22accc"
    "0c1fee17e91899dce883bcf1dde6860d8b8954925bd592014865185ac7fd86b4"
    "04189baaea684a857d98ed4b3ea0c2a7f8cdf3d86825"
)

DEVICE_POOL = [
    ("Asus ASUS_AI2501_B", "Android OS 12 / API-31 (SP1A.210812.016.C2)", "Adreno (TM) 640", "OpenGL ES 3.2"),
    ("Redmi Note 12 Pro", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 618", "OpenGL ES 3.2"),
    ("Samsung SM-M135F", "Android OS 13 / API-33 (TP1A.220624.014)", "Mali-G68", "OpenGL ES 3.2"),
    ("Realme RMX3630", "Android OS 12 / API-31 (SP1A.210812.016)", "Adreno (TM) 610", "OpenGL ES 3.2"),
    ("Vivo V2149", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 642L", "OpenGL ES 3.2"),
    ("OnePlus CPH2411", "Android OS 13 / API-33 (TP1A.220624.014)", "Adreno (TM) 730", "OpenGL ES 3.2"),
    ("Poco M4 Pro 5G", "Android OS 12 / API-31 (SP1A.210812.016)", "Mali-G57 MC2", "OpenGL ES 3.2"),
    ("Xiaomi Redmi Note 7", "Android OS 10 / API-29 (QKQ1.190910.002)", "Adreno (TM) 512", "OpenGL ES 3.2"),
    ("Infinix X6816", "Android OS 12 / API-31 (SP1A.210812.016)", "Mali-G57 MC2", "OpenGL ES 3.2"),
    ("Tecno KJ6", "Android OS 13 / API-33 (TP1A.220624.014)", "Mali-G52 MC2", "OpenGL ES 3.2"),
]

COOKIE_POOL = [
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7JixXpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv",
    "datadome=oYpIhVco_RFvLHe_T9KFd5wuY0gcQuNfrlt4rHJY5QOkwv4TGt8gPMK32MbHuBdzJyfXnXlfzNZT_2tHr2kys8AMYT2~T71QP1S78_7Pdx4JLOXdSrflPT6cOX2vsyJh",
    "datadome=xJ8LmPnQvRtYbKc2dWfGhS4eZa9iUjM3oXpN6qT1vR7yL5kC8mB0nD4fH2gE6aJ",
    "datadome=zK9pQvRtYbKc2dWfGhS4eZa9iUjM3oXpN6qT1vR7yL5kC8mB0nD4fH2gE6aJmN8",
]

def region_group(region):
    reg = str(region or "").upper()
    if reg in ("IND","IN"): return "IND"
    if reg in AMERICA_REGIONS: return "AMERICA"
    return "OTHERS"

def _region_login_bases(region):
    grp = region_group(region)
    if grp == "IND":
        return ["https://loginbp.freefireind.in", "https://clientbp.freefireind.in", "https://loginbp.ppmainecoonghj.com"]
    return ["https://loginbp.ppmainecoonghj.com"]

def _region_client_bases(region):
    grp = region_group(region)
    if grp == "IND":
        return ["https://clientbp.freefireind.in", "https://clientbp.ppmainecoonghj.com"]
    if grp == "AMERICA":
        return ["https://client.us.freefiremobile.com"]
    return ["https://clientbp.ppmainecoonghj.com"]

def region_server(region): return _region_login_bases(region)[0]
def region_client(region): return _region_client_bases(region)[0]

def region_ip(region):
    reg = str(region or "IND").upper()
    cidrs = REGION_IP.get(reg) or REGION_IP["IND"]
    try:
        net = ipaddress.ip_network(random.choice(cidrs), strict=False)
        total = 2 ** (32 - net.prefixlen)
        if total <= 2: return str(net.network_address)
        return str(net.network_address + random.randint(1, total - 2))
    except Exception:
        return "27.59.76.116"

def apply_ip(h, ip):
    if not ip or not SPOOF_IP_HEADERS: return h
    h["X-Forwarded-For"] = ip; h["X-Real-IP"] = ip; h["Client-IP"] = ip
    return h

def _clean_base_url(url):
    base = str(url or "").strip().rstrip("/")
    for suffix in ("/MajorLogin","/GetLoginData","/ChooseNewbieChoice","/MajorRegister","/ChooseRegion"):
        if base.endswith(suffix): base = base[:-len(suffix)]; break
    if base and "://" not in base: base = f"https://{base}"
    return base

PROXIES = [None]
PROXY_LOCK = threading.Lock()
PROXY_FAILS = {}

def load_proxies():
    global PROXIES
    try:
        with PROXY_LOCK: PROXY_FAILS.clear()
    except Exception:
        pass
    if not os.path.exists(PROXY_FILE):
        PROXIES = [None]; console.print(f"[{AMB}]No proxies.txt — direct mode (1 IP)[/]"); return
    raw = []
    try:
        with open(PROXY_FILE, "r", encoding="utf-8") as f:
            raw = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    except Exception: raw = []
    if not raw:
        PROXIES = [None]; console.print(f"[{AMB}]Empty proxies.txt — direct mode[/]"); return
    normalized = [("http://"+p if "://" not in p else p) for p in raw]
    PROXIES = normalized if normalized else [None]
    console.print(f"[{PRI}]Loaded {len(PROXIES)} proxies (trusted)[/]")

def get_proxy():
    with PROXY_LOCK:
        if not PROXIES or PROXIES == [None]: return None
        pool = [p for p in PROXIES if PROXY_FAILS.get(p, 0) < 5]
        if not pool: PROXY_FAILS.clear(); pool = PROXIES
        return random.choice(pool)

def mark_proxy_fail(p, hard=False):
    if p is None: return
    with PROXY_LOCK:
        PROXY_FAILS[p] = 5 if hard else (PROXY_FAILS.get(p, 0) + 1)

def proxy_dict(p):
    return {"http": p, "https": p} if p else None

# v5.6 — adaptive pacer: even spacing (no bursts) + AIMD rate control.
# 429 = "thoda ruko" (cooldown), rate neeche; success = rate dheere upar.
# Purana exponential 30s pause + 0.15/s floor hamesha ke liye slow kar deta tha.
_REG_GATE_LOCK = threading.Lock()
_REG_RATE = 1.2
_REG_RATE_MIN = 0.40
_REG_RATE_MAX = 12.0
_REG_NEXT_SLOT = 0.0
_REG_OK_STREAK = 0
_REG_429_STREAK = 0
_REG_LAST_429_AT = 0.0
_REG_LAST_OK_AT = 0.0
_REG_COOLDOWN_UNTIL = 0.0
_REG_429_LOCK = threading.Lock()
_REG_LAST_SUCCESS = time.time()
_REG_503_LAST_AT = 0.0


def _register_503_pause(seconds=1.4):
    """503 wave = thoda ruk jao (fail nahi). Ek wave me ek hi pause."""
    global _REG_COOLDOWN_UNTIL, _REG_503_LAST_AT
    now = time.time()
    if now - _REG_503_LAST_AT < 2.0:
        return
    _REG_503_LAST_AT = now
    _REG_COOLDOWN_UNTIL = max(_REG_COOLDOWN_UNTIL, now + float(seconds) + random.uniform(0.0, 0.4))

def reg_rate():
    try: return round(float(_REG_RATE), 2)
    except Exception: return 0.0

def _register_gate():
    global _REG_NEXT_SLOT
    while True:
        try:
            if STATE["stop"].is_set(): return
        except Exception:
            pass
        with _REG_GATE_LOCK:
            now = time.time()
            if _REG_COOLDOWN_UNTIL > now:
                wait = _REG_COOLDOWN_UNTIL - now
            else:
                slot = max(now, _REG_NEXT_SLOT)
                gap = 1.0 / max(0.05, _REG_RATE)
                _REG_NEXT_SLOT = slot + gap * random.uniform(0.92, 1.14)
                wait = slot - now
                if wait <= 0.01:
                    return
        end = time.time() + wait
        while True:
            time.sleep(min(0.25, max(0.01, end - time.time())))
            try:
                if STATE["stop"].is_set(): return
            except Exception:
                pass
            if _REG_COOLDOWN_UNTIL > time.time():
                break  # cooldown extend hua -> dobara check
            if time.time() >= end - 0.01:
                return

def _register_429_hit(kind="429", retry_after=None):
    global _REG_COOLDOWN_UNTIL, _REG_429_STREAK, _REG_RATE, _REG_OK_STREAK, _REG_LAST_429_AT, _REG_NEXT_SLOT
    with _REG_429_LOCK:
        now = time.time()
        # ek hi wave me aane wale dher saare 429 = ek event (16 workers ek saath -> 1 hit)
        if now - _REG_LAST_429_AT > 2.5:
            _REG_429_STREAK = min(_REG_429_STREAK + 1, 6)
        _REG_LAST_429_AT = now
        _REG_OK_STREAK = 0
        n = max(1, _REG_429_STREAK)
        if str(kind) == "403":
            pause = min(2.0 * (1.5 ** (n - 1)), 7.0) + random.uniform(0.3, 1.0)
            _REG_RATE = max(_REG_RATE_MIN, _REG_RATE * 0.85)
        else:
            pause = min(0.9 * (1.65 ** (n - 1)), 8.0) + random.uniform(0.25, 0.9)
            _REG_RATE = max(_REG_RATE_MIN, _REG_RATE * 0.62)
        if retry_after:
            try:
                ra = float(str(retry_after).strip())
                if 0 < ra <= 25: pause = max(pause, ra)
            except Exception:
                pass
        _REG_COOLDOWN_UNTIL = max(_REG_COOLDOWN_UNTIL, now + pause)
        _REG_NEXT_SLOT = 0.0

def _register_429_clear():
    global _REG_429_STREAK, _REG_RATE, _REG_OK_STREAK, _REG_LAST_OK_AT
    with _REG_429_LOCK:
        now = time.time()
        _REG_LAST_OK_AT = now
        _REG_OK_STREAK += 1
        if _REG_429_STREAK and (now - _REG_LAST_429_AT) > 9.0:
            _REG_429_STREAK = 0
        if _REG_OK_STREAK >= 4:
            _REG_OK_STREAK = 0
            calm = (_REG_429_STREAK == 0) or ((now - _REG_LAST_429_AT) > 4.0)
            if calm:
                if _REG_RATE < 1.4:
                    _REG_RATE = min(_REG_RATE_MAX, _REG_RATE * 1.25)   # slow start
                else:
                    _REG_RATE = min(_REG_RATE_MAX, _REG_RATE + 0.22)   # additive
                if _REG_429_STREAK > 0:
                    _REG_429_STREAK -= 1

NET_LOCK = threading.Lock()
WORKING_OAUTH = None
BIO_QUEUE = queue.Queue()
HOST_SEM = {}
HOST_COOLDOWN = {}
COOLDOWN_BASE = 0.8
COOLDOWN_MAX = 6.0
_PROFILE_LOCK = threading.Lock()
_WORKING_LOGIN_PROFILE = {}

def _sem_for(host_key):
    with NET_LOCK:
        if host_key not in HOST_SEM:
            cap = 8 if "connect" in host_key else (8 if "loginbp" in host_key else 12)
            HOST_SEM[host_key] = threading.Semaphore(cap)
        return HOST_SEM[host_key]

def _wait_host(host_key):
    now = time.time(); cd = HOST_COOLDOWN.get(host_key, 0.0) - now
    if cd > 0: time.sleep(min(cd, 0.05) + random.uniform(0.001, 0.01))

def _mark_cooldown(host_key, mult=1.0):
    wait = min(COOLDOWN_MAX, COOLDOWN_BASE * mult) + random.uniform(0.0, 0.4)
    now = time.time()
    with NET_LOCK: HOST_COOLDOWN[host_key] = max(HOST_COOLDOWN.get(host_key, 0.0), now + wait)

STATE = {
    "ok":0, "retries":0, "total":0, "region":"BD", "active":0, "speed":0.0,
    "logs":[], "lock": threading.Lock(), "stop": threading.Event(),
    "accounts":[], "cache":{}, "worker_count": 6, "start_time": time.time(),
    "proxy_used": 0, "bio_ok": 0, "last_progress": time.time(),
}

def enc(plain, key=None, iv=None):
    return AES.new(key or AES_KEY, AES.MODE_CBC, iv or AES_IV).encrypt(pad(plain, 16))

def _aes_decrypt(d, key=None, iv=None):
    if not d or len(d) % 16 != 0: return d
    try:
        raw = AES.new(key or AES_KEY, AES.MODE_CBC, iv or AES_IV).decrypt(d)
        try: return unpad(raw, AES.block_size)
        except ValueError: return raw
    except Exception: return d

def ev(n):
    if n < 0: n &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)

def build_proto(fields):
    parts = []
    for fn in sorted(int(k) for k in fields.keys()):
        v = fields[fn] if fn in fields else fields.get(str(fn))
        if v is None: continue
        if isinstance(v, dict) and not v: continue
        if isinstance(v, bool): parts.append(ev((fn << 3) | 0) + ev(int(v)))
        elif isinstance(v, int): parts.append(ev((fn << 3) | 0) + ev(v))
        elif isinstance(v, (str, bytes)):
            e = v.encode() if isinstance(v, str) else v
            parts.append(ev((fn << 3) | 2) + ev(len(e)) + e)
        elif isinstance(v, dict):
            sub = build_proto(v)
            parts.append(ev((fn << 3) | 2) + ev(len(sub)) + sub)
    return b''.join(parts)

def read_varint(buf, pos):
    res = 0; shift = 0
    while pos < len(buf):
        b = buf[pos]; pos += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): return res, pos
        shift += 7
    raise ValueError("eof")

def parse_proto(buf):
    fields = {}; pos = 0
    while pos < len(buf):
        key, pos = read_varint(buf, pos)
        fnum = key >> 3; wire = key & 7
        if wire == 0:
            val, pos = read_varint(buf, pos)
            fields.setdefault(fnum, []).append(("varint", val))
        elif wire == 2:
            ln, pos = read_varint(buf, pos)
            fields.setdefault(fnum, []).append(("bytes", buf[pos:pos+ln])); pos += ln
        elif wire == 5: pos += 4
        elif wire == 1: pos += 8
        else: break
    return fields

def _parse_proto_try(raw):
    if not raw: return None
    out = {}; pos = 0; seen = 0
    try:
        while pos < len(raw):
            tag, pos = read_varint(raw, pos)
            if tag == 0: return None
            fn, wt = tag >> 3, tag & 7
            if fn == 0 or fn > 536870911: return None
            if wt == 0:
                v, pos = read_varint(raw, pos); out[fn] = v
            elif wt == 2:
                ln, pos = read_varint(raw, pos)
                if pos + ln > len(raw): return None
                val = raw[pos:pos+ln]; pos += ln
                nested = _parse_proto_try(val)
                if nested: out[fn] = nested
                else:
                    try: out[fn] = val.decode("utf-8")
                    except Exception: out[fn] = val.hex()
            elif wt == 5:
                if pos + 4 > len(raw): return None
                out[fn] = raw[pos:pos+4].hex(); pos += 4
            elif wt == 1:
                if pos + 8 > len(raw): return None
                out[fn] = raw[pos:pos+8].hex(); pos += 8
            else: return None
            seen += 1
        return out if seen else None
    except Exception: return None

def decode_response_proto(raw):
    if not raw: return None
    for off in (0, 64, 65, 48, 32, 16, 8, 4):
        if off >= len(raw): continue
        cand = _parse_proto_try(raw[off:])
        if cand: return cand
    for k, v in ((AES_KEY, AES_IV), (DEFAULT_AES_KEY, DEFAULT_AES_IV)):
        dec = _aes_decrypt(raw, k, v)
        if dec != raw:
            for off in (0, 64, 48, 32):
                if off >= len(dec): continue
                cand = _parse_proto_try(dec[off:])
                if cand: return cand
    return None

def bytes_to_str(b):
    try:
        s = b.decode("utf-8")
        if s and "\x00" not in s and sum(1 for c in s if c.isprintable()) / len(s) > 0.9: return s
    except Exception: pass
    return None

def find_proto(raw, require_token=False):
    for off in range(min(200, len(raw))):
        try: fields = parse_proto(raw[off:])
        except Exception: continue
        if require_token:
            if not any(wt == "bytes" and bytes_to_str(v) and bytes_to_str(v).startswith("eyJ")
                       for entries in fields.values() for wt, v in entries): continue
        return off, fields
    return None, None

def xor_open_id(oid):
    b = oid.encode()
    return bytes(c ^ XOR_KEY[i % len(XOR_KEY)] for i, c in enumerate(b))

def _sign_body(s):
    return hmac.new(CLIENT_SECRET.encode(), s.encode(), hashlib.sha256).hexdigest()

def _lang_for(region): return REGION_LANG.get(str(region or "BD").upper(), "en")

def generate_64hex_password():
    return "".join(random.choice("0123456789ABCDEF") for _ in range(64))

_NAME_LOCK = threading.Lock()
_NAME_COUNTER = 0
_NAME_READY = False
_NAME_MIX = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjkmnpqrstuvwxyz23456789"


def _scan_name_counter_locked():
    """Start after the biggest NEXVO<n> already saved on this phone."""
    global _NAME_COUNTER
    mx = 0
    names = []
    try:
        data = load(ACCOUNTS_FILE, [])
        if isinstance(data, list):
            for it in data:
                if isinstance(it, dict):
                    names.append(str(it.get("nickname") or ""))
                    names.append(str(it.get("ingame_name") or ""))
                    names.append(str(it.get("name") or ""))
    except Exception:
        pass
    for nm in names:
        m = re.match(r"^NEXVO(\d+)$", nm.strip().upper())
        if m:
            try:
                mx = max(mx, int(m.group(1)))
            except Exception:
                pass
    if mx <= 0:
        # fresh install: NEXVO1/2/3 sab log use karte hain -> global collision.
        # random 4-digit se start karo, phir sequential NEXVO<n> chalta rahe.
        mx = random.randint(1000, 8999)
    if mx > _NAME_COUNTER:
        _NAME_COUNTER = mx


def _next_nexvo_name(prefix="NEXVO"):
    global _NAME_COUNTER, _NAME_READY
    stem = re.sub(r"[^A-Za-z0-9]", "", (prefix or "NEXVO")).upper()[:5] or "NEXVO"
    with _NAME_LOCK:
        if not _NAME_READY:
            _scan_name_counter_locked()
            _NAME_READY = True
        _NAME_COUNTER += 1
    # v5.7: chhote mix-case naam — NexvoFCF / Nexvo87g / nexvo5ghs.
    # (NEXVO + 6 char = 11 char naam game ke naam-limit me fit nahi hota tha -> MR-no-id)
    heads = ("Nexvo", "Nexvo", "Nexvo", "nexvo", "nexvo", "NEXVO")
    head = random.choice(heads)
    suffix = "".join(random.choice(_NAME_MIX) for _ in range(random.choice((3, 3, 4))))
    out = (head + suffix)[:9]
    # kabhi kabhi all-digit suffix (Nexvo872) — aur variety
    if random.random() < 0.30:
        out = head + "".join(random.choice("0123456789") for _ in range(3))
    return out[:9]


def generate_random_name(prefix="NEXVO"):
    return _next_nexvo_name(prefix)


def generate_password(prefix=""):
    return generate_64hex_password()

def new_session(proxy=None):
    s = requests.Session(); s.trust_env = False; s.verify = False
    if proxy: s.proxies = proxy_dict(proxy)
    return s

_last_ra = [None]

def oauth_post(s, path, headers, data, proxy=None):
    global WORKING_OAUTH
    _last_ra[0] = None
    with NET_LOCK: hosts = [WORKING_OAUTH] if WORKING_OAUTH else OAUTH_HOSTS
    candidates = hosts + [x for x in OAUTH_HOSTS if x not in hosts]
    last_r = None
    last_exc = ""
    _r429 = 0
    for base in candidates:
        b = base.rstrip("/")
        host_key = b.replace("https://", "").replace("http://", "").split("/")[0]
        _wait_host(host_key); sem = _sem_for(host_key)
        with sem:
            h = dict(headers)
            h["Host"] = host_key
            h["User-Agent"] = h.get("User-Agent", "") + f" {random.randint(1000,9999)}"
            try:
                r = s.post(b + path, headers=h, data=data, timeout=(2.5, 4.0), verify=False)
                if r.status_code == 200:
                    with NET_LOCK: WORKING_OAUTH = base
                    return r
                if r.status_code in (429, 403):
                    last_r = r; _mark_cooldown(host_key, mult=1.0)
                    try:
                        if r.status_code == 429 and r.headers.get("Retry-After"):
                            _last_ra[0] = r.headers.get("Retry-After")
                    except Exception: pass
                    _r429 += 1
                    if _r429 >= 3: break
                    continue
                if r.status_code >= 500:
                    last_r = r; _mark_cooldown(host_key, mult=0.5); continue
            except Exception as _e:
                last_exc = "%s:%s" % (type(_e).__name__, str(_e)[:60])
                continue
    if last_r is not None: return last_r
    raise RuntimeError("OAuth timeout" + (" [" + last_exc + "]" if last_exc else ""))

def register_and_grant(s, region, name, password, proxy=None):
    global _REG_LAST_SUCCESS
    reg = str(region or "BD").upper()
    ip_reg = LOGIN_REGION_OVERRIDES.get(reg, reg)
    lang = _lang_for(ip_reg); client_ip = region_ip(ip_reg)
    _register_gate()
    dev_model, dev_os, _, _ = random.choice(DEVICE_POOL)
    reg_payload = json.dumps({"app_id": 100067, "client_type": 2, "password": password, "source": 2}, separators=(",", ":"))
    h = {
        "Connection": "Keep-Alive", "Accept": "application/json",
        "Accept-Encoding": "gzip", "Content-Type": "application/json; charset=utf-8",
        "User-Agent": f"GarenaMSDK/4.0.44({dev_model} ;{dev_os};{lang};{ip_reg};app {APP_VERSION} {CLIENT_VERSION_CODE};)",
        "Cookie": random.choice(COOKIE_POOL),
        "Authorization": f"Signature {_sign_body(reg_payload)}",
    }
    apply_ip(h, client_ip)
    r = oauth_post(s, "/api/v2/oauth/guest:register", h, reg_payload, proxy=proxy)
    if r.status_code == 429: _register_429_hit(retry_after=(_last_ra[0] or r.headers.get("Retry-After"))); raise RuntimeError("429-reg")
    if r.status_code == 403: _register_429_hit(kind="403"); raise RuntimeError("reg-403")
    if r.status_code != 200: raise RuntimeError(f"reg-{r.status_code}")
    j = r.json()
    if j.get("code") != 0:
        if "429" in str(j) or "rate" in str(j).lower(): _register_429_hit()
        raise RuntimeError(f"reg-code-{j.get('code')}")
    _register_429_clear(); _REG_LAST_SUCCESS = time.time()
    uid = str(j["data"]["uid"])

    hx = "0123456789abcdef"
    device_id = ("02-" + "".join(random.choice(hx) for _ in range(8)) + "-" +
                 "".join(random.choice(hx) for _ in range(4)) + "-" +
                 "".join(random.choice(hx) for _ in range(4)) + "-" +
                 "".join(random.choice(hx) for _ in range(4)) + "-" +
                 "".join(random.choice(hx) for _ in range(12)))
    tok_payload = json.dumps({
        "client_id": 100067, "client_secret": CLIENT_SECRET, "client_type": 2,
        "device_id": device_id, "password": password, "response_type": "token", "uid": int(uid)
    }, separators=(",", ":"))
    th = dict(h)
    th["Authorization"] = f"Signature {_sign_body(tok_payload)}"
    th["Cookie"] = random.choice(COOKIE_POOL)
    apply_ip(th, region_ip(ip_reg))
    r = oauth_post(s, "/api/v2/oauth/guest/token:grant", th, tok_payload, proxy=proxy)
    if r.status_code == 429: _register_429_hit(retry_after=(_last_ra[0] or r.headers.get("Retry-After"))); raise RuntimeError("429-tok")
    if r.status_code == 403: _register_429_hit(kind="403"); raise RuntimeError("tok-403")
    if r.status_code != 200: raise RuntimeError(f"tok-{r.status_code}")
    j = r.json()
    if j.get("code") != 0: raise RuntimeError(f"tok-code-{j.get('code')}")
    at = j["data"]["access_token"]; oid = j["data"]["open_id"]
    return uid, device_id, at, oid, client_ip, ip_reg

def major_register(s, region, acc, proxy=None):
    reg = str(region or "BD").upper()
    ip_reg = LOGIN_REGION_OVERRIDES.get(reg, reg)
    lang = _lang_for(ip_reg); client_ip = acc.get("client_ip") or region_ip(ip_reg)
    bases = []
    for b in _region_login_bases(ip_reg):
        if b.rstrip("/") not in bases: bases.append(b.rstrip("/"))
    proto = build_proto({
        1: acc["name"], 2: acc["access_token"], 3: acc["open_id"], 4: acc["device_id"],
        5: 102000007, 6: 4, 7: 1, 9: "guest", 13: 1, 14: xor_open_id(acc["open_id"]),
        15: lang, 16: 1, 22: FIELD_22,
    })
    enc_proto = enc(proto)
    last_err = "MR-failed"
    for mbase in bases:
        host_key = mbase.split("//",1)[-1].split("/",1)[0]
        mh = {
            "User-Agent": UNITY_UA, "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
            "Host": host_key, "X-GA-SV": str(int(time.time())),
            "Authorization": f"Bearer {acc['access_token']}", "X-GA": "v1 1",
            "ReleaseVersion": RELEASE_TAG, "Content-Type": "application/octet-stream",
            "X-Unity-Version": UNITY_VERSION,
        }
        apply_ip(mh, client_ip)
        _wait_host(host_key); sem = _sem_for(host_key)
        with sem:
            try: r = s.post(f"{mbase}/MajorRegister", headers=mh, data=enc_proto, timeout=(2.5,4.5), verify=False)
            except Exception as e:
                last_err = f"MR-err[{host_key}]:{str(e)[:60]}"; continue
        if r.status_code == 429:
            _mark_cooldown(host_key, mult=1.0); last_err = f"429-MR[{host_key}]"; continue
        if r.status_code >= 500:
            _mark_cooldown(host_key, mult=0.6); last_err = f"MR-{r.status_code}[{host_key}]"; continue
        if r.status_code != 200:
            last_err = f"MR-{r.status_code}[{host_key}]"; continue
        dec = decode_response_proto(r.content) or {}
        acc_id = None; assigned = acc["name"]
        if isinstance(dec, dict):
            if dec.get(3) and str(dec.get(3)).isdigit(): acc_id = str(dec[3])
            if isinstance(dec.get(9), str) and dec.get(9): assigned = dec[9]
        if not acc_id:
            last_err = f"MR-no-id[{host_key}]"; continue
        acc["account_id"] = acc_id; acc["name"] = assigned; acc["mbase"] = mbase
        return acc
    raise RuntimeError(last_err)

def _post_choose_region(s, jwt, alias, client_ip, base):
    cbase = base.rstrip("/")
    host_key = cbase.split("//",1)[-1].split("/",1)[0]
    body = enc(build_proto({1: alias}))
    h = {
        "Host": host_key, "User-Agent": UNITY_UA, "Connection": "Keep-Alive",
        "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Bearer {jwt}", "X-Unity-Version": UNITY_VERSION,
        "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "ReleaseVersion": RELEASE_TAG,
    }
    apply_ip(h, client_ip)
    try:
        r = s.post(f"{cbase}/ChooseRegion", data=body, headers=h, timeout=(1.8,3.0), verify=False)
        return r.status_code == 200
    except Exception: return False

def _region_aliases(reg):
    reg = str(reg or "").upper()
    if reg in ("IND","IN"): return ["IND","IN"]
    m = LOGIN_REGION_OVERRIDES.get(reg, reg)
    out = []
    for x in (_CHOOSE_ALIASES.get(reg, reg), reg, _CHOOSE_ALIASES.get(m, m), m):
        if x and x not in out: out.append(x)
    return out

def choose_region(s, region, acc, proxy=None):
    reg = str(region or "BD").upper()
    aliases = _region_aliases(reg)
    client_ip = acc.get("client_ip") or region_ip(reg)
    bases = list(dict.fromkeys([acc["mbase"].rstrip("/")] + [b.rstrip("/") for b in _region_login_bases(reg)]))
    host_key = acc["mbase"].split("//",1)[-1].split("/",1)[0]
    _wait_host(host_key); sem = _sem_for(host_key)
    with sem:
        try:
            nc_body = enc(build_proto({1: int(acc["account_id"]), 2: 1, 3: 3}))
            h = {
                "Host": host_key, "User-Agent": UNITY_UA, "Accept": "*/*",
                "Content-Type": "application/x-www-form-urlencoded",
                "Authorization": f"Bearer {acc['access_token']}",
                "X-Unity-Version": UNITY_VERSION, "X-GA": "v1 1",
                "X-GA-SV": str(int(time.time())), "ReleaseVersion": RELEASE_TAG,
            }
            apply_ip(h, client_ip)
            s.post(f"{acc['mbase']}/ChooseNewbieChoice", headers=h, data=nc_body, timeout=(1.8,3.0), verify=False)
        except Exception: pass
    for b in bases:
        for alias in aliases:
            _post_choose_region(s, acc["access_token"], alias, client_ip, b)

def build_profile_payload(profile, acc, lang, region, client_ip, login_data=False):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    reg = str(region or "BD").upper()
    if profile == "max_profile":
        fields = {
            3: now, 4: "free fire", 5: 1, 7: "2.133.21",
            8: "Android OS 10 / API-29 (QP1A.190711.020/1617006012)",
            9: "Handheld", 10: "Vi India", 11: "WIFI", 12: 1600, 13: 720, 14: "320",
            15: "ARM64 FP ASIMD AES | 2301 | 8", 16: 2799,
            17: "PowerVR Rogue GE8320", 18: "OpenGL ES 3.2 build 1.11@5425693",
            19: f"Google|{uuid.uuid4()}", 20: client_ip or "27.59.76.116",
            21: lang or "en", 22: str(acc["open_id"]), 23: "4", 24: "Handheld",
            25: "realme RMX2189", 26: reg, 29: str(acc["access_token"]), 30: 1,
            41: "Vi India", 42: "WIFI", 57: "1ac4b80ecf0478a44203bf8fac6120f5",
            60: 19799, 61: 398, 62: 5056, 64: 630, 65: 19999, 66: 398, 67: 19799, 73: 1,
            74: "/data/app/com.dts.freefiremax-wM_nCGkPxQvCg13Ysj9JlQ==/lib/arm64", 76: 2,
            77: "38f4751a330688ab124c2c804cec90a5|/data/app/com.dts.freefiremax-wM_nCGkPxQvCg13Ysj9JlQ==/base.apk",
            78: 2, 79: 2, 81: "64", 83: "2019118527", 85: 3, 86: "OpenGLES3", 87: 3071, 88: 4,
            92: 26920, 93: "android_max",
            94: "KqsHT6NSaJMIoBpF19ueWylT2LLilQWlyDB5nQyQ2jsLu3lEd8JXKTxMx65YpoRiQkxpKiSBnUtmwpxCc5vDg6wfBGbnRWlykj7m2+kr9/ErkBD9",
            95: 111207, 96: '{"cur_rate":null,"support_etc2":true}', 97: 1,
            99: "0" if login_data else "4", 100: "4", 104: 13135, 105: 1,
            106: "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|b6756df94c9ff39b46f783f0998378a7",
            107: "1.ba9dc3de1bf701c3",
        }
        if login_data: fields[90] = "New Delhi"; fields[91] = "DL"
        return enc(build_proto(fields))
    if profile == "v3_th":
        fields = {
            3: now, 4: "free fire", 5: 1, 7: "1.132.21",
            8: "Android OS 10 / API-29 (QKQ1.190910.002/V12.5.3.0.QFGMIXM)",
            9: "Handheld", 10: "Banglalink", 11: "WIFI", 12: 1625, 13: 750, 14: "480",
            15: "ARM64 FP ASIMD AES | 2208 | 8", 16: 3736,
            17: "Adreno (TM) 512",
            18: "OpenGL ES 3.2 V@415.0 (GIT@389f9e1, I4b4012dc33, 1605186217) (Date:11/12/20)",
            19: acc["device_id"], 20: client_ip or "103.123.168.247", 21: "en", 22: str(acc["open_id"]),
            23: "4", 24: "Handheld", 25: "Xiaomi Redmi Note 7", 26: reg, 29: str(acc["access_token"]),
            30: 1, 41: "Banglalink", 42: "WIFI", 57: "7428b253defc164018c604a1ebbfebdf",
            60: 51013, 61: 5607, 62: 3471, 63: 10, 64: 5751, 65: 51013, 66: 5751, 67: 51013, 73: 2,
            74: "/data/app/com.dts.freefireth-nEgDZj5QvYYPnCotpnFl8A==/lib/arm64", 76: 1,
            77: "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-nEgDZj5QvYYPnCotpnFl8A==/base.apk",
            78: 3, 79: 2, 81: "64", 83: "2019121489", 86: "OpenGLES2", 87: 3071, 88: 4, 92: 8643,
            93: "android",
            94: "KqsHT0ON/tZL2/nZlhh0IpPba+i/fp/yRzmQMPDHXf3mvkLFBQrsme6WHtOLXga9MRCt7wXdiOEuyfWvj0kHjjpmth0=",
            95: 1111107, 96: '{"cur_rate":null,"support_etc2":false}', 97: 1, 98: 1,
            99: "0" if login_data else "4", 100: "4", 102: bytes.fromhex("165d4d15560a0f0537"),
            104: 2910, 105: 1,
            106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685",
            107: "1.d730388340c30660", 108: FIELD_108,
        }
        if login_data: fields[90] = "Oran"; fields[91] = "31"; fields[103] = 1
        return enc(build_proto(fields))
    if profile == "v2_th":
        fields = {
            3: now, 4: "free fire", 5: 1, 7: "1.135.2",
            8: "Android OS 9 / API-28 (PQ3A.190605.07291804/3793265)",
            9: "Handheld", 10: "Grameenphone", 11: "WIFI", 12: 1334, 13: 750, 14: "240",
            15: "x86-64 SSE3 SSE4.1 SSE4.2 AVX | 2865 | 6", 16: 3003,
            17: "Adreno (TM) 750", 18: "OpenGL ES 3.1 v1", 19: f"Google|{uuid.uuid4()}",
            20: client_ip or "127.0.0.1", 21: "en", 22: str(acc["open_id"]), 23: "4", 24: "Handheld",
            25: "Honor PGT-AN10", 26: reg, 29: str(acc["access_token"]), 30: 1, 41: "Grameenphone",
            42: "WIFI", 57: "7428b253defc164018c604a1ebbfebdf", 60: 52692, 61: 47931, 62: 2519,
            63: 726, 64: 24262, 65: 28234, 66: 50255, 67: 52692, 73: 2,
            74: "/data/app/com.dts.freefireth-VPWGe-4P0G_LGL5yj69Irw==/lib/arm64", 76: 1,
            77: "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-VPWGe-4P0G_LGL5yj69Irw==/base.apk",
            78: 3, 79: 2, 81: "64", 83: "2019121489", 85: 3, 86: "OpenGLES2", 87: 4095, 88: 4,
            92: 14785, 93: "android",
            94: "KqsHTxvCCrOkHI486SLJ8ykx7WNQBWhjELz2pcN2nc5mjG3DjK/bqKDt/GtxSvHwh9k2rre5VTnCP7gQoNJI3xwWxy4=",
            95: 1111107, 96: '{"cur_rate":[60,45,30],"support_etc2":false}', 97: 1, 98: 1,
            99: "0" if login_data else "4", 100: "4",
            102: b"D\x01B\x15\x02ZYT\x19P^A_UC_\x11<\n\x03[\\\f)]_\"X\x04Ya\b\x046",
            104: 9164, 105: 1,
            106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685",
            107: "1.ca0297f5195a4bdf", 108: FIELD_108,
        }
        if login_data: fields[90] = "Oran"; fields[91] = "31"; fields[103] = 1
        return enc(build_proto(fields))
    return None

def _parse_majorlogin_body(body):
    if not body or len(body) < 20: raise RuntimeError("MajorLogin empty body")
    token = None; parsed = None
    candidates = [_aes_decrypt(body, AES_KEY, AES_IV), _aes_decrypt(body, DEFAULT_AES_KEY, DEFAULT_AES_IV)]
    if len(body) > 64: candidates.append(body[64:])
    candidates.append(body)
    for off in (48, 32, 16, 8):
        if len(body) > off: candidates.append(body[off:])
    for buf in candidates:
        if not buf: continue
        p = _parse_proto_try(buf)
        if isinstance(p, dict):
            cand = p.get(8)
            if isinstance(cand, str) and cand.startswith("eyJ") and cand.count(".") == 2:
                token = cand; parsed = p; break
    if not token:
        m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", body)
        if not m: raise RuntimeError("MajorLogin: no JWT")
        token = m.group(0).decode("utf-8", errors="ignore")
    try:
        pb = token.split(".")[1]; pad_ = "=" * (4 - len(pb) % 4)
        dj = json.loads(base64.urlsafe_b64decode(pb + pad_))
    except Exception: raise RuntimeError("JWT decode failed")
    acc_id = dj.get("account_id") or dj.get("external_id") or dj.get("uid")
    if not acc_id: raise RuntimeError("MajorLogin: no account_id")
    lock = str(dj.get("lock_region") or dj.get("noti_region") or "")
    server_url = ""; server_time = int(time.time())
    if isinstance(parsed, dict):
        u = parsed.get(10)
        if isinstance(u, str) and u: server_url = u
        st = parsed.get(21)
        if st and str(st).isdigit(): server_time = int(st)
    return {"account_id": str(acc_id), "lock_region": lock, "jwt": token,
            "server_url": server_url, "server_time": server_time}

def _post_majorlogin(s, acc, lang, region, client_ip, proxy=None, preferred_mbase=None):
    reg = str(region or "BD").upper()
    login_reg = LOGIN_REGION_OVERRIDES.get(reg, reg)
    login_lang = _lang_for(login_reg) if login_reg != reg else lang
    grp = region_group(reg)
    with _PROFILE_LOCK: cached = _WORKING_LOGIN_PROFILE.get(grp)
    default_order = ["max_profile","v3_th","v2_th"] if grp == "IND" else ["v3_th","v2_th","max_profile"]
    order = ([cached] + [p for p in default_order if p != cached]) if cached in default_order else default_order
    servers = []
    for s_url in [preferred_mbase] + _region_login_bases(reg):
        if s_url and s_url.rstrip("/") not in servers: servers.append(s_url.rstrip("/"))
    last_err = "MajorLogin failed"
    for mbase in servers:
        host_key = mbase.split("//",1)[-1].split("/",1)[0]
        _wait_host(host_key); sem = _sem_for(host_key)
        with sem:
            for prof in order:
                body = build_profile_payload(prof, acc, login_lang, login_reg, client_ip, False)
                if not body: continue
                mh = {
                    "User-Agent": UNITY_UA, "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
                    "Host": host_key, "X-GA-SV": str(int(time.time())),
                    "Authorization": f"Bearer {acc['access_token']}", "X-GA": "v1 1",
                    "ReleaseVersion": RELEASE_TAG,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-Unity-Version": UNITY_VERSION,
                }
                apply_ip(mh, client_ip)
                try: r = s.post(f"{mbase}/MajorLogin", headers=mh, data=body, timeout=(2.5,4.5), verify=False)
                except Exception as e:
                    last_err = f"ML[{prof}@{host_key}] exc:{str(e)[:50]}"; continue
                if r.status_code == 200:
                    try:
                        info = _parse_majorlogin_body(r.content)
                        with _PROFILE_LOCK: _WORKING_LOGIN_PROFILE[grp] = prof
                        info["mbase"] = mbase; info["profile"] = prof
                        return info
                    except Exception as e:
                        last_err = f"ML[{prof}] parse:{str(e)[:30]}"; continue
                if r.status_code == 429:
                    _mark_cooldown(host_key, mult=1.0); last_err = f"ML-429[{prof}@{host_key}]"; continue
                if r.status_code >= 500: _mark_cooldown(host_key, mult=0.6)
                last_err = f"ML-{r.status_code}[{prof}@{host_key}]"
    raise RuntimeError(last_err)

def _post_choose_region_after_login(s, jwt, region, client_ip, mbase, proxy=None):
    reg = str(region or "BD").upper()
    aliases = _region_aliases(reg)
    bases = list(dict.fromkeys([mbase.rstrip("/")] + [b.rstrip("/") for b in _region_login_bases(reg)]))
    ok = False
    for b in bases:
        for alias in aliases:
            if _post_choose_region(s, jwt, alias, client_ip, b): ok = True
    return ok

def _post_getlogindata(jwt, acc, lang, region, profile, client_ip=None, server_url=None, proxy=None):
    reg = str(region or "BD").upper()
    login_reg = LOGIN_REGION_OVERRIDES.get(reg, reg)
    login_lang = _lang_for(login_reg) if login_reg != reg else lang
    bases = []
    for cand in ([_clean_base_url(server_url or "")] + [b.rstrip("/") for b in _region_client_bases(reg)]):
        if cand and cand not in bases: bases.append(cand)
    body = build_profile_payload(profile, acc, login_lang, login_reg,
                                 client_ip or region_ip(login_reg), login_data=True) \
        or build_profile_payload("v3_th", acc, login_lang, login_reg,
                                 client_ip or region_ip(login_reg), login_data=True)
    s = new_session(proxy); last_err = "GetLoginData failed"
    try:
        for cbase in bases:
            host_key = cbase.replace("https://", "").replace("http://", "").split("/")[0]
            _wait_host(host_key); sem = _sem_for(host_key)
            with sem:
                gh = {
                    "Host": host_key, "User-Agent": EQUIP_UA, "Accept": "*/*",
                    "Accept-Encoding": "deflate, gzip", "Authorization": f"Bearer {jwt}",
                    "X-GA": "v1 1", "X-GA-SV": str(int(time.time())),
                    "ReleaseVersion": RELEASE_TAG, "Content-Type": "application/octet-stream",
                    "X-Unity-Version": EQUIP_UNITY_VERSION,
                }
                apply_ip(gh, client_ip or region_ip(login_reg))
                try: r = s.post(f"{cbase}/GetLoginData", headers=gh, data=body, timeout=(2.5,4.5), verify=False)
                except Exception as e: last_err = f"GLD[{host_key}] exc:{str(e)[:40]}"; continue
                if r.status_code == 200 and len(r.content) >= 20:
                    dec = decode_response_proto(r.content) or {}
                    return {"ok": True, "base_used": cbase, "size": len(r.content),
                            "account_id": str(dec.get(1)) if dec.get(1) else None,
                            "nickname": str(dec.get(4)) if dec.get(4) else None,
                            "level": int(dec.get(6)) if str(dec.get(6,"")).isdigit() else 2,
                            "exp": int(dec.get(7)) if str(dec.get(7,"")).isdigit() else 48}
                last_err = f"GLD[{host_key}] HTTP {r.status_code}"
        raise RuntimeError(last_err)
    finally:
        try: s.close()
        except: pass

class GarenaClient:
    def __init__(self, client_ip=None, proxy=None):
        self.session = new_session(proxy); self.client_ip = client_ip
    def _candidate_bases(self, server_url, region="BD"):
        bases = []
        for cand in ([_clean_base_url(server_url or "")] + [b.rstrip("/") for b in _region_client_bases(region)]):
            if cand and cand not in bases: bases.append(cand)
        return bases
    def client_call(self, endpoint, payload, jwt, server_url):
        base = _clean_base_url(server_url)
        if not base: return 0, b""
        path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
        url = f"{base}{path}"
        host = base.replace("https://", "").replace("http://", "").split("/")[0]
        h = {"Host": host, "User-Agent": EQUIP_UA, "Accept": "*/*",
             "Accept-Encoding": "deflate, gzip", "Authorization": f"Bearer {jwt}",
             "X-GA": "v1 1", "X-GA-SV": str(int(time.time())), "ReleaseVersion": RELEASE_TAG,
             "Content-Type": "application/x-www-form-urlencoded",
             "X-Unity-Version": EQUIP_UNITY_VERSION}
        apply_ip(h, self.client_ip)
        try:
            r = self.session.post(url, headers=h, data=payload, verify=False, timeout=(2.5,4.5))
            return r.status_code, r.content
        except Exception: return 0, b""
    def post_endpoint(self, endpoint, fields, jwt, server_url, region="BD", retries=2):
        if not jwt: return False, None, 0, b""
        path = endpoint if endpoint.startswith("/") else f"/{endpoint}"
        body = enc(build_proto(fields)); last_status = 0; last_raw = b""
        for base in self._candidate_bases(server_url, region):
            for attempt in range(1, retries + 1):
                st, raw = self.client_call(path, body, jwt, base)
                last_status, last_raw = st, raw
                if st == 200: return True, decode_response_proto(raw), st, raw
                if attempt < retries: time.sleep(0.08 * attempt)
        return False, None, last_status, last_raw
    def change_bio(self, jwt, server_url, region="BD", bio_text=None):
        target = bio_text if bio_text is not None else BIO_TEXT
        attempts = [target, "KAIYO X GEN", "KAIYO", "Free Fire"]
        for text in attempts:
            fields = {5: "", 6: "", 8: str(text), 9: 1, 11: "", 12: "", 16: ""}
            ok, _d, _s, _r = self.post_endpoint("/UpdateSocialBasicInfo", fields, jwt, server_url, region=region)
            if ok: return True, str(text)
        return False, ""

def bio_worker_loop():
    while not STATE["stop"].is_set():
        try: client_url, jwt, bio, proxy, region = BIO_QUEUE.get(timeout=0.5)
        except queue.Empty: continue
        try:
            gc = GarenaClient(proxy=proxy)
            try:
                ok, _txt = gc.change_bio(jwt, client_url, region=region, bio_text=bio)
                if ok:
                    with STATE["lock"]: STATE["bio_ok"] += 1
            finally:
                try: gc.session.close()
                except: pass
        except Exception: pass
        finally: BIO_QUEUE.task_done()

def _region_family(reg):
    reg = str(reg or "").upper()
    m = LOGIN_REGION_OVERRIDES.get(reg, reg)
    fam = {reg, m}
    for _k, _v in LOGIN_REGION_OVERRIDES.items():
        if _v in fam: fam.add(_k)
    for _k, _v in _CHOOSE_ALIASES.items():
        if _v in fam: fam.add(_k)
    if "IND" in fam or "IN" in fam:
        fam |= {"IND", "IN"}
    return {str(x).upper() for x in fam if x}

def _lock_ok(lock, reg):
    if not lock: return False
    return str(lock).upper() in _region_family(reg)

def generate_one(region, proxy=None, prefix="NEXVO"):
    reg = str(region or "BD").upper()
    lang = _lang_for(reg)
    s = new_session(proxy)
    try:
        name = generate_random_name(prefix)
        password = generate_64hex_password()
        uid, device_id, at, oid, client_ip, ip_reg = register_and_grant(s, reg, name, password, proxy=proxy)
        acc = {"uid": uid, "password": password, "access_token": at, "open_id": oid,
               "device_id": device_id, "name": name, "region": reg, "client_ip": client_ip}
        # Name collision -> MajorRegister 200 but no account id ("MR-no-id").
        # Retry with fresh NEXVO name on the same guest uid (few tries).
        _mr_err = None
        for _mr_i in range(40):
            try:
                acc = major_register(s, reg, acc, proxy=proxy)
                _mr_err = None
                break
            except Exception as _e:
                _mr_err = _e
                if "MR-no-id" in str(_e):
                    acc["name"] = generate_random_name(prefix)
                    continue
                raise
        if _mr_err is not None:
            raise _mr_err
        choose_region(s, reg, acc, proxy=proxy)
        ml_info = _post_majorlogin(s, acc, lang, reg, client_ip, proxy=proxy, preferred_mbase=acc["mbase"])
        acc["account_id"] = ml_info["account_id"] or acc["account_id"]
        acc["token"] = ml_info["jwt"]
        acc["lock_region"] = ml_info["lock_region"] or reg
        acc["mbase"] = ml_info["mbase"]
        acc["profile_used"] = ml_info["profile"]
        acc["server_url"] = ml_info.get("server_url") or region_client(reg)
        if not _lock_ok(acc.get("lock_region"), reg):
            try:
                if _post_choose_region_after_login(s, acc["token"], reg, client_ip, acc["mbase"], proxy=proxy):
                    ml_info2 = _post_majorlogin(s, acc, lang, reg, client_ip, proxy=proxy, preferred_mbase=acc["mbase"])
                    acc["account_id"] = ml_info2["account_id"] or acc["account_id"]
                    acc["token"] = ml_info2["jwt"]
                    acc["lock_region"] = ml_info2["lock_region"] or acc["lock_region"]
            except Exception: pass
        try:
            ld = _post_getlogindata(acc["token"], acc, lang, reg, acc["profile_used"],
                                    client_ip=client_ip, server_url=acc.get("server_url"), proxy=proxy)
            if ld.get("base_used"): acc["server_url"] = ld["base_used"]
            if ld.get("account_id"): acc["account_id"] = ld["account_id"]
            if ld.get("nickname"): acc["name"] = ld["nickname"]
            acc["level"] = ld.get("level", 2); acc["exp"] = ld.get("exp", 48)
        except Exception:
            acc["level"] = 2; acc["exp"] = 48
        acc["release_version"] = RELEASE_TAG
        acc["client_version"] = CLIENT_VERSION
        acc["bio"] = BIO_TEXT
        acc["cached_at"] = int(datetime.now().timestamp())
        acc["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return acc
    finally:
        try: s.close()
        except: pass

def load(p, d):
    if not os.path.exists(p): return d
    try: return json.load(open(p, "r", encoding="utf-8"))
    except: return d

def save(p, d):
    t = p + ".tmp"; json.dump(d, open(t, "w", encoding="utf-8"), indent=2, ensure_ascii=False); os.replace(t, p)


# ══════════════════════════════════════════════════════════════════════
#  APP RUNNER — ui_server.py imports this module
# ══════════════════════════════════════════════════════════════════════
ALL_REGION_ORDER = ["IND", "BD", "ID", "SG", "PK", "ME", "VN", "TH", "BR", "SAC"]

RUN_STATE = {
    "running": False,
    "requested": 0,
    "done": 0,
    "failed": 0,
    "attempts": 0,
    "error": "",
    "last_error": "",
    "started_at": 0.0,
    "finished_at": 0.0,
    "region": "IND",
    "stop_requested": False,
    "stopped": False,
}


def request_stop():
    if not RUN_STATE.get("running"):
        return False
    RUN_STATE["stop_requested"] = True
    try:
        STATE["stop"].set()
    except Exception:
        pass
    return True


def _is_all_region(reg):
    return str(reg or "").strip().upper() in ("ALL", "*", "ALLSERVER", "ALL SERVERS", "ALL_SERVERS")


def _proxy_addr(p):
    try:
        x = str(p or "").strip()
        if "://" in x:
            x = x.split("://", 1)[1]
        if "@" in x:
            x = x.rsplit("@", 1)[1]
        x = x.split("/")[0]
        host, port = x.rsplit(":", 1)
        return host, int(port)
    except Exception:
        return None


def _probe_proxies(timeout=1.4):
    """Dead proxies ko jaldi hata do (TCP connect probe)."""
    with PROXY_LOCK:
        cands = list(PROXIES)
    if not cands or cands == [None]:
        return [None]
    res = []
    rl = threading.Lock()

    def _one(p):
        addr = _proxy_addr(p)
        if not addr:
            return
        try:
            sk = socket.create_connection(addr, timeout=timeout)
            try: sk.close()
            except Exception: pass
            with rl: res.append(p)
        except Exception:
            try: mark_proxy_fail(p, hard=True)
            except Exception: pass

    ths = []
    for p in cands[:60]:
        t = threading.Thread(target=_one, args=(p,), daemon=True)
        t.start(); ths.append(t)
    for t in ths:
        t.join(timeout=timeout + 0.6)
    return res if res else [None]


async def auto_generate_accounts(count=4, region="IND", name_prefix="NEXVO", threads=24, **kw):
    """ui_server calls this. Runs threaded workers; returns list of account dicts."""
    import asyncio
    global _NAME_READY, PROXIES

    try:
        requested = max(1, int(count or 1))
    except Exception:
        requested = 1

    reg_in = str(region or "IND").strip().upper() or "IND"
    if _is_all_region(reg_in):
        reg_in = "ALL"
        regs = list(ALL_REGION_ORDER)
    else:
        if reg_in == "IN":
            reg_in = "IND"
        regs = [reg_in]
    prefix = str(name_prefix or "NEXVO").strip() or "NEXVO"

    try:
        load_proxies()
    except Exception:
        pass
    try:
        if PROXIES and PROXIES != [None]:
            alive = _probe_proxies()
            PROXIES = alive
    except Exception:
        pass
    has_proxy = bool(PROXIES) and PROXIES != [None]
    try:
        want_threads = int(threads or 24)
    except Exception:
        want_threads = 24
    cap = 48 if has_proxy else 36
    workers = max(1, min(want_threads, requested, cap))

    STATE["stop"].clear()
    STATE["accounts"] = []
    with _NAME_LOCK:
        _NAME_READY = False

    RUN_STATE.update({
        "running": True, "requested": requested, "done": 0, "failed": 0, "attempts": 0,
        "waiting": 0, "rate": reg_rate(),
        "error": "", "last_error": "", "started_at": time.time(), "finished_at": 0.0,
        "region": reg_in, "stop_requested": False, "stopped": False,
    })

    results = []
    st = {"done": 0, "failed": 0, "attempts": 0, "claimed": 0, "last_err": "", "waits": 0}
    rlock = threading.Lock()
    rr = [random.randint(0, max(0, len(regs) - 1))]

    def next_region():
        with rlock:
            r = regs[rr[0] % len(regs)]
            rr[0] += 1
            return r

    bad_proxy = [0]
    direct_until = [0.0]

    def _conn_err(e):
        low = str(e).lower()
        return ("proxy" in low) or ("connect" in low) or ("timeout" in low) or ("oauth" in low and "expired" not in low)

    def worker():
        while not STATE["stop"].is_set() and not RUN_STATE.get("stop_requested"):
            with rlock:
                if st["done"] >= requested:
                    STATE["stop"].set()
                    return
                if st["claimed"] >= requested:
                    _wait = True
                else:
                    st["claimed"] += 1
                    st["attempts"] += 1
                    _wait = False
            if _wait:
                time.sleep(0.15)
                continue
            region_i = next_region()
            use_proxy = has_proxy and time.time() >= direct_until[0]
            proxy = get_proxy() if use_proxy else None
            acc = None
            err = None
            try:
                acc = generate_one(region_i, proxy=proxy, prefix=prefix)
                if proxy:
                    with rlock: bad_proxy[0] = 0
            except Exception as e:
                err = e
                if proxy:
                    try: mark_proxy_fail(proxy, hard=_conn_err(e))
                    except Exception: pass
                    if _conn_err(e):
                        with rlock:
                            bad_proxy[0] += 1
                            if bad_proxy[0] >= 8:
                                direct_until[0] = time.time() + 180.0
                                bad_proxy[0] = 0
                        # proxy dead -> ek baar direct try karo (phone ka own IP)
                        try:
                            acc = generate_one(region_i, proxy=None, prefix=prefix)
                        except Exception as e2:
                            err = e2
            if acc is not None:
                with rlock:
                    results.append(acc)
                    st["done"] += 1
                    RUN_STATE["done"] = st["done"]
                    RUN_STATE["failed"] = st["failed"]
                    RUN_STATE["attempts"] = st["attempts"]
                    st["last_err"] = ""
                    RUN_STATE["waiting"] = st["waits"]
                    try: RUN_STATE["rate"] = reg_rate()
                    except Exception: pass
                    if st["done"] >= requested:
                        STATE["stop"].set()
            else:
                e = err or RuntimeError("unknown")
                msg = "%s: %s" % (type(e).__name__, str(e)[:140])
                low = str(e).lower()
                _rl = ("429" in low) or ("rate" in low) or ("503" in low) or ("502" in low) or ("504" in low)
                if ("503" in low) or ("502" in low) or ("504" in low):
                    try: _register_503_pause()
                    except Exception: pass
                with rlock:
                    st["claimed"] = max(0, st["claimed"] - 1)
                    st["last_err"] = msg
                    if _rl:
                        # 429 = server ne "thoda ruko" kaha — ye fail nahi, wait hai
                        st["waits"] += 1
                        RUN_STATE["waiting"] = st["waits"]
                    else:
                        st["failed"] += 1
                        RUN_STATE["failed"] = st["failed"]
                    RUN_STATE["attempts"] = st["attempts"]
                    RUN_STATE["last_error"] = msg
                    try: RUN_STATE["rate"] = reg_rate()
                    except Exception: pass
                if _rl:
                    if "503" in low:
                        time.sleep(0.7 + random.uniform(0.0, 0.6))
                    else:
                        time.sleep(0.2 + random.uniform(0.0, 0.3))   # gate khud pace kar raha hai
                elif "403" in low:
                    time.sleep(1.0 + random.uniform(0.1, 0.6))
                elif _conn_err(e):
                    time.sleep(0.4 + random.uniform(0.05, 0.4))
                else:
                    time.sleep(0.2 + random.uniform(0.05, 0.25))

    def _blocking():
        ths = []
        for i in range(workers):
            if STATE["stop"].is_set() or RUN_STATE.get("stop_requested"):
                break
            t = threading.Thread(target=worker, daemon=True, name="nx-gen-%d" % i)
            t.start()
            ths.append(t)
            time.sleep(0.05)
        for t in ths:
            t.join()
        return list(results)

    loop = asyncio.get_running_loop()
    created = await loop.run_in_executor(None, _blocking)

    RUN_STATE["stopped"] = bool(RUN_STATE.get("stop_requested"))
    RUN_STATE["stop_requested"] = False
    RUN_STATE["running"] = False
    RUN_STATE["finished_at"] = time.time()
    RUN_STATE["done"] = len(created)
    if not created and not RUN_STATE.get("error") and not RUN_STATE.get("stopped"):
        RUN_STATE["error"] = st.get("last_err") or "No account created"
    return created
