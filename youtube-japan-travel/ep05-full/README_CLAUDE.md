> ## EP05 「5060 일본 골프장·클럽하우스 실전 20문장」 — 이 폴더(`ep05-full/`)
> 2026-12-11 피클이 `ep04-full/`을 복사해 만들었습니다. 스타일(v3·팁 줄·일본어 -15% → +0%)은 EP04 그대로이고, 바뀐 점은 이것뿐입니다.
>
> | 바뀐 점 | 어디서 |
> |---|---|
> | 20문장·팁: 1~4 도착·체크인 / 5~8 라커·준비 / 9~11 카트·캐디 / 12~14 플레이 중 / 15~17 그늘집·식사 / 18~20 정산·마무리 | `sentences.py`의 `SENTENCES`·`TIPS` |
> | **도입부 장면(약 25초)**: 대표님이 직접 찍은 골프장 사진 위에 3번 홀 경험담 내레이션. 자막 5토막을 글자 수 비율로 나눠 띄움 | `sentences.py`의 `INTRO_TEXT`·`INTRO_CAPTIONS`, `make_video_full.py`의 `intro_head()`·`intro_caption()`·`plan()` |
> | **`ep05_intro.wav` 자동 인식**: 이 폴더나 다운로드 폴더에 대표님 복제 목소리 파일이 있으면 edge-tts 대신 그 파일을 도입부 음성으로 사용(없으면 edge-tts). 음량·무음은 다른 문장과 같은 기준으로 다듬음 | `synth_audio.py`의 `find_intro_wav()`·`intro_audio()` |
> | 도입부 장면 길이는 **음성 길이 + 0.9초**로 자동(`audio_plan.json`의 `intro.scene`) → 대표님 목소리가 짧으면 전체 영상도 그만큼 짧아짐 | `synth_audio.py` |
> | 카드 여러 장을 시각 구간별로 얹도록 렌더 구조를 바꿈 — `Scene.cards = [(레이어, 시작, 끝, 페이드인, 페이드아웃)]`, `cards_at(t)`. 문장·오프닝·엔딩은 예전과 똑같이 카드 1장 | `make_video_full.py`의 `Scene` 클래스 |
> | **배경 2장**: `ep05_golf_real.jpg`(대표님 촬영, 1080x1440 세로) → 오프닝·도입부·9~17번·엔딩, `ep05_clubhouse.jpg`(images 명령으로 생성) → 1~8번·18~20번. 배경 파일은 공용 `bg/`가 아니라 **이 폴더**에 있고, `bg_path()`가 이 폴더를 먼저 본다 | `sentences.py`의 `BG`·`BG_CROP`, `make_video_full.py`의 `bg_path()` |
> | 오프닝·엔딩 문구, 썸네일(`ep05_thumb.png` — 대표님 사진 + 왼쪽 정렬 글씨), 검증 파일명(`ep05_japan_travel_20.mp4`, `chk_01_intro`) | `sentences.py`·`make_thumb.py`·`verify_full.py` |
> | **유튜브 메타 자동화**: `make_upload_meta.py` → `upload/ep05_meta.md`(제목·설명·챕터·태그). 도입부 음성 길이가 바뀌면 챕터 시각도 자동으로 다시 계산됨 | `make_upload_meta.py` |
> | **한 번에 실행**: `run_ep05_windows.bat` → ep05_intro.wav 확인 → 음성 합성 → 미리보기 → `render_all.py` → 업로드 메타 | `run_ep05_windows.bat` |
>
> 결과(임시 AI 도입부 기준): **245.74초 · 7372프레임 · 4분 6초**. 도입부 25.57초 + 20문장.
> 3~3.5분 규격보다 긴 이유는 ① 도입부 25초 ② 골프 문장이 EP03보다 길어서. 도입부를 빼면 3분 40초.
> 미리보기 23장면·도입부 자막 5토막·썸네일 눈으로 확인, 앞 30초 렌더+먹싱 시험에서 첫 발화 3.10초(정상).

# 클전무(노트북 클로드) 인수인계 — 5060 일본 자유여행 영상 제작 틀

> ## EP04 「5060 일본 교통·전철·택시 실전 20문장」 — `ep04-full/`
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
> 클라우드 작업 공간에는 edge-tts가 없어 **음성 합성·본 렌더는 노트북에서** 진행합니다.
> (EP05는 피클 작업 공간에도 edge-tts가 있어 음성·미리보기·30초 시험 렌더까지 확인했습니다.)

