# EP06 본편 — 5060 일본 자유여행 · 쇼핑·편의점·드럭스토어 실전 20문장 (편의점 · 드럭스토어 · 기념품·옷 가게 · 포장·면세·배송)

> 이 폴더는 `ep04-full/`을 복사해 만들었습니다. 바뀐 점은 [`README_CLAUDE.md`](README_CLAUDE.md) 맨 위에 있습니다.
> 노트북에서 `run_ep06_windows.bat`을 더블클릭하면 `ep06_japan_travel_20.mp4`·`ep06_thumb.png`·`upload/ep06_meta.md`(제목·설명·챕터·태그)가 만들어집니다.

## EP01~EP05와 겹치지 않게 고른 20문장

| 구간 | 문장 |
|---|---|
| 1~5 편의점 | 이거 데워 주세요 · 봉투는 필요 없어요 · 젓가락 두 개 주세요 · 포인트 카드는 없어요 · 커피는 어디서 내려요? |
| 6~10 드럭스토어 | 감기약 있나요? · 파스는 어디에 있어요? · 하루에 몇 번 먹어요? · 이거랑 같은 거 있나요? · 면세 되나요? |
| 11~16 기념품·옷 가게 | 그냥 구경하는 거예요 · 다른 색깔 있나요? · 좀 더 큰 사이즈 있나요? · 입어 봐도 돼요? · 맛 좀 봐도 돼요? · 유통기한이 언제까지예요? |
| 17~20 포장·면세·배송 | 여권 여기 있습니다 · 선물용으로 포장해 주세요 · 비행기에 들고 타도 되나요? · 한국으로 보낼 수 있나요? |

앞 편 100문장(합본 `compilation-100/` 포함)과 같은 문장은 하나도 없습니다. 「얼마예요?」「카드 되나요?」「영수증 주세요」「이걸로 할게요」「이건 뭔가요?」처럼 이미 나온 말은 일부러 뺐습니다.

---

# EP04 본편 — 5060 일본 자유여행 · 교통·전철·택시 실전 20문장 (전철·기차 · 택시 · 버스)

> 이 폴더는 `ep03-full/`을 복사해 만들었습니다. EP04에서 바뀐 점은 [`README_CLAUDE.md`](README_CLAUDE.md) 맨 위에 있습니다.
> 노트북에서 `run_ep04_windows.bat`을 실행하면 `ep04_japan_travel_20.mp4`·`ep04_thumb.png`가 만들어집니다. 아래는 EP03 기준 기록입니다.

---

# EP03 본편 — 5060 일본 자유여행 · 식당·이자카야 실전 20문장 (입장 · 주문 · 이자카야 · 계산)

> 이 폴더는 `ep02-full/`을 복사해 만들었습니다. EP03에서 바뀐 점과 결과값은 [`README_CLAUDE.md`](README_CLAUDE.md) 맨 위에 있습니다.
> 아래는 원본 틀(EP01) 기준 설명으로, 스타일·재생성 순서는 그대로 따릅니다.

## EP03 산출물

| 파일 | 규격 |
|---|---|
| `ep03_japan_travel_20.mp4` | 1920x1080 · 30fps · H.264(High, yuv420p, 4123kb/s) + AAC 44.1kHz 스테레오 · **3분 11.46초** · 5744프레임 · 101.4MB · faststart · 디코드 오류 0건 |
| `ep03_thumb.png` | 1280x720 — 밤 이자카야 골목 + 「식당·이자카야 실전 20문장!」 |

## EP03 재생성 (구간 4개)

```bash
python synth_audio.py
python make_video_full.py --from 0    --to 1436 --out seg/seg0.mp4
python make_video_full.py --from 1436 --to 2872 --out seg/seg1.mp4
python make_video_full.py --from 2872 --to 4308 --out seg/seg2.mp4
python make_video_full.py --from 4308 --to 5744 --out seg/seg3.mp4
ffmpeg -y -f concat -safe 0 -i seg/list.txt -c:v copy -fps_mode passthrough -an seg/vcat.mp4
ffmpeg -y -i seg/vcat.mp4 -i audio/full_audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart ep03_japan_travel_20.mp4
python make_thumb.py
python verify_full.py
```

