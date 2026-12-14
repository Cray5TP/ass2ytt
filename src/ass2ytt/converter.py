"""Full-fidelity path: drive the external YTSubConverter binary (MIT, by arcusmaximus).

https://github.com/arcusmaximus/YTSubConverter  - not bundled; point to it with
--converter, the ASS2YTT_CONVERTER environment variable, or put it on PATH.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

ENV_VAR = "ASS2YTT_CONVERTER"
EXE_NAMES = ("YTSubConverter", "YTSubConverter.exe")
SHADOWS = ("Glow", "SoftShadow", "HardShadow", "Bevel")
DEFAULT_SHADOW = "Glow SoftShadow"        # YouTube shadow type(s) used for every style
MAX_ASS_BYTES = 2 * 1024 * 1024
NO_CONVERTER = ("YTSubConverter not found. Download it from https://github.com/arcusmaximus/YTSubConverter/releases "
                f"and pass --converter PATH, set {ENV_VAR}, or put it on PATH (or use --engine fallback).")
_STYLE_RE = re.compile(r"^Style:\s*([^,]+),", re.M)


def find_converter(explicit=None):
    """First existing file among: explicit path, env var, PATH lookup. None if absent."""
    candidates = [explicit, os.environ.get(ENV_VAR)] + [shutil.which(n) for n in EXE_NAMES]
    for p in candidates:
        if p and Path(p).is_file():
            return Path(p)
    return None


def style_names(ass):
    return [m.strip() for m in _STYLE_RE.findall(ass)]


def check_ass(ass):
    """Raise ValueError unless this looks like an ASS file we can hand to the converter."""
    if "[Events]" not in ass or not style_names(ass) or len(ass.encode("utf-8")) > MAX_ASS_BYTES:
        raise ValueError("input is not a usable .ass file (needs [V4+ Styles], [Events]; max 2 MiB)")


def options_xml(names, shadow=DEFAULT_SHADOW):
    """StyleOptions.xml, which YTSubConverter reads from next to its executable: one shadow type per style."""
    rows = "".join(f"<Style><Name>{escape(n)}</Name><ShadowType>{shadow}</ShadowType><IsKaraoke>false</IsKaraoke></Style>"
                   for n in names)
    return f'<?xml version="1.0"?><StyleOptions>{rows}</StyleOptions>'


def convert(ass, shadow=DEFAULT_SHADOW, converter=None):
    """ASS text -> .ytt bytes. Copies the converter into a temp dir so StyleOptions.xml never leaks between calls."""
    if not shadow or any(s not in SHADOWS for s in shadow.split()):
        raise ValueError(f"shadow must be space-separated names from {SHADOWS}")
    check_ass(ass)
    src = find_converter(converter)
    if src is None:
        raise RuntimeError(NO_CONVERTER)
    with tempfile.TemporaryDirectory(prefix="ass2ytt") as tmp:
        work = Path(tmp)
        exe = work / src.name
        shutil.copyfile(src, exe)
        exe.chmod(0o755)
        (work / "StyleOptions.xml").write_text(options_xml(style_names(ass), shadow), encoding="utf-8")
        (work / "in.ass").write_text(ass, encoding="utf-8-sig", newline="")
        try:
            subprocess.run([str(exe), "in.ass", "out.ytt"], cwd=work, timeout=120, check=True,
                           stdin=subprocess.DEVNULL, capture_output=True)
            return (work / "out.ytt").read_bytes()
        except (OSError, subprocess.SubprocessError) as e:
            raise RuntimeError(f"YTSubConverter failed: {e}") from e
