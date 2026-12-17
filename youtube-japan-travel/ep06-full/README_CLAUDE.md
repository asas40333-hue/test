> ## EP06 「5060 일본 쇼핑·편의점·드럭스토어 실전 20문장」 — 이 폴더(`ep06-full/`)
> 2026-12-17 클전무가 `ep04-full/`을 복사해 만들었습니다. 스타일(v3·팁 줄·일본어 -15% → +0%)은 EP04 그대로이고, 바뀐 점은 이것뿐입니다.
>
> | 바뀐 점 | 어디서 |
> |---|---|
> | 20문장·팁: 1~5 편의점 / 6~10 드럭스토어 / 11~16 기념품·옷 가게 / 17~20 포장·면세·배송 — EP01~EP05 100문장과 중복 없음 | `sentences.py`의 `SENTENCES`·`TIPS` |
> | **배경 2장(새로 추가, 코드로 그림)**: `bg_drugstore_aisle.png`(밝은 진열대 통로) → 1~10번, `bg_shopping_street_night.png`(밤 상점가 아케이드·등불) → 오프닝·11~20번·엔딩 | 공용 폴더 `youtube-japan-travel/bg/`, 그리는 코드는 `make_bg.py`(사진·AI 이미지 없음). 실사 배경이 생기면 같은 이름으로 덮어쓰거나 `sentences.py`의 `BG`만 바꾸면 됩니다 |
> | 오프닝·엔딩 문구, 썸네일(`ep06_thumb.png` — 밤 상점가 + 「쇼핑·편의점 실전 20문장!」), 검증 파일명(`ep06_japan_travel_20.mp4`) | `make_video_full.py`·`make_thumb.py`·`verify_full.py` |
> | **업로드 메타 자동 생성**: 제목·설명·챕터(음성 길이로 계산)·문장 목록·고정 댓글·태그 → `upload/ep06_meta.md` | `make_upload_meta.py` (`render_all.py` 마지막에 자동 실행) |
>
> 클라우드 작업 공간은 edge-tts 서버(speech.platform.bing.com)에 접속할 수 없어 **음성 합성·본 렌더는 노트북에서** 진행합니다. 미리보기 22장·썸네일은 확인 완료(글자 잘림·넘침 없음), 음성 없이 어림한 길이 약 3분 39초.
> ⚠️ 10·17번(면세)은 2026년 하반기 일본 면세 제도 변경(출국 시 환급 방식) 이야기가 있어, 팁은 "여권 실물 필수"처럼 바뀌지 않는 내용만 넣었습니다. 설명란에도 "매장에서 한 번 더 확인" 문구를 넣었습니다.

> ## EP04 「5060 일본 교통·전철·택시 실전 20문장」 — 이 폴더(`ep04-full/`)
> 2026-12-08 클전무가 `ep03-full/`을 복사해 만들었습니다. 스타일(v3·팁 줄·일본어 -15% → +0%)은 EP03 그대로이고, 바뀐 점은 이것뿐입니다.
>
> | 바뀐 점 | 어디서 |
> |---|---|
> | 20문장·팁: 1~10 전철·기차 / 11~17 택시 / 18~20 버스·길 찾기 | `sentences.py`의 `SENTENCES`·`TIPS` |
> | **배경 2장(새로 추가)**: `bg_japan_train_station.png`(해 질 녘 역 승강장) → 오프닝·1~10번, `bg_japan_taxi_street.png`(역 앞 택시) → 11~20번·엔딩 | 공용 폴더 `youtube-japan-travel/bg/`, 배치는 `sentences.py`의 `BG` |
> | 오프닝·엔딩 문구, 썸네일(`ep04_thumb.png` — 왼쪽 택시 + 오른쪽 정렬 글씨), 검증 파일명(`ep04_japan_travel_20.mp4`) | `make_video_full.py`·`make_thumb.py`·`verify_full.py` |
> | `--preview`는 음성 파일이 없어도 글자 수로 길이를 어림해 미리보기를 뽑음(본 렌더는 음성 필수) | `make_video_full.py`의 `seg_dur()` |
> | **한 번에 실행**: `run_ep04_windows.bat` 더블클릭 → 음성 합성 → 미리보기 → `render_all.py`(프레임 수 계산·4구간 렌더·concat·먹싱·썸네일·검증) | `render_all.py` (`--parts 6`으로 더 잘게 나눌 수 있음) |
>
> 클라우드 작업 공간에는 edge-tts가 없어 **음성 합성·본 렌더는 노트북에서** 진행합니다. 미리보기 22장·썸네일은 확인 완료(글자 잘림·넘침 없음).

