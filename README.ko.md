<p align="center"><img src="assets/hero.ko.png" alt="ass2ytt: Aegisub .ass를 유튜브 꾸밈 자막 .ytt로" width="860"></p>

<p align="center">
<img alt="license MIT" src="https://img.shields.io/badge/license-MIT-blue">
<img alt="python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776ab">
<img alt="tests 15 passed" src="https://img.shields.io/badge/tests-15%20passed-brightgreen">
<img alt="no dependencies" src="https://img.shields.io/badge/dependencies-none-lightgrey">
</p>

<h1 align="center">🎬 꾸밈 기능 17개 중 13개는 변환기 없이도, 17개 전부는 YTSubConverter로 변환돼요</h1>
<h3 align="center">Aegisub .ass 자막을 유튜브 꾸밈 자막(.ytt, srv3)으로 바꾸는 작은 CLI·파이썬 패키지예요. 일부러 넣은 ASS 기능 17개로 측정했어요.</h3>

<table align="center"><tr>
<td align="center">🎯<br><b>17 / 17</b><br><b>변환기 사용 시</b><br><sub>페이드·이동·가라오케·\t 포함</sub></td>
<td align="center">🧩<br><b>13 / 17</b><br><b>순수 파이썬</b><br><sub>바이너리·의존성 없음</sub></td>
<td align="center">⏱️<br><b>약 1 ms vs 0.5~0.7초</b><br><b>19줄 파일 기준</b><br><sub>내장 대체 vs 변환기</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#️-동작-방식">⚙️ 동작 방식</a> · <a href="README.md">🇺🇸 English</a></p>

<p align="center"><img src="assets/results.ko.png" alt="기능 생존 표: 내장 대체 13/17, YTSubConverter 17/17" width="860"></p>

## 🌱 처음이라면

유튜브에서는 글자에 색을 입히고, 화면의 원하는 자리에 놓고, 페이드나 노래방식 강조를 넣은 꾸민 자막을 보여 줄 수 있어요. 하지만 이 형식은 보통 자막 편집기로는 직접 만들 수 없어요. 그래서 보통 Aegisub이라는 무료 편집기로 자막을 쓰고, 다른 도구로 바꿔요. 이 저장소는 그 변환을 스크립트에서 쉽게 돌리게 해 주고, 다른 도구가 없을 때 쓰는 작은 내장 대체 변환기도 가지고 있어요. 맨 위의 "13 / 17"은 효과 17개를 심은 시험 파일의 점수예요. 내장 대체 변환기는 그중 13개를 살리고, 전체 변환기는 17개 전부 살려요.

## 전후 비교

<p align="center"><img src="assets/before-after.ko.png" alt="Before and after" width="100%"></p>

왼쪽은 번들된 ASS 기능 시험 파일의 대사 줄과 덧씌움 태그, 오른쪽은 같은 파일에 `ass2ytt`(내장 대체 엔진)를 돌린 실제 YouTube 꾸밈 자막 XML이에요. `python analysis/before_after.py`로 다시 만들 수 있어요.

## 🤔 왜 만들었나요

