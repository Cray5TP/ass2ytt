<p align="center"><img src="assets/hero.png" alt="ass2ytt: Aegisub .ass to YouTube styled .ytt" width="860"></p>

<p align="center">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">
<img alt="python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776ab">
<img alt="tests 15 passed" src="https://img.shields.io/badge/tests-15%20passed-brightgreen">
<img alt="no dependencies" src="https://img.shields.io/badge/dependencies-none-lightgrey">
</p>

<h1 align="center">🎬 13 of 17 styling features convert with no binary at all, 17 of 17 with YTSubConverter</h1>
<h3 align="center">A small CLI and Python package that turns Aegisub .ass subtitles into YouTube's styled .ytt (srv3). Measured on 17 planted ASS features.</h3>

<table align="center"><tr>
<td align="center">🎯<br><b>17 / 17</b><br><b>features with the converter</b><br><sub>fade, move, karaoke, \t included</sub></td>
<td align="center">🧩<br><b>13 / 17</b><br><b>features, pure Python</b><br><sub>no binary, no dependencies</sub></td>
<td align="center">⏱️<br><b>~1 ms vs ~0.5-0.7 s</b><br><b>per 19-cue file</b><br><sub>fallback vs converter</sub></td>
</tr></table>

<p align="center"><a href="#-install">🚀 Install</a> · <a href="#-results">📊 Results</a> · <a href="#️-how-it-works">⚙️ How it works</a> · <a href="README.ko.md">🇰🇷 한국어</a></p>

<p align="center"><img src="assets/results.png" alt="Feature survival table: fallback 13 of 17, YTSubConverter 17 of 17" width="860"></p>

## 🌱 New here?

YouTube can show fancy subtitles: coloured words, subtitles at chosen spots on the screen, fades, karaoke-style highlighting. But you cannot make that format by hand in an ordinary subtitle editor. The usual way is to write the subtitles in a free editor called Aegisub and then convert them with another tool. This repo makes that conversion easy to run from a script, and it also has a small built-in backup converter for when the other tool is missing. The headline "13 of 17" is a score on a test file with 17 effects: the built-in backup keeps 13 of them, and the full converter keeps all 17.

## Before → After

<p align="center"><img src="assets/before-after.png" alt="Before and after" width="100%"></p>

Left: the dialogue lines of the bundled ASS feature file with their override tags. Right: the real `ass2ytt` output (fallback engine) for the same file, as YouTube styled-subtitle XML. Regenerate with `python analysis/before_after.py`.

## 🤔 Why

