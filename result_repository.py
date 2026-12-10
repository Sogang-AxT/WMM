"""로컬 MariaDB의 검수 완료 결과만 읽는다. 모델 추론은 실행하지 않는다."""

import os

from compatibility import RULE_VERSION, describe_pair
from day_pillar import calculate_day_pillar, pair_key
from message_policy import validation_issues
from result_model import Result


def connect():
    import mariadb

    return mariadb.connect(
        host=os.environ.get("WMM_DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("WMM_DB_PORT", "3306")),
        user=os.environ["WMM_DB_USER"],
        password=os.environ["WMM_DB_PASSWORD"],
        database=os.environ.get("WMM_DB_NAME", "wmm"),
        connect_timeout=5,
    )


def lookup_result(first: str, second: str, *, connection_factory=connect) -> Result:
    key = pair_key(first, second)
    connection = connection_factory()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                "SELECT score, message FROM compatibility_results "
                "WHERE pillar_a = ? AND pillar_b = ? AND approved = 1 AND rule_version = ?",
                (*key, RULE_VERSION),
            )
            row = cursor.fetchone()
        finally:
            cursor.close()
    finally:
        connection.close()
    if row is None:
        raise LookupError(f"{first}·{second}의 검수 완료 결과가 없습니다.")
    if float(row[0]) != describe_pair(first, second)["score"] or validation_issues(row[1]):
        raise ValueError("DB 결과가 현재 전시용 점수·문장 규칙과 일치하지 않습니다.")
    return Result(first, second, float(row[0]), row[1])


def result_for_birthdays(first: str, second: str) -> Result:
    return lookup_result(calculate_day_pillar(first), calculate_day_pillar(second))
