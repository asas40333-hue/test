# youtube-japan-travel — 5060 일본 자유여행 영상 제작 틀

피클이 만든 유튜브 「5060 일본 자유여행」 시리즈의 제작 틀 모음입니다.

| 폴더 | 내용 |
|---|---|
| `ep01-full/` | EP01 「첫날 필수 회화 20문장 (공항·이동·호텔)」 제작 틀 — 문장 데이터·음성 합성·영상·썸네일·검증 스크립트 + 배경 5장 |
| `ep02-full/` | EP02 「온천·료칸 실전 20문장」 — 카드 하단 💡 한 줄 팁, 일본어 천천히(-15%)·실제 속도(+0%) |
| `ep03-full/` | EP03 「식당·이자카야 실전 20문장」 — EP02 틀 복사, 공용 배경 `bg/`의 이자카야 골목·식당 카운터 사용 |
| `ep04-full/` | EP04 「교통·전철·택시 실전 20문장」 — 해 질 녘 역 승강장·역 앞 택시 배경, `render_all.py`·`run_ep04_windows.bat` 한 번에 실행 |
| `ep05-full/` | EP05 「일본 골프장·클럽하우스 실전 20문장」 — 대표님 촬영 사진 배경, **도입부 15초 내레이션(`ep05_intro.wav` 자동 인식 = 복제 목소리)**, 썸네일·유튜브 메타 자동 생성 |
| `ep06-full/` | EP06 「쇼핑·편의점·드럭스토어 실전 20문장」 — 편의점·드럭스토어·기념품·면세, EP01~05와 중복 없음. 배경 2장은 `make_bg.py`로 그림, 업로드 메타 자동 생성 |
| `ep05-shorts/` | EP05 세로 쇼츠 「일본 골프장 3문장」(1080×1920 · 31.3초 · BGM 없음) |
| `ep06-shorts/` | EP06 세로 쇼츠 「일본 쇼핑 3문장」(편의점·드럭스토어·포장 · 1080×1920 · 약 30초 · BGM 없음) — 업로드 문구 초안은 폴더 README |
| `bg/` | 여러 편이 같이 쓰는 공용 배경 (`bg_izakaya_alley.png`, `bg_japanese_counter.png`, `bg_japan_train_station.png`, `bg_japan_taxi_street.png`, `bg_drugstore_aisle.png`, `bg_shopping_street_night.png`) |

**노트북(Windows/Mac)에서 이어서 만드는 방법은 [`ep01-full/README_CLAUDE.md`](ep01-full/README_CLAUDE.md)를 먼저 읽어 주세요.**

- 영상(.mp4)·음성(.wav/.mp3)·중간 산출물(`audio/` `cards/` `frames/` `seg/` `upload/`)은 저장소에 올리지 않습니다.
  `.gitignore`가 자동으로 막아 주며, 스크립트를 실행하면 다시 만들어집니다.
- 1편 결과물: https://youtu.be/wXyQ9mgynMA
