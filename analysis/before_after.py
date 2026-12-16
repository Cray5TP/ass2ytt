"""Regenerate assets/before-after.png by running the tool on its own synthetic input.

    python analysis/before_after.py
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

BG, PANEL, FG, DIM = (22, 24, 29), (13, 17, 23), (201, 209, 217), (125, 133, 144)
RED, GREEN, AMBER = (255, 123, 114), (126, 231, 135), (240, 190, 90)
KO = "--ko" in sys.argv  # Korean twin: python analysis/before_after.py --ko -> before-after.ko.png
W, M, PW = 1600, 20, 770  # image width, margin, panel width


def font(size, mono=True, extra=None):
    if KO and not mono:
        extra = ["C:/Windows/Fonts/NotoSansKR-VF.ttf", "malgun.ttf", "NanumGothic.ttf", "NotoSansCJK-Regular.ttc"]
    names = extra or (["consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "Menlo.ttc"] if mono
             else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Helvetica.ttc"])
    for n in names:
        try:
            f = ImageFont.truetype(n, size)
            if "NotoSansKR" in n:
                f.set_variation_by_name("Medium" if size >= 24 else "Regular")  # 가변 글꼴 기본은 Thin
            return f
        except OSError:
            pass
    return ImageFont.load_default()


def _fit(t, f, w):
    """Hard-wrap one line to pixel width w; continuation lines are indented."""
    out = []
    while f.getlength(t) > w and len(t) > 4:
        k = len(t)
        while k > 1 and f.getlength(t[:k]) > w:
            k -= 1
        cut = t.rfind(" ", 0, k)
        k = cut if cut > k // 2 else k
        out.append(t[:k])
        t = "  " + t[k:].lstrip()
    return out + [t]


def term(lines, size=14, title="terminal", width=PW, min_h=0):
    """Render text lines (str or (str, color)) as a terminal-style panel image."""
    f, lh = font(size), int(size * 1.45)
    kf = font(size, False, ["malgun.ttf", "NanumGothic.ttf", "NotoSansCJK-Regular.ttc"])  # Hangul fallback
    rows = []
    for ln in lines:
        t, c = (ln, FG) if isinstance(ln, str) else ln
        ff = kf if any(ord(ch) > 127 for ch in t) else f
        rows += [(x, c, ff) for x in _fit(t, ff, width - 24)]
    h = max(34 + len(rows) * lh + 18, min_h)
    im = Image.new("RGB", (width, h), PANEL)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, width, 26], fill=(33, 38, 45))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([10 + i * 18, 8, 20 + i * 18, 18], fill=c)
    d.text((80, 5), title, font=font(13, False), fill=DIM)
    y = 34
    for t, c, ff in rows:
        d.text((12, y), t, font=ff, fill=c)
        y += lh
    return im


def _wrap(text, f, w):
    out, cur = [], ""
    for word in text.split():
        if f.getlength((cur + " " + word).strip()) > w:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return out + [cur]


def compose(before, after, cap_b, cap_a, out):
    """Two labelled panels on a dark background, one caption under each, 1600 px wide."""
    panels = []
    for im in (before, after):
        if im.width != PW:
            im = im.resize((PW, round(im.height * PW / im.width)), Image.LANCZOS)
        panels.append(im)
    ph = max(p.height for p in panels)
    cf, lf = font(17, False), font(26, False)
    caps = [_wrap(c, cf, PW) for c in (cap_b, cap_a)]
    H = M + 44 + ph + 14 + 24 * max(len(c) for c in caps) + M
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, (p, label, col, cap) in enumerate(zip(panels, (("이전", "이후") if KO else ("Before", "After")), (RED, GREEN), caps)):
        x = M + i * (PW + M)
        d.text((x, M), label, font=lf, fill=col)
        img.paste(p, (x, M + 44))
        for j, ln in enumerate(cap):
            d.text((x, M + 44 + ph + 14 + j * 24), ln, font=cf, fill=(170, 177, 187))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    print("wrote", out, img.size)


import pathlib, re, subprocess, sys, tempfile, xml.dom.minidom

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "examples" / "features.ass"
out = pathlib.Path(tempfile.mkdtemp()) / "features.ytt"
env = {**__import__("os").environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT / "src")}
r = subprocess.run([sys.executable, "-m", "ass2ytt", str(SRC), "-o", str(out), "--engine", "fallback"], capture_output=True, text=True, encoding="utf-8", env=env, cwd=ROOT)

dialogue = [l for l in SRC.read_text(encoding="utf-8").splitlines() if l.startswith("Dialogue:")]
before = [("$ cat features.ass   # " + ("Aegisub 스타일링, ASS 오버라이드 태그 형태" if KO else "Aegisub styling, as ASS override tags"), DIM)]
for l in dialogue[:13]:
    f = l.split(",", 9)
    before.append((f"{f[1][:-3]} {f[9]}", FG))
before += [("...", DIM), ((f"{len(dialogue)}줄에 굵게, 크기 같은 Aegisub 전용 오버라이드 태그가 들어 있어요." if KO else f"{len(dialogue)} lines with Aegisub-only override tags such as {{\\b1}} and {{\\fs128}}."), AMBER)]

raw = out.read_text(encoding="utf-8")
pens = [m for m in re.findall(r"<pen [^>]*/>", raw)]
paras = re.findall(r"<p t=.*?</p>", raw)
after = [("$ ass2ytt features.ass --engine fallback", DIM)] + [(l, GREEN) for l in pens[:5]] + [("...", DIM)] + [(l, GREEN) for l in paras[:13]]
after += [("...", DIM), (("YouTube .ytt(srv3): 스타일이 펜(색, 굵기, 크기)과 창으로 바뀌어요." if KO else "YouTube .ytt (srv3): the styling becomes pens (colors, bold, size) and windows."), AMBER)]
h = 34 + 22 * 20
compose(term(before, 13, "features.ass", min_h=h), term([(l[:96], c) for l, c in after], 12, "features.ytt", min_h=h),
        "스타일 기능 17개를 심은 Aegisub ASS 파일(examples/features.ass)의 대사 줄과 오버라이드 태그예요." if KO else "Aegisub's ASS file with 17 planted styling features (examples/features.ass), shown as its dialogue lines and override tags.",
        "그 파일에 ass2ytt를 돌린 실제 결과예요(내장 대체 엔진, 별도 바이너리 없음). 같은 줄이 YouTube 스타일 자막 XML이 돼요." if KO else "Real output of ass2ytt on that file (built-in fallback engine, no extra binary): the same lines as YouTube styled-subtitle XML.",
        str(ROOT / "assets" / ("before-after.ko.png" if KO else "before-after.png")))
