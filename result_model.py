from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    first: str
    second: str
    score: float
    message: str
    demo: bool = False

    def __post_init__(self):
        if not 0 <= self.score <= 100:
            raise ValueError("점수는 0~100이어야 합니다.")
        if not self.message.strip():
            raise ValueError("결과 문장은 비어 있을 수 없습니다.")
