import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from compatibility import describe_pair, pair_manifest, RULE_VERSION
from day_pillar import PILLARS, calculate_day_pillar, pair_key
from generate_messages import build_messages, generate_candidate, load_inputs, select_rows
from import_results import load_approved
from message_policy import STYLE_EXAMPLES, validation_issues
from result_repository import lookup_result


class DataFlowTests(unittest.TestCase):
    def test_kasi_month_starts(self):
        # KASI 2000년 월력요항 각월 1일 일진 표와 대조(윤년 포함).
        expected = "무오 기축 무오 기축 기미 경인 경신 신묘 임술 임진 계해 계사".split()
        for month, pillar in enumerate(expected, 1):
            with self.subTest(month=month):
                self.assertEqual(calculate_day_pillar(f"2000-{month:02}-01"), pillar)

    def test_independent_library_examples(self):
        # usingsky/korean_lunar_calendar_py README의 양력 예시 일진.
        self.assertEqual(calculate_day_pillar("2017-06-24"), "임오")
        self.assertEqual(calculate_day_pillar("1956-03-03"), "기사")

    def test_bad_birthdays(self):
        for value in ("1900-02-29", "2001-02-29", "1899-12-31", "2999-01-01", "20000101"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate_day_pillar(value)

    def test_all_ordered_pairs_map_to_1830_rows(self):
        rows = list(pair_manifest())
        self.assertEqual(len(rows), 1830)
        self.assertEqual(len({(r["pillar_a"], r["pillar_b"]) for r in rows}), 1830)
        self.assertEqual(sum(r["pillar_a"] == r["pillar_b"] for r in rows), 60)
        for row in rows:
            self.assertEqual(pair_key(row["first"], row["second"]), pair_key(row["second"], row["first"]))

    def test_repository_preserves_display_order_and_closes(self):
        connection = Mock()
        cursor = connection.cursor.return_value
        cursor.fetchone.return_value = (80, "서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다.")
        result = lookup_result("경오", "갑자", connection_factory=lambda: connection)
        self.assertEqual((result.first, result.second), ("경오", "갑자"))
        self.assertEqual(cursor.execute.call_args.args[1], (*pair_key("갑자", "경오"), RULE_VERSION))
        self.assertIn("approved = 1", cursor.execute.call_args.args[0])
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_repository_rejects_invalid_display_data(self):
        for value in ((50, "서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다."),
                      (80, "최악의 궁합이므로 앞으로는 서로 조심해야 합니다.")):
            connection = Mock()
            connection.cursor.return_value.fetchone.return_value = value
            with self.assertRaises(ValueError):
                lookup_result("갑자", "경오", connection_factory=lambda: connection)
            connection.close.assert_called_once()

    def test_missing_result_and_query_error_close_connection(self):
        for error in (None, RuntimeError("query failed")):
            connection = Mock()
            cursor = connection.cursor.return_value
            cursor.fetchone.return_value = None
            cursor.execute.side_effect = error
            with self.assertRaises(LookupError if error is None else RuntimeError):
                lookup_result("갑자", "갑자", connection_factory=lambda: connection)
            cursor.close.assert_called_once()
            connection.close.assert_called_once()

    def test_generation_blocks_pending_rules(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "input.jsonl"
            path.write_text(json.dumps(dict(next(pair_manifest()), rule_version="pending")), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_inputs(path)

    def test_import_requires_complete_approved_unique_set(self):
        rows = [dict(r, message="서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다.",
                     approved=True, model_revision="test-only") for r in pair_manifest()]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "approved.jsonl"
            def save(data):
                path.write_text("\n".join(json.dumps(r) for r in data), encoding="utf-8")
            save(rows)
            self.assertEqual(len(load_approved(path)), 1830)
            for invalid in (rows[:-1], rows + [rows[0]], [dict(rows[0], approved=False)] + rows[1:]):
                save(invalid)
                with self.assertRaises(ValueError):
                    load_approved(path)

    def test_agreed_raw_scores_and_positive_display_scores(self):
        for first, second, raw, display in (
            ("갑자", "갑자", 75, 90),
            ("갑자", "병인", 80, 92),
            ("갑자", "을축", 90, 96),
            ("갑자", "정축", 95, 98),
            ("갑자", "경오", 50, 80),
        ):
            with self.subTest(first=first, second=second):
                row = describe_pair(first, second)
                self.assertEqual((row["raw_score"], row["score"]), (raw, display))

    def test_every_pair_is_symmetric_and_in_display_range(self):
        for first in PILLARS:
            for second in PILLARS:
                row = describe_pair(first, second)
                self.assertEqual(row, describe_pair(second, first))
                self.assertTrue(80 <= row["score"] <= 98)
                self.assertEqual(row["rule_version"], RULE_VERSION)
        for value in ("갑축", "", "가짜"):
            with self.assertRaises(ValueError):
                describe_pair(value, "갑자")

    def test_sample_covers_all_nine_relation_groups(self):
        rows = select_rows(list(pair_manifest()), 30)
        self.assertEqual(len(rows), 30)
        self.assertEqual(len({(r["stem_relation"], r["branch_relation"]) for r in rows}), 9)

    def test_prompt_contains_only_positive_topic(self):
        row = describe_pair("갑자", "경오")
        prompt = build_messages(row)[1]["content"]
        for value in ("상극", "충", "갑자", "경오", "50", "80"):
            self.assertNotIn(value, prompt)
        self.assertIn(row["topic"], prompt)

    def test_policy_rejects_negative_tone_guarantees_and_copied_examples(self):
        good = "서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다."
        self.assertEqual(validation_issues(good), [])
        for value in ("최악의 궁합", "반드시", "연인", "헤 어 지", "서로 맞지 않"):
            self.assertIn("tone_or_relationship_assumption", validation_issues(value + good))
        self.assertIn("copied_style_example", validation_issues(STYLE_EXAMPLES[0]))
        self.assertIn("sentence_format", validation_issues(good + " 정말요?"))

    def test_retry_preserves_raw_attempts_and_never_approves(self):
        good = "서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다."
        outputs = iter(["최악입니다.", good])
        row = next(pair_manifest())
        record = generate_candidate(row, lambda messages, seed: next(outputs), 42, 3, set())
        self.assertEqual(record["message"], good)
        self.assertEqual(record["validation_issues"], [])
        self.assertEqual(record["attempts"][0]["raw_output"], "최악입니다.")
        self.assertEqual(len(record["attempts"]), 2)
        self.assertFalse(record["approved"])

    def test_exhausted_attempts_remain_flagged(self):
        record = generate_candidate(next(pair_manifest()), lambda messages, seed: "최악입니다.", 42, 3, set())
        self.assertEqual(len(record["attempts"]), 3)
        self.assertTrue(record["validation_issues"])
        self.assertFalse(record["approved"])

    def test_import_rechecks_edited_text_and_current_rules(self):
        rows = [dict(r, message="서로의 작은 발견을 나누며 오늘의 만남을 따뜻하게 채워 갑니다.",
                     approved=True, model_revision="test-only") for r in pair_manifest()]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "approved.jsonl"
            for changes in ({"score": 50}, {"rule_version": "old"},
                            {"message": "최악의 궁합이므로 앞으로는 서로 조심해야 합니다.", "validation_issues": []}):
                invalid = [dict(rows[0], **changes)] + rows[1:]
                path.write_text("\n".join(json.dumps(r) for r in invalid), encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_approved(path)


if __name__ == "__main__":
    unittest.main()