YouTube accepts a styled subtitle format (.ytt / srv3) with colours, positions, fades and karaoke, but you cannot author it in a normal subtitle editor. The usual route is Aegisub (.ass) plus [YTSubConverter](https://github.com/arcusmaximus/YTSubConverter). `ass2ytt` wraps that tool so it works from a script or CI (per-run shadow settings, input checks, clear errors), and adds a small pure-Python fallback so you still get *something* usable where the binary cannot run.

| Engine | Needs | Covers |
|---|---|---|
| `converter` | YTSubConverter binary | everything YTSubConverter supports (fade, move, karaoke, `\t`, shadow types) |
| `fallback` | nothing | colour, bold, italic, underline, relative size, font family, outline colour, transparency, `\pos`, `\an`, line breaks, timing |
| `auto` (default) | - | converter if found, otherwise fallback with a warning |

## 🚀 Install

<p align="center"><img src="assets/terminal.gif" alt="terminal: install, convert with fallback, convert with converter, run the feature check" width="720"></p>

```bash
pip install .            # from a clone of this repo; Python 3.9+, no dependencies
ass2ytt captions.ass     # writes captions.ytt
```

To get the full conversion, download YTSubConverter (MIT, by arcusmaximus) from its [releases page](https://github.com/arcusmaximus/YTSubConverter/releases). It is **not** bundled here. Then either:

```bash
ass2ytt captions.ass --converter /path/to/YTSubConverter
export ASS2YTT_CONVERTER=/path/to/YTSubConverter     # or set this once
```
or put it on your `PATH`.

```python
import ass2ytt
data = ass2ytt.convert(open("captions.ass", encoding="utf-8-sig").read(), engine="auto")   # bytes
```

Options: `--engine auto|converter|fallback`, `-o out.ytt`, `--shadow "Glow SoftShadow"` (YouTube shadow types for the converter: Glow, SoftShadow, HardShadow, Bevel).

## 📊 Results

<p align="center"><img src="assets/results.png" width="640"><br><sub><b>Fig. 1</b> 17 planted features: fallback 13, converter 17 (same figure as above)</sub></p>

How it was measured (`python analysis/features.py`, raw numbers in `analysis/results.json`): `examples/features.ass` has 19 cues, each planting one ASS feature. Both engines convert it, and a checker looks for the matching attribute in the generated srv3 XML (e.g. `b="1"`, `fc="#FF0000"`, a `wp` position near 25% / 28%). 17 features are scored; `\frz` and `\blur` have no srv3 equivalent and are not scored. All 19 cue texts survive in both engines.

| Run on Dec 14 2026 (Windows 11, Python 3.12, YTSubConverter.exe build from Oct 2026) | fallback | converter |
|---|--:|--:|
| features surviving | 13 / 17 | 17 / 17 |
| lost | `\fad`, `\move`, `\k`, `\t` | none |
| convert 19 cues (median of 10-20 runs) | 0.9 ms | 741 ms |
| convert 1000 cues (median of 5 runs) | 34 ms | 794 ms |

Timings are noisy on a desktop: across four runs today the converter took 471 to 741 ms for the 19-cue file, and the fallback's 1000-cue time ranged 31 to 275 ms. Read them as "about a millisecond versus about half a second". The converter's time is mostly process start-up (1000 cues cost only about 0.05-0.1 s more).

**How to read the numbers:** for "features surviving", higher is better: 17 / 17 means every effect we planted came through, and each missing one (the fallback loses fades, moves, karaoke and `\t` animation) means the text is still there but that effect is gone. For the times, lower is better, but both are far below what you would notice for one subtitle file: about a millisecond (fallback) versus about half a second (converter, mostly the time to start the program).

Both engines produce the same bytes when run twice on the same input (checked in `results.json`).

## ⚙️ How it works

- **converter engine**: copies the binary into a temp folder, writes the `StyleOptions.xml` it reads from next to itself (one shadow type per style, so runs never share settings), runs it on the ASS and returns the `.ytt` bytes. Input is checked first (must contain styles and `[Events]`, max 2 MiB; shadow names come from a fixed list).
- **fallback engine** (`fallback.py`, about 150 lines): parses styles and dialogue, applies override tags in order (`\r` resets, `\t(...)` is stripped so animation colours do not leak), and writes `<wp>`, `<ws>` and `<pen>` definitions plus one `<p>` per cue. Font size follows the converter's measured rule: the first style (or `Default`) is 100, and `sz = 100 + 400 x (ratio - 1)`, never below 0 (checked at 10 sizes against the converter).

## ⚠️ Limits

- The fallback is partial by design: no fades, moves, karaoke, `\t` animation, shadow types, rotation or blur. Those cues keep their text but lose the effect.
- "Survived" means the attribute is in the generated XML. I did **not** upload the files to YouTube or compare renders, so how they look on a real player is unverified.
- The font ids and size formula in the fallback were fitted to YTSubConverter's output on this machine, not to YouTube's documentation.
- Only one YTSubConverter Windows build was tested (its exact version number is unknown to me). Running the binary on Linux or macOS is untested.
- One synthetic test file (19 cues); real caption files with many overlapping styles may behave differently.
- Not a subtitle editor: write the ASS in Aegisub first.

## 📖 Words used here

- **Subtitle / caption:** the text shown at the bottom of a video while people speak.
- **Aegisub / `.ass`:** Aegisub is a free subtitle editor. `.ass` is its file format, which can store colours, positions and effects.
- **`.ytt` / srv3:** the styled subtitle format that YouTube accepts. `.ytt` is the file, srv3 is the format inside it (XML, a text format with tags).
- **CLI (command line):** a tool you run by typing a command in a terminal window.
- **Python package:** a program you can also call from your own Python code with `import`.
- **CI:** a service that runs your checks automatically every time you change the code.
- **YTSubConverter:** a separate free program by someone else that does the full conversion. It is not included here; you download it yourself.
- **Binary:** a ready-to-run program file (like an `.exe`) as opposed to source code.
- **Fallback (pure Python):** a simpler backup converter written only in Python, so it needs nothing else installed. It handles fewer effects.
- **Dependencies:** other programs a tool needs installed first. "None" means it runs by itself.
- **Override tags:** short codes inside a subtitle line, such as `\fad` or `\pos`, that change one effect for that line.
- **`\fad`, `\move`, `\k`, `\t`, `\pos`, `\an`, `\frz`, `\blur`:** override tags for fade in/out, moving text, karaoke highlight, animating over time, exact position, alignment on screen, rotation and blur.
- **Karaoke:** highlighting each word as it is sung or spoken.
- **Cue:** one subtitle line with its start and end time.
- **XML:** a text format where data is wrapped in tags such as `<p>...</p>`.
- **ms (millisecond) / median:** a thousandth of a second; the middle value of several runs, which ignores a few unusually slow ones.
- **MiB:** a size unit, about one million bytes.
- **PATH / environment variable:** `PATH` is the list of folders where your computer looks for programs. An environment variable is a named setting such as `ASS2YTT_CONVERTER`.
- **MIT:** a licence that lets you use and change the code freely.

## ⭐ If this helped

A star on the repo is the nicest thanks.

## 📄 License

MIT, see [LICENSE](LICENSE). YTSubConverter is MIT-licensed too (Copyright (c) 2018 arcusmaximus, https://github.com/arcusmaximus/YTSubConverter); this project only calls it and ships none of its code. Test files are written for this repo.
