# youtube-japan-travel — 5060 일본 자유여행 영상 제작 틀

피클이 만든 유튜브 「5060 일본 자유여행」 시리즈의 제작 틀 모음입니다.

| 폴더 | 내용 |
|---|---|
| `ep01-full/` | EP01 「첫날 필수 회화 20문장 (공항·이동·호텔)」 제작 틀 — 문장 데이터·음성 합성·영상·썸네일·검증 스크립트 + 배경 5장 |
| `ep02-full/` | EP02 「온천·료칸 실전 20문장」 — 카드 하단 💡 한 줄 팁, 일본어 천천히(-15%)·실제 속도(+0%) |
| `ep03-full/` | EP03 「식당·이자카야 실전 20문장」 — EP02 틀 복사, 공용 배경 `bg/`의 이자카야 골목·식당 카운터 사용 |
| `bg/` | 여러 편이 같이 쓰는 공용 배경 (`bg_izakaya_alley.png`, `bg_japanese_counter.png`) |

**노트북(Windows/Mac)에서 이어서 만드는 방법은 [`ep01-full/README_CLAUDE.md`](ep01-full/README_CLAUDE.md)를 먼저 읽어 주세요.**

- 영상(.mp4)·음성(.wav/.mp3)·중간 산출물(`audio/` `cards/` `frames/` `seg/` `upload/`)은 저장소에 올리지 않습니다.
  `.gitignore`가 자동으로 막아 주며, 스크립트를 실행하면 다시 만들어집니다.
- 1편 결과물: https://youtu.be/wXyQ9mgynMA
