import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import ass2ytt
from ass2ytt import cli, converter, fallback

HEAD = """[Script Info]
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,2,2,10,10,10,1
Style: A&B,Arial,64,&H0000FFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,2,2,10,10,10,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ass(*lines):
    return HEAD + "\n".join(f"Dialogue: 0,{a},{b},{st},,0,0,0,,{t}" for a, b, st, t in lines) + "\n"


def srv3(data):
    root = ET.fromstring(data.decode("utf-8-sig").encode("utf-8"))
    assert root.tag == "timedtext" and root.get("format") == "3"
    return root, {e.get("id"): e.attrib for e in root.iter("pen")}


needs_exe = pytest.mark.skipif(converter.find_converter() is None, reason="YTSubConverter not found (PATH / ASS2YTT_CONVERTER)")


def test_fallback_wellformed_and_timing():
    root, _ = srv3(fallback.convert(ass(("0:00:01.50", "0:00:03.00", "Default", "hello"))))
    p = root.find("body/p")
    assert (p.get("t"), p.get("d")) == ("1500", "1500")
    assert "".join(s.text for s in p.iter("s")) == "hello"


def test_fallback_inline_styling_and_reset():
    root, pens = srv3(fallback.convert(ass(("0:00:00.00", "0:00:01.00", "Default", r"a{\b1\i1\c&H0000FF&}b{\r}c"))))
    a, b, c = [pens[s.get("p")] for s in root.iter("s")]
    assert "b" not in a and (b["b"], b["i"], b["fc"]) == ("1", "1", "#FF0000") and "b" not in c


def test_fallback_style_level_and_size():
    root, pens = srv3(fallback.convert(ass(("0:00:00.00", "0:00:01.00", "A&B", r"x{\fs128}y"))))
    x, y = [pens[s.get("p")] for s in root.iter("s")]
    assert (x["b"], x["fc"], x["sz"]) == ("1", "#FFFF00", "100") and y["sz"] == "500"      # 2x base -> 500


def test_fallback_position_alignment_newline():
    root, _ = srv3(fallback.convert(ass(("0:00:00.00", "0:00:01.00", "Default", r"{\pos(960,540)}mid"),
                                        ("0:00:01.00", "0:00:02.00", "Default", r"{\an7}top\Nleft"))))
    wps = {e.get("id"): e.attrib for e in root.iter("wp")}
    p1, p2 = root.findall("body/p")
    assert (wps[p1.get("wp")]["ah"], wps[p1.get("wp")]["av"]) == ("50", "50")
    assert wps[p2.get("wp")]["ap"] == "0" and "top\nleft" in "".join(s.text for s in p2.iter("s"))


def test_fallback_drops_unsupported_tags_but_keeps_text():
    t = r"{\fad(200,200)\move(0,0,9,9)\k50\frz30\blur3\t(0,500,\c&H00FF00&)}kept"
    root, pens = srv3(fallback.convert(ass(("0:00:00.00", "0:00:01.00", "Default", t))))
    (s,) = root.iter("s")
    assert s.text == "kept" and pens[s.get("p")]["fc"] == "#FFFFFF"    # \t's colour must not leak in


@pytest.mark.parametrize("bad", ["", "just text", "[Events]\nDialogue: 0,0:00:00.00,0:00:01.00,Default,,0,0,0,,x"])
def test_rejects_non_ass(bad):
    with pytest.raises(ValueError):
        fallback.convert(bad)
    with pytest.raises(ValueError):
        converter.check_ass(bad)


def test_shadow_whitelist_and_options_xml():
    with pytest.raises(ValueError):
        converter.convert(ass(), "Glow; rm")
    xml = converter.options_xml(["Default", "A&B"])
    assert xml.count("<ShadowType>Glow SoftShadow</ShadowType>") == 2 and "<Name>A&amp;B</Name>" in xml
    assert converter.style_names(ass()) == ["Default", "A&B"]


def test_find_converter_env_and_missing(tmp_path, monkeypatch):
    fake = tmp_path / "YTSubConverter"
    fake.write_text("x")
    monkeypatch.setenv(converter.ENV_VAR, str(fake))
    assert converter.find_converter() == fake
    monkeypatch.setenv(converter.ENV_VAR, str(tmp_path / "nope"))
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert converter.find_converter() is None
    with pytest.raises(RuntimeError, match="YTSubConverter"):
        converter.convert(ass(("0:00:00.00", "0:00:01.00", "Default", "x")))


def test_auto_engine_falls_back_without_converter(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv(converter.ENV_VAR, raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    src = tmp_path / "in.ass"
    src.write_text(ass(("0:00:00.00", "0:00:01.00", "Default", "hi")), encoding="utf-8")
    assert cli.main([str(src)]) == 0
    cap = capsys.readouterr()
    assert "[fallback]" in cap.out and "partial" in cap.err
    srv3((tmp_path / "in.ytt").read_bytes())
    assert ass2ytt.convert(src.read_text(encoding="utf-8")) == fallback.convert(src.read_text(encoding="utf-8"))


def test_cli_reports_bad_input(tmp_path, capsys):
    src = tmp_path / "bad.ass"
    src.write_text("nope", encoding="utf-8")
    assert cli.main([str(src), "--engine", "fallback"]) == 1
    assert "ass2ytt:" in capsys.readouterr().err


def test_python_m_entrypoint(tmp_path):
    src = tmp_path / "in.ass"
    src.write_text(ass(("0:00:00.00", "0:00:01.00", "Default", "hi")), encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(Path(ass2ytt.__file__).parent.parent))
    r = subprocess.run([sys.executable, "-m", "ass2ytt", str(src), "--engine", "fallback"], capture_output=True, text=True, env=env)
    assert r.returncode == 0 and (tmp_path / "in.ytt").is_file()


@needs_exe
def test_converter_real_wellformed_and_styled():
    out = converter.convert(ass(("0:00:00.00", "0:00:01.00", "Default", r"{\c&H0000FF&\b1}red"),
                                ("0:00:01.00", "0:00:02.00", "Default", r"{\fs128}big")))
    root, pens = srv3(out)
    assert any(p.get("fc") == "#FF0000" and p.get("b") == "1" for p in pens.values())
    assert any(p.get("sz") == "500" for p in pens.values())
    assert any(p.get("et") == "4" for p in pens.values())            # Glow + SoftShadow = two layers


@needs_exe
def test_engines_agree_on_text_and_timing():
    src = ass(("0:00:00.00", "0:00:02.00", "Default", "same words"))
    texts = []
    for data in (converter.convert(src), fallback.convert(src)):
        root, _ = srv3(data)
        texts.append("".join(c for c in "".join(s.text or "" for s in root.iter("s")) if c.isalpha()))
    assert texts[0].startswith("samewords") and texts[1] == "samewords"