# 클전무(노트북 클로드) 인수인계 — 5060 일본 자유여행 영상 제작 틀

> ## EP03 「5060 일본 식당·이자카야 실전 20문장」 — 이 폴더(`ep03-full/`)
> 2026-12-05 클전무가 `ep02-full/`을 복사해 만들었습니다. 팁 줄·일본어 2단 속도(-15% / +0%)는 EP02 그대로이고, 바뀐 점은 이것뿐입니다.
>
> | 바뀐 점 | 어디서 |
> |---|---|
> | 20문장·팁: 입장·자리 / 주문 / 이자카야 / 계산·마무리 | `sentences.py`의 `SENTENCES`·`TIPS` |
> | **배경 2장(새로 추가)**: `bg_izakaya_alley.png`(밤 이자카야 골목)·`bg_japanese_counter.png`(식당 카운터) | 공용 폴더 `youtube-japan-travel/bg/`에서 읽음 — `make_video_full.py`·`make_thumb.py`의 `BGDIR`(없으면 이 폴더의 `bg/`). 장면 배치는 `sentences.py`의 `BG` |
> | 오프닝·엔딩 문구, 썸네일(`ep03_thumb.png`), 검증 파일명(`ep03_japan_travel_20.mp4`) | `make_video_full.py`·`make_thumb.py`·`verify_full.py` |
>
> 3편 결과: **191.459초 · 5744프레임 · 101.4MB** — 렌더 구간은 `0 / 1436 / 2872 / 4308 / 5744`.
> 전체 디코드 오류 0건, 첫 발화 3.055초·마지막 발화 184.231초, 장면 22컷 눈으로 확인. 일본어 길이 비율(1회차 ÷ 2회차) 1.14~1.17.
> ⚠️ Windows 콘솔에서 `synth_audio.py`가 `UnicodeEncodeError: 'cp949'`로 멈추면(일본어 `ー` 출력 때문) 앞에 `PYTHONIOENCODING=utf-8`을 붙여 실행하세요
> (PowerShell: `$env:PYTHONIOENCODING='utf-8'`).
> 4편은 이 `ep03-full/`을 복사하면 됩니다. 새 배경은 `youtube-japan-travel/bg/`에 넣으면 자동으로 찾습니다.

> ## EP02 「5060 일본 온천·료칸 실전 20문장」 — 이 폴더(`ep02-full/`)
> 2026-12-04 클전무가 `ep01-full/`을 복사해 만들었습니다. 아래 본문은 1편 기준 설명이고, 2편에서 바뀐 점은 이것뿐입니다.
>
> | 바뀐 점 | 어디서 |
> |---|---|
> | 20문장: 도착·방 / 온천·대욕장 / 식사·가이세키 / 산책·출발 | `sentences.py`의 `SENTENCES` |
> | **① 카드 하단 '💡 현지 실전 한 줄 팁'** | `sentences.py`의 `TIPS`(번호 → 팁), 그리기는 `make_video_full.py`의 `tip_line()` (💡는 Windows `seguiemj.ttf`, 없으면 금색 TIP 글자) |
> | 팁 줄 자리 때문에 본문을 위로 올림 | `PILL_CY 428 / KO_CY 540 / JA_CY 672 / PRON_CY 814 / TIP_CY 916 / FOOT_Y 1024` |
> | **② 일본어 1회차 -15%(천천히) · 2회차 +0%(실제 속도)** | `synth_audio.py`의 `JA_RATE_1/JA_RATE_2` → `audio/s{n}_ja.mp3`(-15%)·`s{n}_ja2.mp3`(+0%). 장면 길이도 두 파일 길이로 계산 |
> | 오프닝·엔딩·하단 안내 문구, 썸네일(`ep02_thumb.png`), 검증 파일명(`ep02_japan_travel_20.mp4`) | `make_video_full.py`·`make_thumb.py`·`verify_full.py` |
> | `--preview`가 22장면 전부 뽑음 + `frames/preview_sheet.png` 직접 묶어 확인 | 팁 길이가 문장마다 달라서 |
>
> 2편 결과: **211.127초 · 6334프레임** — 렌더 구간은 `0 / 1584 / 3167 / 4751 / 6334`.
> 일본어 길이 비율(1회차 ÷ 2회차)은 20문장 모두 1.14~1.17 (−15% 의도대로).
> 3편을 만들 때는 이 `ep02-full/`을 복사하면 팁 줄·2단 속도가 그대로 따라옵니다(팁이 필요 없으면 `TIPS = {}`).

