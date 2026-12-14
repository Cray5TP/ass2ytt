"""Partial pure-Python ASS -> srv3 (.ytt) writer, no external binary.

Handles ONLY plain styling: colour, bold, italic, underline, relative size, font family, outline colour,
text transparency, \\pos, \\an alignment, line breaks and exact timing.
NOT handled (silently dropped): \\k karaoke, \\fad/\\fade, \\move, \\t animation, shadow types, rotation, blur,
\\clip, drawing mode. Use the YTSubConverter engine for those.
"""
import re
import xml.etree.ElementTree as ET

# ASS numpad alignment -> YouTube anchor point (0..8 = top-left .. bottom-right, row-major)
_AP = {7: 0, 8: 1, 9: 2, 4: 3, 5: 4, 6: 5, 1: 6, 2: 7, 3: 8}
# font name -> srv3 "fs" id; each pair checked against YTSubConverter's output. Other fonts keep YouTube's default.
_FONTS = {"courier new": 1, "times new roman": 2, "lucida console": 3, "comic sans ms": 5, "monotype corsiva": 6}
_TAG_T = re.compile(r"\\t\((?:[^()]|\([^()]*\))*\)")
_BLOCK = re.compile(r"\{[^}]*\}")


def _secs(t):
    h, m, s = t.strip().split(":")
    return round((int(h) * 3600 + int(m) * 60 + float(s)) * 1000)


def _colour(v):
    """'&H00BBGGRR' or '&HBBGGRR&' -> ('#RRGGBB', alpha 0-255)."""
    x = int(re.sub(r"[^0-9A-Fa-f]", "", v.replace("&H", "").replace("&h", "")) or "0", 16)
    return "#%02X%02X%02X" % (x & 255, (x >> 8) & 255, (x >> 16) & 255), (x >> 24) & 255 if len(v.strip("&Hh")) > 6 else 0


def parse(ass):
    """-> (res_x, res_y, styles{name: dict}, first_style_name, events[(start_ms, end_ms, style, text)])."""
    res, styles, events, sfmt, efmt, sect = {"PlayResX": 384, "PlayResY": 288}, {}, [], [], [], ""
    for raw in ass.lstrip("\ufeff").splitlines():
        line = raw.strip()
        if line.startswith("["):
            sect = line.lower()
        elif sect == "[script info]" and ":" in line and line.split(":")[0] in res:
            res[line.split(":")[0]] = int(float(line.split(":", 1)[1]))
        elif line.startswith("Format:"):
            cols = [c.strip() for c in line[7:].split(",")]
            if "styles" in sect:
                sfmt = cols
            elif sect == "[events]":
                efmt = cols
        elif line.startswith("Style:") and sfmt:
            vals = [v.strip() for v in line[6:].split(",")]
            styles[vals[0]] = dict(zip(sfmt, vals))
        elif line.startswith("Dialogue:") and efmt:
            vals = line[9:].split(",", len(efmt) - 1)
            d = dict(zip(efmt, vals))
            events.append((_secs(d["Start"]), _secs(d["End"]), d["Style"].strip(), d["Text"]))
    if not styles or not events:
        raise ValueError("no styles or no dialogue lines found")
    first = "Default" if "Default" in styles else next(iter(styles))
    return res["PlayResX"], res["PlayResY"], styles, first, events


def _base_state(style):
    pc, pa = _colour(style.get("PrimaryColour", "&H00FFFFFF"))
    return {"b": style.get("Bold", "0") in ("-1", "1"), "i": style.get("Italic", "0") in ("-1", "1"),
            "u": style.get("Underline", "0") in ("-1", "1"), "fc": pc, "a": pa, "ec": _colour(style.get("OutlineColour", "&H0"))[0],
            "outline": float(style.get("Outline", "0") or 0) > 0, "fs": float(style.get("Fontsize", "0") or 0),
            "fn": style.get("Fontname", "").lower()}


