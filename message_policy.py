"""전시 문장 검수 보조. 자동 통과가 긍정적인 내용의 보증은 아니다."""

import re

PROMPT_VERSION = "warm-one-sentence-v1"
STYLE_EXAMPLES = (
    "서로 다른 속도로 걸어도 같은 곳에 도착할 수 있습니다.",
    "작은 응원이 모이면 두 사람의 하루는 조금 더 빛납니다.",
    "서로의 색을 존중할 때 함께 그리는 풍경은 더 다채로워집니다.",
)
SYSTEM = """학회 체험 부스에 함께 온 두 사람에게 선물할 따뜻한 문장을 작성하세요.
목표는 두 사람 모두 기분 좋게 웃으며 돌아가는 것입니다.
제공된 긍정적인 관계 주제를 반영하세요. 서로 다른 점은 장점, 존중, 발견으로 표현하세요.
친구, 동료, 가족도 참여하므로 연인, 결혼, 성별을 가정하지 마세요.
충고, 경고, 부정적 평가, 단점 지적, 불행이나 이별의 예측은 쓰지 마세요.
좋은 미래도 반드시 이루어진다고 보장하지 말고 가능성과 응원을 표현하세요.
사주 전문용어, 한자, 점수, 순위, 제목, 따옴표, 해설 없이 한국어 한 문장만 출력하세요.
공백 포함 25~60자, 따뜻하고 여운 있는 존댓말, 마침표 하나로 끝내세요.
아래 예시는 문체만 참고하고 그대로 복제하지 마세요.
""" + "\n".join("문체 예시: " + example for example in STYLE_EXAMPLES)

# 띄어쓰기/구두점 변형도 검사. 부정문 속 언급도 보수적으로 검수 대상으로 삼는다.
DISALLOWED = (
    "최악", "악연", "상극", "불화", "불행", "불길", "파국", "저주", "재앙",
    "이별", "헤어", "안맞", "맞지않", "조심", "위험", "단점", "부족", "갈등",
    "노력해야", "반드시", "무조건", "틀림없이", "절대로", "평생",
    "결혼", "연인", "남편", "아내", "속궁합",
)


def validation_issues(message: str) -> list[str]:
    issues = []
    if not 25 <= len(message) <= 60:
        issues.append("length")
    if message.count(".") != 1 or not message.endswith(".") or any(c in message for c in "\n\r!?…"):
        issues.append("sentence_format")
    if any(not ("가" <= c <= "힣" or c in " ,.") for c in message):
        issues.append("unexpected_characters")
    if not message.endswith(("니다.", "요.")):
        issues.append("polite_ending")
    compact = re.sub(r"[\s\W_]", "", message)
    if any(word in compact for word in DISALLOWED):
        issues.append("tone_or_relationship_assumption")
    if message in STYLE_EXAMPLES:
        issues.append("copied_style_example")
    return issues