이 폴더는 **피클이 2026-12-04에 만든 EP01 영상의 제작 틀**입니다.
노트북(Windows 또는 Mac)에서 이 틀을 그대로 복사해 **2편·3편을 이어서 만들 수 있게** 필요한 것만 담았습니다.

- 만든 사람: 피클 (서버 Linux 환경)
- 이어받는 사람: 클전무 (대표님 노트북)
- 1편 결과물: 유튜브 공개 완료 — https://youtu.be/wXyQ9mgynMA (1920x1080 · 3분 22.43초 · 6073프레임)
- 폴더: `youtube-japan-travel/ep01-full/`

> ✅ **이 틀은 검증 완료입니다.** 2026-12-04에 GitHub에서 **새로 클론한 복사본**으로
> 음성 합성(`synth_audio.py`) → 4구간 렌더 → concat → 먹싱 → `verify_full.py`까지 처음부터 끝까지 다시 돌려 보았고,
> **6073프레임 · 112.1MB · 전체 디코드 오류 0건 · 장면 22컷 정상**으로 1편과 같은 결과가 나왔습니다.

---

## 1. 저장소에 있는 것 / 없는 것

| 있는 것 | 설명 |
|---|---|
| `sentences.py` | **20문장 데이터 + 카테고리 + 배경 배치** — 문장을 고칠 때는 여기만 고칩니다 |
| `synth_audio.py` | edge-tts 음성 합성 → 무음 트리밍 → RMS 정규화 → `audio/full_audio.wav` |
| `make_video_full.py` | 카드 글자 레이어 + Ken Burns 배경 + 구간 렌더(무음 mp4) |
| `make_thumb.py` | 썸네일 1280x720 |
| `verify_full.py` | 규격·프레임 수·디코드 오류·오디오 시작점 검증 + 확인 프레임 22장 |
| `README.md` | 1편 기준 상세 기록(스타일·타임라인·검증값) |
| `bg/*.png` (5장) | 배경 이미지 — **꼭 필요합니다. 지우지 마세요** |

| 저장소에 **없는** 것 | 이유 |
|---|---|
| `ep01_japan_travel_20.mp4`, `upload/` | 112MB 원본·업로드용 사본 — 용량 때문에 저장소에 올리지 않았습니다(다시 렌더하면 나옵니다) |
| `audio/`, `cards/`, `frames/`, `seg/` | 전부 스크립트가 자동으로 만드는 중간 산출물입니다 |

> **주의:** 영상·음성 파일은 커밋하지 마세요. `youtube-japan-travel/.gitignore`가 자동으로 막고 있지만,
> 새 폴더를 만들 때도 같은 규칙을 지켜 주세요(공개 저장소이고, 저장소가 무거워집니다).

---

## 2. 준비물 (노트북에서 한 번만)

```bash
pip install edge-tts imageio-ffmpeg pillow numpy
```

