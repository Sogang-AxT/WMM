"""전시 앱이 사용하는 일주별 동물 이미지와 궁합 조회."""

from pathlib import Path

from compatibility import describe_pair
from day_pillar import BRANCHES, STEMS, PILLARS, calculate_day_pillar
from result_model import Result

ASSETS = Path(__file__).resolve().parent / "assets"
ANIMAL_NAMES = dict(zip(BRANCHES, "쥐 소 호랑이 토끼 용 뱀 말 양 원숭이 닭 개 돼지".split()))
STEM_COLORS = dict(zip(STEMS, ("푸른", "푸른", "붉은", "붉은", "노란", "노란", "흰", "흰", "검은", "검은")))
ANIMAL_IMAGES = {
    pillar: ASSETS / "animals" / f"{STEM_COLORS[pillar[0]]} {ANIMAL_NAMES[pillar[1]]}.png"
    for pillar in PILLARS
}
ADVICE = {
    "same": "닮은 점 하나를 찾아 서로에게 말해 보거라.",
    "generating": "오늘은 서로의 장점을 하나씩 칭찬해 보거라.",
    "controlling": "서로 다른 점에서 배운 것을 이야기해 보거라.",
}


def lookup_result(first: str, second: str) -> Result:
    relation = describe_pair(first, second)
    return Result(first, second, relation["score"], ADVICE[relation["stem_relation"]])


def result_for_birthdays(first: str, second: str) -> Result:
    return lookup_result(calculate_day_pillar(first), calculate_day_pillar(second))