def _apply(tag, st, pos):
    """Apply one override tag (text after the backslash) to state dict `st`; may set pos['pos'/'an']."""
    for pat, fn in (
        (r"an(\d)$", lambda m: pos.setdefault("an", int(m[1]))),
        (r"pos\(\s*(-?[\d.]+)\s*,\s*(-?[\d.]+)\s*\)", lambda m: pos.setdefault("pos", (float(m[1]), float(m[2])))),
        (r"fn(.+)$", lambda m: st.update(fn=m[1].strip().lower())),
        (r"fs([\d.]+)$", lambda m: st.update(fs=float(m[1]))),
        (r"b(\d+)$", lambda m: st.update(b=m[1] not in ("0",))),
        (r"i(\d)$", lambda m: st.update(i=m[1] != "0")),
        (r"u(\d)$", lambda m: st.update(u=m[1] != "0")),
        (r"1?c(&H[0-9A-Fa-f]+&?)$", lambda m: st.update(fc=_colour(m[1])[0])),
        (r"3c(&H[0-9A-Fa-f]+&?)$", lambda m: st.update(ec=_colour(m[1])[0], outline=True)),
        (r"(?:1a|alpha)(&H[0-9A-Fa-f]+&?)$", lambda m: st.update(a=int(m[1].strip("&Hh"), 16))),
    ):
        m = re.match(pat, tag)
        if m:
            fn(m)
            return


def convert(ass):
    """ASS text -> srv3 (.ytt) bytes, plain styling only. Raises ValueError on unusable input."""
    w, h, styles, first, events = parse(ass)
    base = float(styles[first].get("Fontsize") or 1) or 1
    root = ET.Element("timedtext", format="3")
    head, body = ET.SubElement(root, "head"), ET.SubElement(root, "body")
    ids = {"wp": {}, "ws": {}, "pen": {}}

    def intern(kind, attrs):
        key = tuple(sorted(attrs.items()))
        if key not in ids[kind]:
            ids[kind][key] = len(ids[kind])
            ET.SubElement(head, kind, id=str(ids[kind][key]), **attrs)
        return str(ids[kind][key])

    for start, end, sname, text in events:
        st0 = _base_state(styles.get(sname, styles[first]))
        st, pos = dict(st0), {}
        text = _TAG_T.sub("", text).replace("\\N", "\n").replace("\\n", " ").replace("\\h", " ")
        segs, last = [], 0
        for m in list(_BLOCK.finditer(text)) + [None]:
            piece = text[last:m.start() if m else len(text)]
            if piece:
                r = st["fs"] / base
                a = {"sz": str(max(0, round(100 + 400 * (r - 1)))), "fc": st["fc"], "fo": str(round(254 * (255 - st["a"]) / 255)), "bo": "0"}
                for k in "biu":
                    if st[k]:
                        a[k] = "1"
                if st["fn"] in _FONTS:
                    a["fs"] = str(_FONTS[st["fn"]])
                if st["outline"]:
                    a.update(et="3", ec=st["ec"])
                segs.append((intern("pen", a), piece))
            if m:
                for part in _TAG_T.sub("", m.group(0))[1:-1].split("\\")[1:]:
                    if part.startswith("r"):
                        st.clear(), st.update(_base_state(styles.get(part[1:].strip(), styles.get(sname, styles[first]))))
                    else:
                        _apply(part, st, pos)
                last = m.end()
        if not segs:
            continue
        an = pos.get("an") or int(styles.get(sname, styles[first]).get("Alignment", "2"))
        col = (an - 1) % 3                                   # 0 left, 1 centre, 2 right
        row = {7: 0, 8: 0, 9: 0, 4: 1, 5: 1, 6: 1}.get(an, 2)   # 0 top, 1 middle, 2 bottom
        ah, av = (round(pos["pos"][0] / w * 100), round(pos["pos"][1] / h * 100)) if "pos" in pos else (col * 50, row * 50)
        wp = intern("wp", {"ap": str(_AP.get(an, 7)), "ah": str(min(100, max(0, ah))), "av": str(min(100, max(0, av)))})
        ws = intern("ws", {"ju": str({0: 0, 1: 2, 2: 1}[col]), "pd": "0", "sd": "0"})
        p = ET.SubElement(body, "p", t=str(start), d=str(max(1, end - start)), wp=wp, ws=ws)
        for pen, piece in segs:
            ET.SubElement(p, "s", p=pen).text = piece
    head[:] = sorted(head, key=lambda e: ("wp", "ws", "pen").index(e.tag))   # YouTube order: positions, windows, pens
    return b'<?xml version="1.0" encoding="utf-8"?>' + ET.tostring(root, encoding="utf-8")