유튜브는 색·위치·페이드·가라오케가 들어가는 꾸밈 자막 형식(.ytt / srv3)을 받지만, 보통 자막 편집기로는 만들 수 없어요. 보통은 Aegisub(.ass)로 만들고 [YTSubConverter](https://github.com/arcusmaximus/YTSubConverter)로 바꿔요. `ass2ytt`는 이 도구를 스크립트·CI에서 쓰기 좋게 감싸고(실행마다 그림자 설정, 입력 검사, 분명한 오류 메시지), 바이너리를 못 쓰는 곳에서도 쓸 만한 결과를 주는 작은 순수 파이썬 대체 엔진을 더했어요.

| 엔진 | 필요한 것 | 지원 범위 |
|---|---|---|
| `converter` | YTSubConverter 바이너리 | YTSubConverter가 지원하는 전부(페이드·이동·가라오케·`\t`·그림자 종류) |
| `fallback` | 없음 | 색, 굵게, 기울임, 밑줄, 상대 크기, 글꼴 계열, 테두리 색, 투명도, `\pos`, `\an`, 줄바꿈, 시간 |
| `auto`(기본) | - | 변환기가 있으면 변환기, 없으면 경고와 함께 fallback |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="터미널: 설치, fallback 변환, converter 변환, 기능 검사 실행" width="720"></p>

```bash
pip install .            # 이 저장소를 받은 폴더에서. 파이썬 3.9+, 의존성 없음
ass2ytt captions.ass     # captions.ytt를 만들어요
```

전체 변환을 하려면 YTSubConverter(MIT, arcusmaximus)를 [릴리스 페이지](https://github.com/arcusmaximus/YTSubConverter/releases)에서 받으세요. 이 저장소에는 **들어 있지 않아요.** 그다음 아래 중 하나를 쓰세요.

```bash
ass2ytt captions.ass --converter /path/to/YTSubConverter
export ASS2YTT_CONVERTER=/path/to/YTSubConverter     # 한 번만 설정
```
또는 `PATH`에 넣어 두세요.

```python
import ass2ytt
data = ass2ytt.convert(open("captions.ass", encoding="utf-8-sig").read(), engine="auto")   # bytes
```

옵션: `--engine auto|converter|fallback`, `-o out.ytt`, `--shadow "Glow SoftShadow"`(변환기용 유튜브 그림자 종류: Glow, SoftShadow, HardShadow, Bevel).

## 📊 결과

<p align="center"><img src="assets/results.ko.png" width="640"><br><sub><b>그림 1</b> 일부러 넣은 기능 17개: fallback 13개, converter 17개(위 그림과 같아요)</sub></p>

측정 방법(`python analysis/features.py`, 원본 수치는 `analysis/results.json`): `examples/features.ass`에 19줄이 있고, 줄마다 ASS 기능 하나를 심었어요. 두 엔진으로 변환한 뒤, 만들어진 srv3 XML에서 해당 속성(`b="1"`, `fc="#FF0000"`, 25% / 28% 근처의 `wp` 위치 등)이 있는지 검사기로 확인했어요. 17개 기능만 점수에 넣었고, `\frz`·`\blur`는 srv3에 대응 항목이 없어 뺐어요. 19줄의 글자는 두 엔진 모두 그대로 남았어요.

| 2026-12-14 측정(Windows 11, Python 3.12, 2026년 10월자 YTSubConverter.exe) | fallback | converter |
|---|--:|--:|
| 살아남은 기능 | 13 / 17 | 17 / 17 |
| 사라진 기능 | `\fad`, `\move`, `\k`, `\t` | 없음 |
| 19줄 변환(10~20회 중앙값) | 0.9 ms | 741 ms |
| 1000줄 변환(5회 중앙값) | 34 ms | 794 ms |

데스크톱에서는 시간이 들쭉날쭉해요. 오늘 네 번 돌렸을 때 19줄 변환기 시간은 471~741 ms, fallback의 1000줄 시간은 31~275 ms로 흔들렸어요. "약 1 ms 대 약 0.5초" 정도로만 읽어 주세요. 변환기 시간은 대부분 프로세스 시작 비용이에요(1000줄이어도 0.05~0.1초 늘 뿐).

**숫자 읽는 법:** "살아남은 기능"은 높을수록 좋아요. 17 / 17이면 심은 효과가 전부 통과했다는 뜻이고, 빠진 것(fallback은 페이드·이동·가라오케·`\t` 애니메이션을 잃어요)은 글자는 남지만 그 효과만 사라진다는 뜻이에요. 시간은 낮을수록 좋지만 자막 파일 하나에는 둘 다 느낄 수 없을 만큼 빨라요. 약 1 ms(fallback)와 약 0.5초(converter, 대부분 프로그램을 켜는 시간)예요.

같은 입력을 두 번 돌리면 두 엔진 모두 같은 바이트가 나와요(`results.json`에 기록).

## ⚙️ 동작 방식

- **converter 엔진**: 바이너리를 임시 폴더로 복사하고, 그 옆에 `StyleOptions.xml`(스타일마다 그림자 종류 하나)을 써서 실행마다 설정이 섞이지 않게 해요. 먼저 입력을 검사해요(스타일과 `[Events]` 필요, 최대 2 MiB, 그림자 이름은 정해진 목록만).
- **fallback 엔진**(`fallback.py`, 약 150줄): 스타일과 대사를 읽고 덮어쓰기 태그를 순서대로 적용해요(`\r`는 초기화, `\t(...)`는 애니메이션 색이 새어 나오지 않게 제거). 글자 크기는 변환기에서 잰 규칙을 따라요: 첫 스타일(또는 `Default`)이 100이고 `sz = 100 + 400 x (비율 - 1)`, 0 아래로는 안 내려가요(크기 10개로 변환기와 대조).

## ⚠️ 한계

- fallback은 일부러 부분 지원이에요: 페이드, 이동, 가라오케, `\t` 애니메이션, 그림자 종류, 회전, 블러가 없어요. 이런 줄은 글자는 남지만 효과는 사라져요.
- "살아남았다"는 만들어진 XML에 속성이 있다는 뜻이에요. 유튜브에 올려 렌더를 비교하지는 **않았어요.** 실제 플레이어에서 어떻게 보이는지는 확인하지 못했어요.
- fallback의 글꼴 번호와 크기 공식은 이 PC에서 YTSubConverter 출력에 맞춰 구한 값이고, 유튜브 문서로 확인한 값이 아니에요.
- Windows용 YTSubConverter 한 가지 빌드만 시험했어요(정확한 버전 번호는 몰라요). Linux·macOS에서 바이너리를 돌려 보지는 않았어요.
- 시험 파일은 직접 만든 19줄짜리 하나예요. 스타일이 많이 겹치는 실제 자막은 다를 수 있어요.
- 자막 편집기가 아니에요. ASS는 먼저 Aegisub에서 만드세요.

## 📖 용어 풀이

- **자막:** 영상에서 사람이 말할 때 화면 아래에 보이는 글자예요.
- **Aegisub / `.ass`:** Aegisub은 무료 자막 편집기이고, `.ass`는 그 파일 형식이에요. 색·위치·효과를 담을 수 있어요.
- **`.ytt` / srv3:** 유튜브가 받는 꾸밈 자막 형식이에요. `.ytt`는 파일이고, srv3는 그 안의 형식(태그로 적는 XML 글자)이에요.
- **CLI(명령줄):** 터미널 창에 명령을 쳐서 쓰는 도구예요.
- **파이썬 패키지:** 내 파이썬 코드에서 `import`로 불러서도 쓸 수 있는 프로그램이에요.
- **CI:** 코드를 고칠 때마다 검사를 자동으로 돌려 주는 서비스예요.
- **YTSubConverter:** 다른 사람이 만든 무료 변환 프로그램으로, 전체 변환을 해요. 이 저장소에는 없고 직접 받아야 해요.
- **바이너리:** 소스 코드가 아니라 바로 실행하는 프로그램 파일(`.exe` 같은 것)이에요.
- **fallback(순수 파이썬):** 파이썬만으로 만든 단순한 대체 변환기예요. 다른 것을 설치하지 않아도 돌지만 지원하는 효과가 적어요.
- **의존성:** 도구가 돌기 전에 먼저 깔아야 하는 다른 프로그램이에요. "없음"이면 혼자 돌아요.
- **덧씌움(override) 태그:** 자막 줄 안에 적는 `\fad`, `\pos` 같은 짧은 코드로, 그 줄에만 효과 하나를 바꿔요.
- **`\fad`, `\move`, `\k`, `\t`, `\pos`, `\an`, `\frz`, `\blur`:** 각각 페이드 인·아웃, 글자 이동, 가라오케 강조, 시간에 따른 변화, 정확한 위치, 화면 정렬, 회전, 흐림 효과를 뜻하는 덧씌움 태그예요.
- **가라오케:** 노래하거나 말하는 순서대로 낱말을 하나씩 강조하는 효과예요.
- **큐(cue):** 시작·끝 시간이 있는 자막 한 줄이에요.
- **XML:** `<p>...</p>` 같은 태그로 데이터를 감싸서 적는 글자 형식이에요.
- **ms(밀리초) / 중앙값:** 1초의 1000분의 1이고, 여러 번 돌린 결과의 가운데 값이에요. 가끔 유난히 느린 것에 흔들리지 않아요.
- **MiB:** 파일 크기 단위로 약 100만 바이트예요.
- **PATH / 환경 변수:** `PATH`는 컴퓨터가 프로그램을 찾는 폴더 목록이에요. 환경 변수는 `ASS2YTT_CONVERTER`처럼 이름 붙은 설정이에요.
- **MIT:** 코드를 자유롭게 쓰고 고쳐도 된다는 라이선스예요.

## ⭐ 도움이 됐다면

저장소에 별을 눌러 주시면 큰 힘이 돼요.

## 📄 라이선스

MIT, [LICENSE](LICENSE) 참고. YTSubConverter도 MIT예요(Copyright (c) 2018 arcusmaximus, https://github.com/arcusmaximus/YTSubConverter). 이 프로젝트는 그 도구를 호출만 하고 코드는 넣지 않아요. 시험 파일은 이 저장소용으로 직접 썼어요.
