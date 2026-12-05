# EP02 쇼츠 — 「도덕경 33장 · 자승자강」 (28초 · 1080×1920)

노자 《도덕경》 제33장 「勝人者有力 自勝者強」을 골프·바둑에 빗댄 2편입니다.
`ep01-shorts/`를 복사해 대본·화면 글자만 바꿨고, 채널 톤(수묵 산수화·한지 패널·SunHi +0%·문장 사이 1.6초·27~28초)은 그대로입니다.
결과물: 렌더·검증 완료(2026-12-05). 업로드는 대표님 확인 후 **비공개**로.

## 파일

| 파일 | 역할 |
|---|---|
| `synth_audio.py` | 문장별 edge-tts 합성(`ko-KR-SunHiNeural` **+0%**) → 무음 트림 → 여백 배치 → `audio/shorts_audio.wav`, `audio_plan.json` |
| `make_shorts.py` | 배경 크롭·한지 질감·자막 카드·Ken Burns 렌더 → mp4 먹싱 (`--preview` / `--still 12.0` / `--render`) |
| `verify_shorts.py` | 완성본 검증(프레임·디코드·낭독 구간·침묵) + 확인용 프레임·연락 시트 |
| `audio_plan.json` | 2편 장면 계획(낭독 길이 실측값). `make_shorts.py`가 이 값을 읽어 렌더 |
| `script.md` | 대본·화면 글자 표, EP02에서 고친 코드(한자 보조 폰트) |
| `bg/sancheck_banner.png` | 수묵화풍 산수화 원본 — 1편과 같은 그림 |

영상(.mp4)·음성(.wav/.mp3)·`audio/` `cards/` `frames/` `verify/`는 `.gitignore`로 제외됩니다.

## 만들기

```bat
python synth_audio.py
python make_shorts.py --preview
python make_shorts.py --render --out sancheck_ep02_shorts_28s.mp4
python verify_shorts.py sancheck_ep02_shorts_28s.mp4 --plan audio_plan.json
```

## 규격 (2편 실측, Windows 노트북 렌더)

| 항목 | 값 |
|---|---|
| 해상도 / fps | 1080×1920 (9:16) / 30fps |
| 길이 | **27.800초 (834프레임)** |
| 코덱 | H.264 High(yuv420p) 3,723kb/s + AAC 44.1kHz 스테레오, faststart |
| 용량 | 13.39MB |
| 내레이션 | `ko-KR-SunHiNeural`, rate **+0%** — 6문장 3.468 / 1.993 / 2.382 / 2.802 / 3.226 / 3.153초 |
| 문장 사이 침묵 | 1.60초 (tail 0.65 + lead 0.95) |
| 오프닝 여백 / 마무리 여운 | 0.90초 / 1.877초 |
| 검증 | 디코드 오류 0줄 · 낭독 6구간 감지 · 시작 차이 +0.03~+0.06초 · **결과: 통과** |

## 업로드용 초안

- 제목: `노자 도덕경 33장 자승자강 | 골프와 바둑, 결국 나와의 싸움 #shorts`
- 설명:
  ```
  남을 이기는 사람은 힘이 있고,
  자신을 이기는 사람이 진정 강하다.

  골프는 동반자보다 내 마음과 싸우고,
  바둑도 상대 수보다 내 조급함을 먼저 봅니다.

  오늘 하루, 나 자신에게 먼저 이겨 보세요.

  바둑·골프·도덕경 산책 — 노자 《도덕경》 제33장
  ```
- 태그: `도덕경, 자승자강, 노자, 바둑, 골프, 인생지혜, 명상, 5060, 쇼츠`
- BGM은 영상에 넣지 않고 유튜브 스튜디오 편집기에서 추가합니다.
