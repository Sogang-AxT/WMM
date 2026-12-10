"""연구실 서버용 후보 생성. 검수 전 결과를 DB에 직접 쓰지 않는다."""

import argparse
import json
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

from compatibility import validate_rule_record
from day_pillar import pair_key
from message_policy import PROMPT_VERSION, SYSTEM, validation_issues

MODEL = "tellang/yeji-4b-instruct-v9"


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


def load_inputs(path):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    seen = set()
    for row in rows:
        validate_rule_record(row)
        key = pair_key(row["first"], row["second"])
        if key != (row["pillar_a"], row["pillar_b"]) or key in seen:
            raise ValueError("조합 키가 잘못되었거나 중복되었습니다.")
        seen.add(key)
        score = row.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100:
            raise ValueError("확정된 0~100 점수가 필요합니다.")
    if not rows:
        raise ValueError("입력 조합이 없습니다.")
    return rows


def select_rows(rows, limit):
    """적은 표본으로 시험할 때도 관계 분류가 골고루 포함되게 한다."""
    if limit >= len(rows):
        return rows
    groups = defaultdict(deque)
    for row in rows:
        groups[(row["stem_relation"], row["branch_relation"])].append(row)
    selected = []
    while len(selected) < limit:
        for group in groups.values():
            if group:
                selected.append(group.popleft())
                if len(selected) == limit:
                    break
    return selected


def build_messages(row):
    # 부정적인 재해석을 유도할 수 있는 원래 일주/관계명/점수는 모델에 전달하지 않는다.
    topic = STEM_TOPICS[row["stem_relation"]] + "; " + BRANCH_TOPICS[row["branch_relation"]]
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "관계 주제: " + topic},
    ]


def generate_candidate(row, generate, seed, max_attempts, seen):
    messages = build_messages(row)
    attempts = []
    for attempt in range(max_attempts):
        attempt_seed = seed + row["pillar_a"] * 60 + row["pillar_b"] + attempt * 3600
        raw = generate(messages, attempt_seed)
        message = raw.strip()
        issues = validation_issues(message)
        if message in seen:
            issues.append("duplicate_message")
        attempts.append({"raw_output": raw, "seed": attempt_seed, "validation_issues": issues})
        if not issues:
            seen.add(message)
            break
    return dict(row, message=message, raw_output=raw, approved=False,
                validation_issues=issues, messages=messages, seed=attempt_seed,
                attempts=attempts, prompt_version=PROMPT_VERSION)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", default="main", help="실행 시 실제 커밋 SHA로 해석해 고정")
    parser.add_argument("--limit", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--attempts", type=int, default=3, help="형식/어조 검사 실패 시 최대 생성 횟수")
    parser.add_argument("--validate-only", action="store_true", help="모델을 로드하지 않고 입력/표본만 검사")
    args = parser.parse_args()
    if args.limit < 1 or args.attempts < 1 or args.seed < 0:
        parser.error("limit/attempts는 1 이상, seed는 0 이상이어야 합니다.")
    rows = select_rows(load_inputs(args.input), args.limit)
    if args.validate_only:
        print(json.dumps({"selected": len(rows), "relation_groups": sorted({
            r["stem_relation"] + "/" + r["branch_relation"] for r in rows
        })}, ensure_ascii=False))
        return
    if args.output.exists():
        parser.error("출력 파일이 이미 있습니다. 새 경로로 실행하세요.")

    import torch
    import transformers
    from huggingface_hub import HfApi
    from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed

    if not torch.cuda.is_available():
        parser.error("CUDA GPU를 찾지 못했습니다. 서버의 PyTorch/드라이버 환경을 확인하세요.")
    revision = HfApi().model_info(MODEL, revision=args.revision).sha
    set_seed(args.seed)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, revision=revision,
        torch_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
        device_map={"": "cuda:0"},
        use_safetensors=True,
    )
    model.eval()
    metadata = {
        "model": MODEL, "model_revision": revision,
        "torch_version": torch.__version__, "transformers_version": transformers.__version__,
        "cuda_runtime": torch.version.cuda, "gpu": torch.cuda.get_device_name(0),
        "generation": {"max_new_tokens": 128, "do_sample": True, "temperature": 0.7,
                       "top_p": 0.8, "top_k": 20, "enable_thinking": False},
    }

    def generate(messages, seed):
        set_seed(seed)
        prompt = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            tokens = model.generate(
                **inputs, max_new_tokens=128, do_sample=True,
                temperature=0.7, top_p=0.8, top_k=20,
            )
        return tokenizer.decode(tokens[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)

    seen = set()
    with args.output.open("x", encoding="utf-8") as output:
        for index, row in enumerate(rows):
            record = generate_candidate(row, generate, args.seed, args.attempts, seen)
            record.update(metadata, generated_at=datetime.now(timezone.utc).isoformat())
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            status = "review" if record["validation_issues"] else "candidate"
            print(f"{index + 1}/{len(rows)} {status}", flush=True)


if __name__ == "__main__":
    main()