---

# EP01 본편 — 5060 일본 자유여행 · 첫날 필수 회화 20문장 (공항 · 이동 · 호텔)

> **노트북(Windows/Mac)에서 2편을 이어서 만들 때는 [`README_CLAUDE.md`](README_CLAUDE.md)를 먼저 읽어 주세요.**
> 설치(`pip install edge-tts imageio-ffmpeg pillow numpy`), 폰트 자동 폴백(Windows 맑은 고딕·MS 고딕 / Mac),
> 폴더 복사 → `sentences.py` 수정 → 음성 → 구간 렌더 → 검증 순서가 그림처럼 정리되어 있습니다.

## 산출물

| 파일 | 규격 |
|---|---|
| `ep01_japan_travel_20.mp4` (사본 `downloads/ep01_japan_travel_20.mp4`) | 1920x1080 · 30fps · H.264(High, yuv420p, 4309kb/s) + AAC 44.1kHz 스테레오 192k · **3분 22.43초** · 6073프레임 · 112.0MB · faststart · md5 `238f79a697040ef6d5ae10e04ad77aee` (본편·사본 동일) |
| `ep01_thumb.png` (사본 `downloads/ep01_thumb.png`) | 1280x720 · 972KB |

## v3 스타일 계승 (ep01-test/make_video_v3.py 그대로)

- **가운데 패널·화면 스크림·비네트 없음** — 배경 원본 색감 유지. 글자만 두꺼운 검은 외곽선(한국어 7px / 일본어 9px / 발음 6px) + 두 겹 그림자(넓은 blur + 가까운 blur)로 띄움
- 글자 묶음은 아래쪽(번호 배지 452 → 발음 848), 좌우 여백 200px
- 상단 고정 크롬: `● 5060 일본 자유여행` 배지 + `n / 20` 금색 진행 바
- 숫자 배지·진행 바는 그림자만, 카테고리 칩(`[공항 · 입국]` 등)은 면 없이 금색 테두리만
- Ken Burns 줌인 1.0→1.06(장면마다 팬 방향 교대) · 배경 0.55초 디졸브 · 글자 0.24초 페이드아웃 / 0.30초 페이드인
- 예외: **첫 장면(오프닝)은 페이드인 없이 첫 프레임부터 제목**, **마지막 장면(엔딩)은 끝까지 유지**(페이드아웃 없음)
- 오디오: `ko-KR-SunHiNeural` 1회 → 0.6초 → `ja-JP-NanamiNeural`(-15%) 1회 → 0.8초 → 같은 일본어 1회 → 1.0초 + 카드 여유 **1.9초**
  edge-tts mp3 앞뒤 무음을 잘라내고 두 목소리를 RMS -20dBFS로 정규화 (앞 0.05초 여유는 남겨 말소리 시작이 장면 시작 +0.05초)

## 배경 5장 (카테고리별 순환)

| 파일 | 쓰인 구간 |
|---|---|
| `bg/bg_airport_sunset.png` (기존) | 오프닝, 1~3 |
| `bg/bg_plane_window.png` (기존) | 4~6 — 기내 창밖(화장실·물·와이파이) |
| `bg/bg_kyushu_dusk.png` (기존) | 7~10(택시·마을), 18(온천), 엔딩 |
| `bg/bg_japan_train.png` (**신규 생성**) | 11~13 — 일본 시골 전철역 노을 |
| `bg/bg_japan_hotel.png` (**신규 생성**) | 14~17, 19~20 — 료칸 로비 |

## 타임라인