- Python 3.10 이상 권장 (피클은 3.12에서 만들었습니다).
- **ffmpeg는 따로 설치하지 않아도 됩니다.** `imageio-ffmpeg`가 실행 파일을 함께 받아 오고,
  스크립트가 `imageio_ffmpeg.get_ffmpeg_exe()`로 그 경로를 찾아 씁니다.
- `edge-tts`는 인터넷으로 마이크로소프트 음성 서버에 붙습니다. **음성 합성 때만** 인터넷이 필요합니다.
- Windows에서 `pip`가 안 잡히면 `py -m pip install ...`, 실행도 `python` 대신 `py`로 하시면 됩니다.

---

## 3. 폰트 — 이제 Windows/Mac에서 자동으로 찾습니다

원래 코드는 피클 서버의 Linux 폰트 경로(`/usr/share/fonts/...`)가 박혀 있었습니다.
이번에 **후보 목록에서 실제로 있는 첫 파일을 고르는 방식**으로 바꿔 두었습니다(결과물은 1편과 동일하게 나오는 것을 확인).

| OS | 한글 폰트 (1순위부터) | 일본어 폰트 (1순위부터) |
|---|---|---|
| Linux(피클) | `pickle-hwp/NotoSansCJKkr-Regular.otf` → Noto CJK → 나눔고딕 | `ipafont-gothic/ipag.ttf` → Noto CJK |
| **Windows 10/11** | `C:/Windows/Fonts/malgunbd.ttf`(맑은 고딕 Bold) → `malgun.ttf` → `gulim.ttc` | `C:/Windows/Fonts/msgothic.ttc`(MS 고딕) → `YuGothR.ttc` → `meiryo.ttc` |
| **macOS** | `/System/Library/Fonts/AppleSDGothicNeo.ttc` → `AppleGothic.ttf` | `ヒラギノ角ゴシック W6.ttc` → `W3.ttc` → Arial Unicode |

- 폰트는 **`make_video_full.py` 맨 위 `FONT_KO_CANDIDATES` / `FONT_JA_CANDIDATES`**, 썸네일은
  **`make_thumb.py`의 `FONT_KO_CANDIDATES`** 에서 고칩니다. 다른 폰트를 쓰고 싶으면 그 목록 **맨 앞**에 경로를 넣으면 됩니다.
- 못 찾으면 `[폰트 없음] ...` 안내를 띄우고 멈춥니다(엉뚱한 글씨로 영상이 나오지 않게).
- **주의(Windows):** 폰트는 시스템 폰트라 그대로 두면 됩니다. 만약 맑은 고딕이 없으면
  `설정 → 개인 설정 → 글꼴`에서 "맑은 고딕"을 설치하거나 `malgun.ttf` 경로를 확인하세요.
- 글자 폭이 폰트마다 조금 달라 `fit()`이 자동으로 글씨 크기를 줄입니다. **한국어 카드가 화면을 넘치면
  `sentences.py`에서 문장을 조금 줄이거나, 렌더 후 `frames/preview_*.png`를 눈으로 확인**하세요.
- ⚠️ **한글 폴더 경로 주의:** `C:\Users\김성수\...`처럼 한글·공백이 있으면 PIL이 폰트를 못 여는 경우가 있습니다.
  되도록 `C:\work\japan-travel` 같은 **영문·공백 없는 경로**에 두고 작업하세요.

---

## 4. 2편 만드는 순서 (복사·붙여넣기용)

### ① 틀 복사

Windows (명령 프롬프트):
```bat
cd C:\work\test\youtube-japan-travel
xcopy ep01-full ep02-full /E /I
cd ep02-full
mkdir seg
```
macOS:
```bash
cd ~/test/youtube-japan-travel
cp -R ep01-full ep02-full && cd ep02-full && mkdir -p seg
```

### ② `sentences.py` 고치기 — 여기만 고치면 됩니다

