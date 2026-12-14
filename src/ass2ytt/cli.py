"""Command line: ass2ytt input.ass [-o output.ytt] [--engine auto|converter|fallback]"""
import argparse
import sys
from pathlib import Path

from . import converter, fallback


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ass2ytt", description="Convert Aegisub .ass subtitles to YouTube .ytt (srv3).")
    ap.add_argument("input", type=Path)
    ap.add_argument("-o", "--output", type=Path, help="default: input with .ytt suffix")
    ap.add_argument("--engine", choices=("auto", "converter", "fallback"), default="auto",
                    help="converter = YTSubConverter (full); fallback = built-in, plain styling only; auto = converter if found")
    ap.add_argument("--converter", help=f"path to YTSubConverter (else ${converter.ENV_VAR} or PATH)")
    ap.add_argument("--shadow", default=converter.DEFAULT_SHADOW,
                    help=f"YouTube shadow type(s) for the converter engine, from {converter.SHADOWS} (default: %(default)s)")
    a = ap.parse_args(argv)
    ass = a.input.read_text(encoding="utf-8-sig")
    exe = converter.find_converter(a.converter)
    engine = a.engine if a.engine != "auto" else ("converter" if exe else "fallback")
    try:
        data = converter.convert(ass, a.shadow, a.converter) if engine == "converter" else fallback.convert(ass)
    except (ValueError, RuntimeError) as e:
        print(f"ass2ytt: {e}", file=sys.stderr)
        return 1
    if a.engine == "auto" and engine == "fallback":
        print("ass2ytt: YTSubConverter not found, used the partial fallback (plain styling only)", file=sys.stderr)
    out = a.output or a.input.with_suffix(".ytt")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"{out}  [{engine}]")
    return 0
