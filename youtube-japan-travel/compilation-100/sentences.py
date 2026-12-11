# -*- coding: utf-8 -*-
"""5060 일본 자유여행 · 합본 100문장 — EP01~EP05 20문장씩을 한 영상으로

문장·팁·배경은 각 편 폴더(ep01-full ~ ep05-full)의 sentences.py를 그대로 읽어 온다.
→ 각 편 문장을 고치면 합본에도 자동으로 반영된다. 여기서 따로 고칠 것은
  ① PARTS(편 제목) ② EP01_TIPS(1편에는 팁 줄이 없어 합본용으로 새로 씀) ③ 오프닝·엔딩 문구뿐이다.

SENTENCES 튜플: (합본 번호 1~100, 편 번호, 원래 번호, 카테고리, 한국어, 일본어, 발음)
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # youtube-japan-travel/
SHARED_BG = os.path.join(ROOT, "bg")

# (편 번호, 폴더, 화면 제목, 부제) — 편 시작 카드와 유튜브 챕터에 쓴다
PARTS = [
    (1, "ep01-full", "첫날 필수 회화", "공항 · 이동 · 호텔"),
    (2, "ep02-full", "온천 · 료칸", "도착 · 온천 · 가이세키 · 산책"),
    (3, "ep03-full", "식당 · 이자카야", "입장 · 주문 · 이자카야 · 계산"),
    (4, "ep04-full", "교통 · 전철 · 택시", "전철 · 기차 · 택시 · 버스"),
    (5, "ep05-full", "골프장 · 클럽하우스", "체크인 · 라커 · 카트 · 그늘집 · 정산"),
]

# EP01은 팁 줄이 생기기 전에 만든 편이라 합본에서만 새로 붙인다 (원래 번호 → 팁)
EP01_TIPS = {
    1:  "입국 심사에서 방문 목적을 물으면 이 한마디면 충분해요",
    2:  "숫자가 어려우면 귀국 항공권 화면을 함께 보여 주세요",
    3:  "세관 신고서는 비행기 안에서 미리 써 두면 빨라요",
    4:  "'トイレ(토이레)' 표지판은 그림으로도 붙어 있어요",
    5:  "식당 물은 보통 무료예요. 셀프 물통이 있는 곳도 많아요",
    6:  "가게 벽이나 계산대에 Wi-Fi 안내가 붙어 있는 곳이 많아요",
    7:  "주소는 일본어로 캡처해 두면 기사님께 바로 통해요",
    8:  "일본 택시 문은 자동이에요. 직접 열고 닫지 마세요",
    9:  "가격표의 '税込(제이코미)'는 세금 포함 가격이에요",
    10: "카드 단말기에 직접 꽂거나 대라고 하면 그대로 하세요",
    11: "역 표지판은 '駅(에키)' 글자를 찾으면 돼요",
    12: "열차 앞 전광판의 행선지 한자를 미리 사진으로 찍어 두세요",
    13: "택시·식당 모두 영수증은 이 한마디로 받을 수 있어요",
    14: "여권과 예약 확인 화면을 함께 내밀면 빨라요",
    15: "체크인은 보통 오후 3시부터, 일찍 오면 짐만 맡기세요",
    16: "체크아웃 뒤에도 프런트에 짐을 맡길 수 있어요",
    17: "조식 장소와 시간은 체크인 때 받는 안내지에 적혀 있어요",
    18: "대욕장은 남녀 탕이 시간마다 바뀌는 곳도 있어요",
    19: "료칸 수건은 작은 것(몸 씻는 용)과 큰 것이 따로 있어요",
    20: "방 열쇠를 프런트에 돌려주면 체크아웃 끝이에요",
}

OPENING_TITLE = "일본 여행 실전 회화 100문장"
OPENING_SUB = "공항 · 온천 · 식당 · 교통 · 골프장"
OPENING_LINE = "1편부터 5편까지 한 번에 — 틀어 놓고 따라 말해 보세요"
OPENING_NOTE = "5060 일본 자유여행 합본 · EP01 ~ EP05"

ENDING_TITLE = "100문장 완주, 수고하셨습니다"
ENDING_SUB = "즐거운 일본 여행 되세요"
ENDING_LINE = "구독과 좋아요는 큰 힘이 됩니다"
ENDING_NOTE = "5060 일본 자유여행 합본 · 공항 · 온천 · 식당 · 교통 · 골프장 100문장"

TOTAL = 100


def _load(folder):
    p = os.path.join(ROOT, folder, "sentences.py")
    spec = importlib.util.spec_from_file_location(f"sent_{folder.replace('-', '_')}", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _bg_file(folder, name):
    """배경 파일 실제 경로: 그 편 폴더 → 그 편의 bg/ → 공용 bg/ 순서로 찾는다."""
    for p in (os.path.join(ROOT, folder, name), os.path.join(ROOT, folder, "bg", name),
              os.path.join(SHARED_BG, name)):
        if os.path.exists(p):
            return p
    raise SystemExit(f"[배경 없음] {folder}의 {name}을 찾지 못했습니다")


SENTENCES = []     # (gno, ep, no, cat, ko, ja, pron)
TIPS = {}          # gno → 팁
BG = {}            # gno → 배경 실제 경로 (0: 오프닝, 99: 엔딩, ("part", ep): 편 시작 카드)
BG_CROP = {}       # 배경 실제 경로 → (x, y) 크롭 기준
SRC_AUDIO = {}     # gno → (그 편 폴더, 원래 번호) — 편 폴더에 만들어 둔 mp3를 재사용할 때

for ep, folder, title, sub in PARTS:
    m = _load(folder)
    tips = EP01_TIPS if ep == 1 else getattr(m, "TIPS", {})
    for row in m.SENTENCES:
        no, cat, ko, ja, pron = row[:5]
        gno = (ep - 1) * 20 + no
        SENTENCES.append((gno, ep, no, cat, ko, ja, pron))
        TIPS[gno] = tips.get(no)
        BG[gno] = _bg_file(folder, m.BG[no])
        SRC_AUDIO[gno] = (folder, no)
    BG[("part", ep)] = _bg_file(folder, m.BG[0])
    for name, xy in getattr(m, "BG_CROP", {}).items():
        try:
            BG_CROP[_bg_file(folder, name)] = xy
        except SystemExit:
            pass

BG[0] = BG[("part", 1)]       # 오프닝: 1편 오프닝 배경(공항 노을)
BG[99] = BG[("part", 5)]      # 엔딩: 5편 골프장 사진

assert len(SENTENCES) == TOTAL, len(SENTENCES)
assert [s[0] for s in SENTENCES] == list(range(1, TOTAL + 1))
