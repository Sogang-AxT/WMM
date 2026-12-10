"""양력 날짜의 일진. 출생시각 없이 입력 날짜(자정 경계)를 그대로 사용한다."""

from datetime import date

STEMS = "갑을병정무기경신임계"
BRANCHES = "자축인묘진사오미신유술해"
PILLARS = tuple(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
# KASI 2000년 월력요항, 각월 1일의 일진: 2000-01-01 = 무오.
# https://www.kasi.re.kr/publication/post/newsMaterial/2008
ANCHOR = date(2000, 1, 1)


def calculate_day_pillar(value: str) -> str:
    """YYYY-MM-DD 양력 생일. 전시 입력 범위는 1900년부터 오늘까지."""
    if len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise ValueError("생년월일은 YYYY-MM-DD 형식이어야 합니다.")
    birthday = date.fromisoformat(value)
    if not date(1900, 1, 1) <= birthday <= date.today():
        raise ValueError("생년월일은 1900-01-01부터 오늘까지 입력할 수 있습니다.")
    return PILLARS[(PILLARS.index("무오") + (birthday - ANCHOR).days) % 60]


def pair_key(first: str, second: str) -> tuple[int, int]:
    """갑자=0, 계해=59. 입력 순서에 관계없이 동일한 DB 키."""
    try:
        a, b = PILLARS.index(first), PILLARS.index(second)
    except ValueError as exc:
        raise ValueError("유효한 60갑자 일주를 입력해야 합니다.") from exc
    return min(a, b), max(a, b)