| 구간 | 시작 | 내용 |
|---|---|---|
| 오프닝 | 0.00 | 첫날 필수 회화 20문장 · 공항 · 이동 · 호텔 (3.00s) |
| 01 | 3.00 | 관광하러 왔습니다. / 観光です。 / 칸코- 데스 |
| 02 | 10.78 | 9박 10일입니다. / 9泊10日です。 / 큐-하쿠 토-카 데스 |
| 03 | 19.47 | 신고할 물건은 없습니다. / 申告するものはありません。 / 신코쿠스루 모노와 아리마센 |
| 04 | 30.09 | 화장실은 어디인가요? / トイレはどこですか。 / 토이레와 도코데스카 |
| 05 | 39.23 | 물 좀 주세요. / お水をお願いします。 / 오미즈오 오네가이시마스 |
| 06 | 48.12 | 와이파이 비밀번호가 뭐예요? / Wi-Fiのパスワードは何ですか。 / 와이파이노 파스와-도와 난데스카 |
| 07 | 59.69 | 이 주소로 가 주세요. / この住所までお願いします。 / 코노 쥬-쇼마데 오네가이시마스 |
| 08 | 69.87 | 여기서 내려 주세요. / ここで降ろしてください。 / 코코데 오로시테 쿠다사이 |
| 09 | 79.05 | 얼마인가요? / いくらですか。 / 이쿠라데스카 |
| 10 | 86.85 | 카드로 계산할게요. / カードでお願いします。 / 카-도데 오네가이시마스 |
| 11 | 96.01 | 역은 어디에 있나요? / 駅はどこにありますか。 / 에키와 도코니 아리마스카 |
| 12 | 105.74 | 이 열차가 하카타역에 가나요? / この電車は博多駅に行きますか。 / 코노 덴샤와 하카타에키니 이키마스카 |
| 13 | 118.26 | 영수증 주세요. / 領収書をください。 / 료-슈-쇼오 쿠다사이 |
| 14 | 127.04 | 예약한 김입니다. / 予約したキムです。 / 요야쿠시타 키무 데스 |
| 15 | 135.97 | 체크인 부탁합니다. / チェックインをお願いします。 / 첵쿠인오 오네가이시마스 |
| 16 | 145.84 | 짐을 좀 맡겨도 될까요? / 荷物を預かってもらえますか。 / 니모츠오 아즈캇테 모라에마스카 |
| 17 | 156.83 | 조식은 몇 시부터인가요? / 朝食は何時からですか。 / 쵸-쇼쿠와 난지카라데스카 |
| 18 | 166.95 | 온천은 몇 시까지 이용할 수 있나요? / 温泉は何時まで入れますか。 / 온센와 난지마데 하이레마스카 |
| 19 | 178.46 | 수건 한 장 더 주세요. / タオルをもう一枚お願いします。 / 타오루오 모- 이치마이 오네가이시마스 |
| 20 | 189.47 | 체크아웃 부탁합니다. / チェックアウトをお願いします。 / 첵쿠아우토오 오네가이시마스 |
| 엔딩 | 199.43 | 시청해 주셔서 감사합니다 · 다음 편에서 만나요 (3.00s) |

장면 길이는 한국어·일본어 실측 길이로 계산되어 7.8~12.5초 사이에서 달라진다(합계 202.43초).

## 파일

- `sentences.py` — 20문장·카테고리·배경 배치 데이터 (고칠 때 여기만)
- `synth_audio.py` — edge-tts 합성 + 무음 트리밍/RMS 정규화 + `audio/full_audio.wav` (`--force`로 재합성)
- `make_video_full.py` — 카드/영상 생성. `--preview`(장면 미리보기 PNG) · `--still 12.0` · `--from N --to M --out segX.mp4`(프레임 구간 무음 렌더)
- `make_thumb.py` — 썸네일 1280x720
- `verify_full.py` — 규격·프레임 수·전체 디코드 오류·오디오 시작점·확인 프레임 22장 + 연락 시트
- `audio/` — 문장별 mp3/wav·무음 조각·합친 오디오, `cards/` — 장면별 글자/크롬 레이어, `frames/` — 확인 프레임·`ep01_full_contact_sheet.png`
- `seg/seg0~3.mp4` — 4개 구간 무음 렌더(프레임 0-1600 / 1600-3100 / 3100-4600 / 4600-6073)

