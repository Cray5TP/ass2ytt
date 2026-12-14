"""Measure (1) how many planted ASS features survive each engine, (2) conversion time.

    python analysis/features.py [--converter PATH]      -> analysis/results.json
"""
import argparse
import json
import platform
import re
import statistics
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import ass2ytt  # noqa: E402
from ass2ytt import converter, fallback  # noqa: E402

ZW = re.compile("[\u200b\u200c\u200d\ufeff]")


def cues(data):
    """srv3 bytes -> list of dicts {t, end, text (with newlines), segs[(text, pen)], wp}."""
    root = ET.fromstring(data.decode("utf-8-sig").encode("utf-8"))
    pens = {e.get("id"): e.attrib for e in root.iter("pen")}
    wps = {e.get("id"): e.attrib for e in root.iter("wp")}
    out = []
    for p in root.iter("p"):
        segs = [(ZW.sub("", s.text or ""), pens.get(s.get("p"), {})) for s in p.iter("s")]
        out.append({"t": int(p.get("t")), "end": int(p.get("t")) + int(p.get("d", 0)),
                    "text": "".join(t for t, _ in segs), "segs": segs, "wp": wps.get(p.get("wp"), {})})
    return out


def having(cs, needle):
    return [c for c in cs if needle in re.sub(r"\s+", "", c["text"]).replace("\n", "")]


def pen_of(cs, needle, **want):
    """Any matching cue where the segment containing `needle` has pen attributes `want` (value callable or exact)."""
    for c in having(cs, needle.replace(" ", "")):
        for t, pen in c["segs"]:
            if needle.split()[0] in t and all((v(pen.get(k)) if callable(v) else pen.get(k) == v) for k, v in want.items()):
                return True
    return False


def num(x):
    return int(x) if x is not None and x.lstrip("-").isdigit() else -1


# name, ASS tag, check(cues) -> bool.  Cue text is looked up with spaces removed.
FEATURES = [
    ("timing 0-2 s within 50 ms", "Dialogue times", lambda cs: any(abs(c["t"]) <= 50 and abs(c["end"] - 2000) <= 50 for c in having(cs, "plainline"))),
    ("bold", r"\b1", lambda cs: pen_of(cs, "bold", b="1")),
    ("italic", r"\i1", lambda cs: pen_of(cs, "italic", i="1")),
    ("underline", r"\u1", lambda cs: pen_of(cs, "underlined", u="1")),
    ("text colour", r"\c", lambda cs: pen_of(cs, "red", fc="#FF0000")),
    ("relative font size", r"\fs", lambda cs: pen_of(cs, "double", sz=lambda v: num(v) >= 400)),
    ("outline colour", r"\3c", lambda cs: pen_of(cs, "blue", ec="#0000FF")),
    ("absolute position", r"\pos", lambda cs: any(abs(num(c["wp"].get("ah")) - 25) <= 3 and abs(num(c["wp"].get("av")) - 28) <= 4 for c in having(cs, "positioned"))),
    ("alignment (top)", r"\an8", lambda cs: any(num(c["wp"].get("ap")) in (0, 1, 2) for c in having(cs, "topaligned"))),
    ("text transparency", r"\1a", lambda cs: pen_of(cs, "half", fo=lambda v: 100 <= num(v) <= 154)),
    ("font family", r"\fn", lambda cs: pen_of(cs, "font", fs="5")),
    ("line break", r"\N", lambda cs: any(re.search(r"first\s*\n\s*second", c["text"]) for c in cs)),
    ("style-level bold + colour", "Style:", lambda cs: pen_of(cs, "style", b="1", fc="#FFFF00")),
    ("fade in/out", r"\fad", lambda cs: len({p.get("fo") for c in having(cs, "fading") for t, p in c["segs"] if t.strip()}) >= 3),
    ("move", r"\move", lambda cs: len({c["wp"].get("ah") for c in having(cs, "moving")}) >= 3),
    ("karaoke", r"\k", lambda cs: len({c["t"] for c in having(cs, "karaoke")}) >= 3),
    ("colour animation", r"\t", lambda cs: len({p.get("fc") for c in having(cs, "colouranimation") for _, p in c["segs"]}) >= 3),
]
NOT_IN_SRV3 = [r"\frz (rotation)", r"\blur"]   # srv3 has no equivalent: dropped by both engines, not scored


def text_kept(cs):
    flat = " ".join(re.sub(r"\s+", "", c["text"]) for c in cs)
    needles = ["plainline", "boldwords", "italicwords", "underlinedwords", "redtext", "doublesize", "blueoutline", "positioned",
               "topaligned", "fading", "moving", "karaoke", "halftransparent", "fontchange", "firstsecondline", "stylelevelboldyellow",
               "colouranimation", "rotated", "blurred"]
    return sum(n in flat for n in needles), len(needles)


def synthetic(n):
    head = (ROOT / "examples" / "features.ass").read_text(encoding="utf-8").split("[Events]")[0]
    rows = [f"Dialogue: 0,{i // 3600}:{i // 60 % 60:02d}:{i % 60:02d}.00,{i // 3600}:{i // 60 % 60:02d}:{i % 60:02d}.90,Default,,0,0,0,,{{\\c&H0000FF&}}line {i}" for i in range(n)]
    return head + "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(rows) + "\n"


def timeit(fn, runs):
    ts = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    return {"median_ms": round(statistics.median(ts), 1), "min_ms": round(min(ts), 1), "max_ms": round(max(ts), 1), "runs": runs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--converter")
    a = ap.parse_args()
    exe = converter.find_converter(a.converter)
    ass = (ROOT / "examples" / "features.ass").read_text(encoding="utf-8")
    big = synthetic(1000)
    engines = {"fallback": lambda s: fallback.convert(s)}
    if exe:
        engines["converter"] = lambda s: converter.convert(s, converter=str(exe))
    res = {"date": time.strftime("%Y-%m-%d"), "python": platform.python_version(), "os": platform.platform(), "cpu": platform.processor(),
           "converter_found": bool(exe), "features_scored": len(FEATURES), "not_scored": NOT_IN_SRV3, "engines": {}}
    for name, fn in engines.items():
        out = fn(ass)
        cs = cues(out)
        passed = {f: bool(chk(cs)) for f, _, chk in FEATURES}
        kept, total = text_kept(cs)
        res["engines"][name] = {
            "features_survived": sum(passed.values()), "features": passed, "text_kept": f"{kept}/{total}", "output_bytes": len(out), "same_bytes_on_rerun": fn(ass) == out,
            "time_19_cues": timeit(lambda: fn(ass), 20 if name == "fallback" else 10),
            "time_1000_cues": timeit(lambda: fn(big), 5),
        }
        ET.fromstring(fn(big).decode("utf-8-sig").encode("utf-8"))          # well-formed at scale too
    (ROOT / "analysis" / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for n, e in res["engines"].items():
        print(n, f"{e['features_survived']}/{len(FEATURES)} features, text {e['text_kept']}, 19 cues {e['time_19_cues']['median_ms']} ms, 1000 cues {e['time_1000_cues']['median_ms']} ms")


if __name__ == "__main__":
    main()
