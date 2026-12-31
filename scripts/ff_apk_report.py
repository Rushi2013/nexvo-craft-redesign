#!/usr/bin/env python3
"""Free Fire APK/XAPK report generator (GitHub Actions me chalta hai).

v3 — multi-mirror download + like / matchmaking / clan endpoint scan.

Sandbox ka network limited hai, is liye FF APK download + extraction GitHub
Actions runner par hota hai (wahan full internet hai). Ye script extracted
APK ko scan karke **chhota** report banata hai jo repo me commit ho jaata hai
(artifact download ki zaroorat nahi):

  docs/ff-apk/report.md      — version, file list, endpoints, keyword hits
  docs/ff-apk/endpoints.txt  — saare /Api jaise endpoint strings
  docs/ff-apk/keywords.txt   — like/matchmaking related strings + context

Kya dhoondte hain:
  * profile like endpoint  (LikeProfile / LikePlayer / SendLike ...)
  * matchmaking / match start (StartMatch, Matchmaking, SearchMatch, ...)
  * clan join (RequestJoinClan) — guild glory ke liye
  * client version strings (1.13x.y, OB5x)
"""

import os
import re
import sys
from collections import Counter

MAX_FILE_MB = 400          # isse badi .so ko chunk-wise padhenge
HITS_LIMIT = 600

KEYWORDS = [
    "LikeProfile", "LikePlayer", "PlayerLike", "SendLike", "like_count",
    "likes", "is_liked", "LikeInfo", "ProfileLike",
    "StartMatch", "Matchmaking", "SearchMatch", "MatchTeam", "matchmaking",
    "MatchFound", "MatchStart", "CreateMatch", "BRRank", "RankMatch",
    "RequestJoinClan", "GetClanMembers", "GetPlayerPersonalShow",
    "GetLoginData", "MajorLogin", "client_version", "remote_version",
    "ob54", "ob55", "ob56", "OB54", "OB55", "OB56",
]

ENDPOINT_RE = re.compile(rb"/(?:[A-Z][A-Za-z0-9]{2,40})")
VERSION_RE = re.compile(rb"\b1\.1[0-9]{1,2}\.[0-9]{1,3}\b")
TEXT_EXT = (".json", ".xml", ".txt", ".cfg", ".ini", ".properties", ".proto",
            ".bytes", ".lua", ".yaml", ".yml", ".csv", ".dat", ".bin")


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def iter_files(root):
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            yield os.path.join(dirpath, name)


def read_bytes(path, limit=MAX_FILE_MB * 1024 * 1024):
    try:
        with open(path, "rb") as f:
            return f.read(limit)
    except Exception:
        return b""



# ═══════════════════════════════════════════════════════════════════════
#  Native scan: libil2cpp.so + Unity data me RPC / message names
# ═══════════════════════════════════════════════════════════════════════
RPC_RE = re.compile(rb"\b(?:CS|SC|Svr|Cli)?[A-Z][A-Za-z0-9]{3,38}(?:Req|Res|Request|Response|Info|Notify)\b")
PROTO_HINT = re.compile(rb"\b[A-Z][A-Za-z0-9]{3,38}(?:Team|Match|Like|Clan|Player|Profile)[A-Za-z0-9]{0,20}\b")
INTEREST = [
    b"LikeProfile", b"LikePlayer", b"SendLike", b"ProfileLike", b"likeCount",
    b"like_count", b"StartMatch", b"Matchmaking", b"SearchMatch", b"MatchFound",
    b"RequestJoinClan", b"GetClanMembers", b"GetPlayerPersonalShow",
    b"GetLoginData", b"MajorLogin",
]