```python
SENTENCES = [
    (1, "쇼핑 · 결제", "이거 얼마예요?", "これはいくらですか。", "코레와 이쿠라데스카"),
    ...                                         # 20문장
]
BG = {0: "bg_airport_sunset.png", 1: "bg_kyushu_dusk.png", ..., 99: "bg_kyushu_dusk.png"}
```
- 튜플은 `(번호, 카테고리, 한국어, 일본어, 한글발음)` 순서입니다.
- `BG`는 **장면 번호 → 배경 파일명**입니다. 0은 오프닝, 1~20은 문장, 99는 엔딩.
  배경은 `bg/` 안의 5장 중에서 고르면 됩니다(새 배경을 넣으면 `bg/`에 같이 넣어 주세요).

### ③ 음성 만들기 (인터넷 필요, 20문장 약 2~4분)

```bash
python synth_audio.py            # 이미 만든 mp3는 건너뜀
python synth_audio.py --force    # 문장을 고쳤을 때
```
- 끝나면 `audio_plan.json`과 `audio/full_audio.wav`가 생기고 **총 길이(초)** 가 출력됩니다.
- 이 총 길이가 곧 영상 길이입니다. 1편은 **202.431초**였습니다.

### ④ 영상 렌더 (약 12분 · CPU 4~8코어 기준)

먼저 영상 길이(프레임 수)를 확인합니다.
```bash
python make_video_full.py
# {"total": 202.431, "frames": 6073}
```
**4구간으로 나눠 렌더**합니다(한 번에 하면 메모리 부족으로 디코더 오류가 납니다).
아래 `1600 / 3100 / 4600 / 6073`은 **1편 기준 숫자**이니, 2편에서는 위에서 나온
`frames` 값을 4등분해 넣으세요 (예: 5800프레임 → 0/1450/2900/4350/5800).

```bash
python make_video_full.py --from 0    --to 1600 --out seg/seg0.mp4
python make_video_full.py --from 1600 --to 3100 --out seg/seg1.mp4
python make_video_full.py --from 3100 --to 4600 --out seg/seg2.mp4
python make_video_full.py --from 4600 --to 6073 --out seg/seg3.mp4
```