> ## EP03 「5060 일본 식당·이자카야 실전 20문장」 — `ep03-full/`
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

> ## EP02 「5060 일본 온천·료칸 실전 20문장」 — `ep02-full/`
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

---

## 1. 저장소에 있는 것 / 없는 것

| 있는 것 | 설명 |
|---|---|
| `sentences.py` | **20문장 데이터 + 카테고리 + 배경 배치** — 문장을 고칠 때는 여기만 고칩니다 |
| `synth_audio.py` | edge-tts 음성 합성 → 무음 트리밍 → RMS 정규화 → `audio/full_audio.wav` |
| `make_video_full.py` | 카드 글자 레이어 + Ken Burns 배경 + 구간 렌더(무음 mp4) |
| `make_thumb.py` | 썸네일 1280x720 |
| `verify_full.py` | 규격·프레임 수·디코드 오류·오디오 시작점 검증 + 확인 프레임 |
| `README.md` | 편별 상세 기록(스타일·타임라인·검증값) |
| `bg/*.png` 또는 이 폴더의 사진 | 배경 이미지 — **꼭 필요합니다. 지우지 마세요** |

| 저장소에 **없는** 것 | 이유 |
|---|---|
| `ep05_japan_travel_20.mp4`, `upload/` | 100MB 넘는 원본·업로드용 사본 — 용량 때문에 저장소에 올리지 않았습니다(다시 렌더하면 나옵니다) |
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

---

## 3. 폰트 — Windows/Mac에서 자동으로 찾습니다

원래 코드는 피클 서버의 Linux 폰트 경로(`/usr/share/fonts/...`)가 박혀 있었습니다.
**후보 목록에서 실제로 있는 첫 파일을 고르는 방식**이라 Windows·Mac에서도 그대로 돌아갑니다.

| OS | 한글 폰트 (1순위부터) | 일본어 폰트 (1순위부터) |
|---|---|---|
| Linux(피클) | `pickle-hwp/NotoSansCJKkr-Regular.otf` → Noto CJK → 나눔고딕 | `ipafont-gothic/ipag.ttf` → Noto CJK |
| **Windows 10/11** | `C:/Windows/Fonts/malgunbd.ttf`(맑은 고딕 Bold) → `malgun.ttf` → `gulim.ttc` | `C:/Windows/Fonts/msgothic.ttc`(MS 고딕) → `YuGothR.ttc` → `meiryo.ttc` |
| **macOS** | `/System/Library/Fonts/AppleSDGothicNeo.ttc` → `AppleGothic.ttf` | `ヒラギノ角ゴシック W6.ttc` → `W3.ttc` → Arial Unicode |

- 못 찾으면 `[폰트 없음] ...` 안내를 띄우고 멈춥니다(엉뚱한 글씨로 영상이 나오지 않게).
- ⚠️ **한글 폴더 경로 주의:** `C:\Users\김성수\...`처럼 한글·공백이 있으면 PIL이 폰트를 못 여는 경우가 있습니다.
  되도록 `C:\work\japan-travel` 같은 **영문·공백 없는 경로**에 두고 작업하세요.

---

## 4. 다음 편(EP06) 만드는 순서 — 복사·붙여넣기용

```bash
# 1) 폴더 복사
xcopy /E /I ep05-full ep06-full        (Windows)   |   cp -r ep05-full ep06-full   (Mac)
cd ep06-full

# 2) sentences.py만 고친다 (SENTENCES·TIPS·BG, 도입부가 필요 없으면 INTRO_* 와 plan()의 intro 장면을 뺀다)
# 3) 배경 사진은 이 폴더에 두거나 youtube-japan-travel/bg/ 에 넣는다

# 4) 음성 → 미리보기(frames\preview_*.png 눈으로 확인) → 렌더 → 업로드 메타
python synth_audio.py
python make_video_full.py --preview
python render_all.py
python make_upload_meta.py
```

- 파일 이름은 `render_all.py`의 `OUT`, `make_thumb.py`의 `OUT`, `verify_full.py`의 `MP4`에서 바꿉니다.
- `run_ep0X_windows.bat`도 함께 복사해 이름만 바꾸면 더블클릭으로 끝납니다.