def native_scan(src, out):
    """Bade .so / Unity Data files me se RPC naam aur like/match strings."""
    big = []
    unity = []
    for p in iter_files(src):
        low = p.lower()
        try:
            size = os.path.getsize(p)
        except Exception:
            continue
        if low.endswith(".so") or "libil2cpp" in low:
            big.append((size, p))
        elif "assets/bin/data" in low.replace(os.sep, "/") and size > 20000:
            unity.append((size, p))
    big.sort(reverse=True)
    unity.sort(reverse=True)

    rpc = Counter()
    proto = Counter()
    hits = []
    for size, path in big[:3] + unity[:40]:
        data = read_bytes(path, 300 * 1024 * 1024)
        if not data:
            continue
        rel = os.path.relpath(path, src)
        for m in set(RPC_RE.findall(data)):
            try:
                t = m.decode()
            except Exception:
                continue
            if 6 <= len(t) <= 40:
                rpc[t] += 1
        for m in set(PROTO_HINT.findall(data)):
            try:
                t = m.decode()
            except Exception:
                continue
            if 6 <= len(t) <= 44:
                proto[t] += 1
        for kw in INTEREST:
            start = 0
            found = 0
            while found < 6:
                idx = data.find(kw, start)
                if idx < 0:
                    break
                start = idx + 1
                found += 1
                ctx = data[max(0, idx - 70):idx + 110]
                ctx = re.sub(rb"[^\x20-\x7e]", b".", ctx).decode("utf-8", "replace")
                hits.append(f"{rel} :: {kw.decode()} :: {ctx}")

    like_rpc = sorted([k for k in rpc if "like" in k.lower()], key=lambda k: -rpc[k])
    match_rpc = sorted([k for k in rpc if "match" in k.lower()], key=lambda k: -rpc[k])
    clan_rpc = sorted([k for k in rpc if "clan" in k.lower()], key=lambda k: -rpc[k])
    login_rpc = sorted([k for k in rpc if "login" in k.lower() or "auth" in k.lower()],
                       key=lambda k: -rpc[k])

    with open(os.path.join(out, "native-rpc.txt"), "w", encoding="utf-8") as f:
        f.write("# RPC / message names (native + unity data scan)\n")
        for title, lst in (("LIKE", like_rpc), ("MATCH", match_rpc),
                           ("CLAN", clan_rpc), ("LOGIN", login_rpc),
                           ("ALL(top 400)", sorted(rpc, key=lambda k: -rpc[k]))):
            f.write(f"\n## {title}\n")
            for k in lst[:400]:
                f.write(f"{k}\t{rpc[k]}\n")
    with open(os.path.join(out, "native-proto-names.txt"), "w", encoding="utf-8") as f:
        for k in sorted(proto, key=lambda k: -proto[k])[:800]:
            f.write(f"{k}\t{proto[k]}\n")
    with open(os.path.join(out, "native-hits.txt"), "w", encoding="utf-8") as f:
        for h in hits[:500]:
            f.write(h + "\n")

    return {"like_rpc": like_rpc[:25], "match_rpc": match_rpc[:25],
            "clan_rpc": clan_rpc[:15], "login_rpc": login_rpc[:15],
            "hits": hits[:30], "big": [os.path.relpath(p, src) for _, p in big[:5]]}


# ═══════════════════════════════════════════════════════════════════════
#  Class-name scan: globalgamemanagers me Assembly-CSharp type names
# ═══════════════════════════════════════════════════════════════════════
TYPE_RE = re.compile(rb"\b[A-Z][A-Za-z0-9_]{5,48}\b")