이어붙이고 오디오를 입힙니다. 먼저 `seg/list.txt`를 아래 **4줄 그대로** 만들어 주세요
(경로 없이 파일명만, `file`과 작은따옴표가 꼭 필요합니다):
```
file 'seg0.mp4'
file 'seg1.mp4'
file 'seg2.mp4'
file 'seg3.mp4'
```
```bash
ffmpeg -y -f concat -safe 0 -i seg/list.txt -c:v copy -fps_mode passthrough -an seg/vcat.mp4
ffmpeg -y -i seg/vcat.mp4 -i audio/full_audio.wav -map 0:v -map 1:a -c:v copy ^
       -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart ep02_japan_travel_20.mp4
```
- 첫 줄은 `seg/` 안에서도 밖에서도 실행할 수 있습니다(`-i seg/list.txt` 경로만 맞추면 됨).
- ⚠️ **`-fps_mode passthrough`는 꼭 넣으세요.** 기본값이면 프레임 4개가 빠집니다.
- ⚠️ 위 두 줄은 **줄바꿈 문자**가 OS마다 다릅니다. Windows 명령 프롬프트는 `^`, PowerShell은 백틱(`` ` ``),
  Mac/Linux는 `\`입니다. 귀찮으면 **한 줄로 붙여서** 실행하세요.
- Windows에서 `ffmpeg`가 "명령을 찾을 수 없음"이면, imageio가 받아 둔 ffmpeg를 그대로 쓰면 됩니다:
  ```bat
  python -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"
  ```
  나온 경로(예: `C:\Users\...\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.x.exe`)를 `ffmpeg` 대신 넣으세요.
  PowerShell에서는 `& "C:\...\ffmpeg.exe" -y -f concat ...` 처럼 `&`를 앞에 붙입니다.

### ⑤ 썸네일 + 검증

```bash
python make_thumb.py     # ep01_thumb.png (≡ ep02_thumb.png 역할)
python verify_full.py
```
- `verify_full.py`는 `ep01_japan_travel_20.mp4`라는 **이름을 그대로 봅니다.** 2편 파일명을 `ep02_...`로 바꿨다면
  `verify_full.py`의 `MP4 = ...` 줄만 2편 파일명으로 고쳐 주세요(또는 파일명을 `ep01_...`로 임시 통일).
- 확인용 프레임은 `frames/chk_*.png`, 연락 시트는 `frames/ep01_full_contact_sheet.png`에 생깁니다.
  **20장을 눈으로 확인**하세요 — 글자 겹침·잘림·깨짐, 배경과 글자 대비를 봅니다.

### ⑥ 렌더 없이 글자만 먼저 보고 싶을 때 (빠름)

```bash
python make_video_full.py --preview          # 장면 8장을 frames/preview_*.png로 (수십 초)
python make_video_full.py --still 12.0       # 특정 시각 1프레임
```
문장을 고친 뒤에는 **먼저 `--preview`로 글자 배치를 확인하고**, 괜찮으면 본 렌더로 넘어가는 편이 빠릅니다.

---

## 5. 1편에서 지킨 스타일 규칙 (2편도 그대로)

- 가운데 패널·스크림·비네트 **없음** — 배경 원본 색감 유지
- 글자: 한국어 흰색 · 일본어 금색 `#FFD54F` · 발음 하늘색 `#7DD3FC`, 두꺼운 검은 외곽선 + 두 겹 그림자
- 상단 고정: `● 5060 일본 자유여행` 배지 + `n / 20` 금색 진행 바
- 배경: Ken Burns 줌 1.0→1.06, 장면 전환 0.55초 디졸브, 글자 0.24초 페이드아웃 / 0.30초 페이드인
- 첫 장면은 페이드인 없이 첫 프레임부터 제목, 마지막 장면은 끝까지 유지
- 오디오 순서: **한국어 1회 → 0.6초 → 일본어(-15% 속도) 1회 → 0.8초 → 같은 일본어 1회 → 1.0초 + 카드 여유 1.9초**
- 목소리: `ko-KR-SunHiNeural`, `ja-JP-NanamiNeural` (edge-tts), RMS -20dBFS 정규화
- 호칭·표기: 저장소 `CLAUDE.md`의 표기 원칙을 따릅니다(대표님, "현장 경험 30년" 등).

---

## 6. 자주 걸리는 곳

| 증상 | 원인 / 해결 |
|---|---|
| `[폰트 없음]` | 위 3번 표의 경로 중 하나가 없음 → 폰트 설치 또는 목록에 경로 추가 |
| 글자가 네모(□)로 나옴 | 일본어 폰트에 한자가 없음 → `FONT_JA_CANDIDATES` 1순위를 `msgothic.ttc`/`ipag.ttf`로 |
| `edge_tts` 오류·시간 초과 | 인터넷/방화벽. 사내망이면 다른 네트워크에서 시도. 한 번 받은 mp3는 `audio/`에 남아 재사용됩니다 |
| `No such file: audio/s1_ko_t.wav` | `synth_audio.py`를 먼저 실행해야 합니다(순서: ③ → ④) |
| 렌더가 메모리 부족으로 죽음 | 구간을 4개보다 더 잘게(예: 6~8개) 나누세요 |
| 이어붙인 영상이 4프레임 짧음 | `-fps_mode passthrough` 빠짐 |
| `seg/` 없다는 오류 | `mkdir seg` (Windows) / `mkdir -p seg` (Mac) 먼저 |
| 영상이 25MB를 넘어 유튜브 업로드 실패 | 1편 때는 `upload/yt_1080p.mp4`로 다시 인코딩해 올렸습니다(894kb/s, AAC 96k). 업로드 도구 상한 약 25MB |

---

## 7. 1편 검증 기준값 (비교용)

- 영상: 1920x1080 · 30fps · 6073프레임 · 202.43초 · H.264 High/yuv420p 4309kb/s
- 오디오: AAC 44.1kHz 스테레오 · 첫 발화 3.052초 · 마지막 발화 194.531초
- 전체 디코드 오류 0건, 장면 22컷 눈으로 확인
- 2편은 문장 길이가 달라 **초·프레임 수는 당연히 달라집니다.** 위 숫자는 "형식이 이렇게 나오면 정상"의 기준입니다.
