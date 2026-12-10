"""학회 데모용 일주 관계 규칙. 점수와 주제는 전시를 위한 창작 설계다."""

import argparse
import json
from itertools import combinations_with_replacement
from pathlib import Path

from day_pillar import PILLARS, pair_key

RULE_VERSION = "day-pillar-show-v1"
STEM_ELEMENTS = dict(zip("갑을병정무기경신임계", "목목화화토토금금수수"))
GENERATES = {frozenset(pair) for pair in ("목화", "화토", "토금", "금수", "수목")}
SIX_HARMONIES = {frozenset(pair) for pair in ("자축", "인해", "묘술", "진유", "사신", "오미")}
SIX_CLASHES = {frozenset(pair) for pair in ("자오", "축미", "인신", "묘유", "진술", "사해")}
STEM_POINTS = {"same": 5, "generating": 10, "controlling": -5}
BRANCH_POINTS = {"harmony": 15, "clash": -15, "other": 0}
STEM_TOPICS = {
    "same": "닮은 감각을 알아보며 편안한 공감과 웃음을 나누기",
    "generating": "서로의 장점을 북돋우며 함께 가능성을 넓혀 가기",
    "controlling": "서로 다른 장점으로 새로운 시야와 균형을 선물하기",
}
BRANCH_TOPICS = {
    "harmony": "작은 배려가 자연스러운 호흡과 든든한 응원으로 이어지기",
    "clash": "각자의 속도와 색깔을 존중하며 함께 새로운 즐거움을 발견하기",
    "other": "함께 나누는 작은 순간으로 둘만의 좋은 기억을 쌓아 가기",
}


def describe_pair(first: str, second: str) -> dict:
    a, b = pair_key(first, second)
    first, second = PILLARS[a], PILLARS[b]
    elements = STEM_ELEMENTS[first[0]], STEM_ELEMENTS[second[0]]
    if elements[0] == elements[1]:
        stem = "same"
    elif frozenset(elements) in GENERATES:
        stem = "generating"
    else:
        stem = "controlling"
    branches = frozenset((first[1], second[1]))
    branch = "harmony" if branches in SIX_HARMONIES else "clash" if branches in SIX_CLASHES else "other"
    raw_score = max(50, min(95, 70 + STEM_POINTS[stem] + BRANCH_POINTS[branch]))
    # 50..95 -> 80..98. 원래 순서를 유지하면서 전시용 표시 범위를 조정한다.
    score = 80 + (raw_score - 50) * 2 // 5
    return {
        "pillar_a": a, "pillar_b": b, "first": first, "second": second,
        "raw_score": raw_score, "score": score, "rule_version": RULE_VERSION,
        "stem_relation": stem, "branch_relation": branch,
        "topic": STEM_TOPICS[stem] + "; " + BRANCH_TOPICS[branch],
    }


def validate_rule_record(row: dict) -> None:
    """다른 버전/수정된 점수나 주제를 모델 및 DB에 섞지 않는다."""
    expected = describe_pair(row["first"], row["second"])
    for field, value in expected.items():
        if row.get(field) != value or isinstance(row.get(field), bool):
            raise ValueError(f"{field} 값이 {RULE_VERSION} 규칙과 일치하지 않습니다.")


def pair_manifest():
    for a, b in combinations_with_replacement(range(60), 2):
        yield describe_pair(PILLARS[a], PILLARS[b])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="전시용 점수와 긍정적인 주제를 담은 1,830개 조합 저장")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as output:
        for row in pair_manifest():
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