def class_scan(src, out):
    """globalgamemanagers.* me Unity/C# class names → like/match/clan classes."""
    names = Counter()
    for p in iter_files(src):
        low = p.lower()
        if "globalgamemanagers" not in low and "resources.assets" not in low:
            continue
        data = read_bytes(p, 400 * 1024 * 1024)
        if not data:
            continue
        for m in set(TYPE_RE.findall(data)):
            try:
                t = m.decode()
            except Exception:
                continue
            if any(k in t for k in ("Controller", "Service", "Manager", "View",
                                    "Handler", "Data", "Model", "Panel", "UI",
                                    "Network", "Protocol", "Request", "Response")):
                names[t] += 1
    like = sorted([n for n in names if "like" in n.lower()], key=lambda n: -names[n])
    match = sorted([n for n in names if "match" in n.lower()], key=lambda n: -names[n])
    clan = sorted([n for n in names if "clan" in n.lower()], key=lambda n: -names[n])
    net = sorted([n for n in names if any(k in n for k in ("Network", "Protocol",
                                                           "Request", "Response",
                                                           "Socket", "Packet"))],
                 key=lambda n: -names[n])
    with open(os.path.join(out, "native-classes.txt"), "w", encoding="utf-8") as f:
        for title, lst in (("LIKE", like), ("MATCH", match), ("CLAN", clan),
                           ("NETWORK/PROTO", net),
                           ("ALL(top 600)", sorted(names, key=lambda n: -names[n]))):
            f.write(f"\n## {title}\n")
            for n in lst[:600]:
                f.write(f"{n}\t{names[n]}\n")
    return {"like": like[:30], "match": match[:30], "clan": clan[:15],
            "net": net[:25]}

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "."
    out = sys.argv[2] if len(sys.argv) > 2 else "docs/ff-apk"
    os.makedirs(out, exist_ok=True)

    files = list(iter_files(src))
    total = 0
    for p in files:
        try:
            total += os.path.getsize(p)
        except Exception:
            pass

    endpoints = Counter()
    hits = []
    versions = Counter()
    interesting = []

    for p in files:
        rel = os.path.relpath(p, src)
        try:
            size = os.path.getsize(p)
        except Exception:
            size = 0
        low = rel.lower()
        is_text = low.endswith(TEXT_EXT)
        # .so aur metadata: bade files, chunk-wise search
        if not (low.endswith(".so") or "global-metadata" in low or is_text
                or size < 6 * 1024 * 1024):
            continue
        data = read_bytes(p)
        if not data or data[:4] == b"\x7fELF" and len(data) < 1000:
            continue
        for m in set(ENDPOINT_RE.findall(data)):
            try:
                s = m.decode()
            except Exception:
                continue
            if 4 <= len(s) <= 42:
                endpoints[s] += 1
        for m in set(VERSION_RE.findall(data)):
            versions[m.decode()] += 1
        for kw in KEYWORDS:
            kb = kw.encode()
            idx = data.find(kb)
            if idx < 0:
                continue
            ctx = data[max(0, idx - 60):idx + 90]
            ctx = re.sub(rb"[^\x20-\x7e]", b".", ctx).decode("utf-8", "replace")
            hits.append(f"{rel} :: {kw} :: {ctx}")
            if len(hits) > HITS_LIMIT * 3:
                break
        if is_text and size < 3 * 1024 * 1024 and ("config" in low or "version" in low):
            interesting.append((rel, size))

    # endpoints jo like/match/clan se related lagte hain
    def keep(ep):
        low = ep.lower()
        return any(k in low for k in (
            "like", "match", "clan", "player", "login", "profile", "br",
            "rank", "search", "room", "team"))

    like_eps = sorted([e for e in endpoints if "like" in e.lower()])
    match_eps = sorted([e for e in endpoints if "match" in e.lower()])
    clan_eps = sorted([e for e in endpoints if "clan" in e.lower()])
    all_eps = sorted([e for e in endpoints if keep(e)])

    libs = sorted([os.path.relpath(p, src) for p in files
                   if p.endswith(".so")])[:80]

    with open(os.path.join(out, "endpoints.txt"), "w", encoding="utf-8") as f:
        f.write("# /Endpoint style strings found in APK\n")
        for e in all_eps[:1500]:
            f.write(e + "\n")
        f.write("\n# LIKE endpoints\n")
        for e in like_eps:
            f.write(e + "\n")
        f.write("\n# MATCH endpoints\n")
        for e in match_eps:
            f.write(e + "\n")

    with open(os.path.join(out, "keywords.txt"), "w", encoding="utf-8") as f:
        f.write("# keyword hits (file :: keyword :: context)\n")
        for h in hits[:HITS_LIMIT]:
            f.write(h + "\n")

    with open(os.path.join(out, "files.txt"), "w", encoding="utf-8") as f:
        for p in files[:4000]:
            rel = os.path.relpath(p, src)
            try:
                f.write(f"{human(os.path.getsize(p)):>9}  {rel}\n")
            except Exception:
                f.write(f"{'?':>9}  {rel}\n")

    md = []
    md.append("# Free Fire APK report (auto-generated)\n")
    md.append(f"* extracted files: **{len(files)}** · total **{human(total)}**\n")
    md.append(f"* versions dikhe: {', '.join(v for v, _ in versions.most_common(8)) or '—'}\n")
    md.append("\n## Like endpoints\n")
    md.append(("\n".join(f"* `{e}`" for e in like_eps[:40])) or "_koi nahi mila_")
    md.append("\n\n## Matchmaking / match endpoints\n")
    md.append(("\n".join(f"* `{e}`" for e in match_eps[:40])) or "_koi nahi mila_")
    md.append("\n\n## Clan endpoints\n")
    md.append(("\n".join(f"* `{e}`" for e in clan_eps[:20])) or "_koi nahi mila_")
    md.append("\n\n## Native libs\n")
    md.append("\n".join(f"* `{l}`" for l in libs))
    md.append("\n\n## Keyword hits (pehle 60)\n")
    md.append("\n".join(f"* `{h[:200]}`" for h in hits[:60]) or "_koi nahi_")
    md.append("\n\nBaaki detail: `endpoints.txt`, `keywords.txt`, `files.txt`\n")

    nat = {}
    try:
        nat = native_scan(src, out)
    except Exception as exc:
        print("native scan failed:", exc)

    md.append("\n\n## Native RPC scan (libil2cpp.so)\n")
    md.append("* libs: " + ", ".join(f"`{b}`" for b in nat.get("big", [])))
    for title, key in (("LIKE RPC", "like_rpc"), ("MATCH RPC", "match_rpc"),
                       ("CLAN RPC", "clan_rpc"), ("LOGIN RPC", "login_rpc")):
        md.append(f"\n### {title}\n")
        md.append("\n".join(f"* `{x}`" for x in nat.get(key, [])) or "_koi nahi_")
    md.append("\n### native keyword hits\n")
    md.append("\n".join(f"* `{h[:220]}`" for h in nat.get("hits", [])) or "_koi nahi_")

    cls = {}
    try:
        cls = class_scan(src, out)
    except Exception as exc:
        print("class scan failed:", exc)

    md.append("\n\n## Unity/C# class scan (globalgamemanagers)\n")
    for title, key in (("LIKE classes", "like"), ("MATCH classes", "match"),
                       ("CLAN classes", "clan"),
                       ("NETWORK/PROTO classes", "net")):
        md.append(f"\n### {title}\n")
        md.append("\n".join(f"* `{x}`" for x in cls.get(key, [])) or "_koi nahi_")

    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    print(f"report written to {out} · files={len(files)} endpoints={len(endpoints)} "
          f"hits={len(hits)} like_eps={len(like_eps)} match_eps={len(match_eps)}")


if __name__ == "__main__":
    main()