## 재생성 (약 12분)

> Windows에서는 `python3` 대신 `python`(또는 `py`)으로 실행하고, `mkdir -p seg` 대신 `mkdir seg`를 씁니다.

```bash
cd youtube-japan-travel/ep01-full
python3 synth_audio.py                        # 음성 (이미 있으면 건너뜀)
python3 make_video_full.py --from 0    --to 1600 --out seg/seg0.mp4
python3 make_video_full.py --from 1600 --to 3100 --out seg/seg1.mp4
python3 make_video_full.py --from 3100 --to 4600 --out seg/seg2.mp4
python3 make_video_full.py --from 4600 --to 6073 --out seg/seg3.mp4
# 세그먼트는 반드시 -fps_mode passthrough로 이어야 프레임이 빠지지 않는다 (기본값은 4프레임 유실)
ffmpeg -y -f concat -safe 0 -i seg/list.txt -c:v copy -fps_mode passthrough -an seg/vcat.mp4
ffmpeg -y -i seg/vcat.mp4 -i audio/full_audio.wav -map 0:v -map 1:a -c:v copy \
       -c:a aac -b:a 192k -ar 44100 -ac 2 -movflags +faststart ep01_japan_travel_20.mp4
python3 verify_full.py
```

`seg/list.txt`는 아래 4줄 그대로 적는다(경로 없이 파일명만, `file`과 작은따옴표 필요).

```
file 'seg0.mp4'
file 'seg1.mp4'
file 'seg2.mp4'
file 'seg3.mp4'
```

4개 입력을 한 번에 filter concat으로 묶으면
메모리 부족으로 디코더 오류가 나므로, concat 디먹서 + 무재인코딩 방식을 쓴다.

## 변경 이력

- **2026-12-04 · 14번 문장 수정 재합성**: 14번 한국어를 `예약한 김성수입니다.` → **`예약한 김입니다.`**로 고쳤다(일본어 `予約したキムです。`·한글 발음 `요야쿠시타 키무 데스`는 그대로). 14번 한국어 음성과 14번 카드만 다시 만들었고, 장면 14 길이가 9.324초 → 8.940초로 줄어 뒤 장면들이 -0.384초씩 당겨졌다. 앞부분(프레임 0~3100)은 그대로 두고 **seg2·seg3만 재렌더**한 뒤 concat·먹싱했다(seg0·seg1은 이전 파일 그대로 사용).

## 검증 결과 (2026-12-04 · 14번 수정판)

- 스트림: Video h264(High) yuv420p 1920x1080 30fps 4309kb/s / Audio aac(LC) 44100Hz stereo 107kb/s
- 길이 202.43초(영상 6073프레임) · 오디오 202.431초 · 112.0MB
- `ffmpeg -f null -` 전체 디코드 **오류 0건**
- 20문장 한국어 시작점이 각 장면 시작 +0.044~0.103초 (설계값 0.05초 머리 여유와 일치, 누적 밀림 없음). 장면 14 시작 127.035초 → 첫 발화 127.082초
- 오디오 첫 발화 3.052초, 마지막 발화 194.531초 (엔딩 3.0초 여유 정상)
- 장면 22컷 전부 눈으로 확인 — 14번이 `예약한 김입니다.`로 표시되고 글자 겹침·잘림·깨짐 없음 (`frames/ep01_full_contact_sheet.png`, `frames/chk_14_scene.png`)
- 14번 한국어 음성 길이 1.711초 → 1.320초로 줄어 짧아진 문장과 일치
- md5 `238f79a697040ef6d5ae10e04ad77aee` — `ep01_japan_travel_20.mp4`와 `downloads/ep01_japan_travel_20.mp4` 동일
