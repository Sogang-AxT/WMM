"""검수 완료된 1,830개 조합을 MariaDB에 한 트랜잭션으로 등록한다."""

import argparse
import json
import os
from pathlib import Path

from compatibility import pair_manifest, validate_rule_record
from day_pillar import pair_key
from message_policy import validation_issues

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


def load_approved(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    keys = set()
    for row in rows:
        validate_rule_record(row)
        key = pair_key(row["first"], row["second"])
        if key != (row["pillar_a"], row["pillar_b"]) or key in keys:
            raise ValueError("잘못되었거나 중복된 조합 키입니다.")
        keys.add(key)
        score = row.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
            raise ValueError("점수는 0~100이어야 합니다.")
        if row.get("approved") is not True:
            raise ValueError("검수 승인되지 않은 문장이 있습니다.")
        if not isinstance(row.get("message"), str) or not 1 <= len(row["message"].strip()) <= 120:
            raise ValueError("문장은 1~120자이어야 합니다.")
        issues = validation_issues(row["message"])
        if issues:
            raise ValueError(f"문장 검수 조건에 맞지 않습니다: {', '.join(issues)}")
        if not row.get("rule_version") or row["rule_version"] == "pending" or len(row["rule_version"]) > 64:
            raise ValueError("확정된 규칙 버전이 필요합니다.")
        if not row.get("model_revision") or len(row["model_revision"]) > 128:
            raise ValueError("모델 버전이 필요합니다.")
    expected = {(row["pillar_a"], row["pillar_b"]) for row in pair_manifest()}
    if keys != expected:
        raise ValueError("전체 1,830개 조합이 필요합니다.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    rows = load_approved(args.input)
    connection = connect()
    try:
        cursor = connection.cursor()
        try:
            cursor.executemany(
                "INSERT INTO compatibility_results "
                "(pillar_a, pillar_b, score, message, rule_version, model_revision, approved) "
                "VALUES (?, ?, ?, ?, ?, ?, 1)",
                [(r["pillar_a"], r["pillar_b"], r["score"], r["message"],
                  r["rule_version"], r["model_revision"]) for r in rows],
            )
            connection.commit()
        finally:
            cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
    print("1,830개 결과 등록 완료")


if __name__ == "__main__":
    main()
