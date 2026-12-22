import json, pathlib, time
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_logits_processors

valid_path = pathlib.Path.home() / "eu-finreg-data/valid.jsonl"
samples = [json.loads(line) for line in valid_path.read_text().splitlines()]
REQUIRED_KEYS = {"regulator", "legal_act", "topic", "subject_matter", "ruling"}

def evaluate(label, adapter_path=None, log_failures=False):
    print(f"\n==================== {label} (N={len(samples)}) ====================")
    model, tokenizer = load("mlx-community/Qwen2.5-3B-Instruct-4bit", adapter_path=adapter_path)
    processors = make_logits_processors(repetition_penalty=1.1, repetition_context_size=64)

    stats = {"valid_json": 0, "exact_schema": 0, "regulator_match": 0, "legal_act_match": 0}
    failures = []
    t0 = time.time()

    for i, s in enumerate(samples, 1):
        expected = json.loads(s["messages"][2]["content"])
        prompt = tokenizer.apply_chat_template(
            s["messages"][:2], tokenize=False, add_generation_prompt=True
        )
        out = generate(
            model, tokenizer, prompt=prompt, max_tokens=800,
            logits_processors=processors, verbose=False
        ).strip()

        try:
            parsed = json.loads(out)
            stats["valid_json"] += 1
            if isinstance(parsed, dict) and REQUIRED_KEYS.issubset(parsed.keys()):
                stats["exact_schema"] += 1
                if str(parsed.get("regulator", "")).strip().lower() == expected["regulator"].strip().lower():
                    stats["regulator_match"] += 1
                if str(parsed.get("legal_act", "")).strip().lower() == expected["legal_act"].strip().lower():
                    stats["legal_act_match"] += 1
            else:
                if log_failures:
                    failures.append({"case": i, "reason": "missing_keys", "raw_output": out})
        except Exception as e:
            if log_failures:
                failures.append({"case": i, "reason": f"json_error: {e}", "raw_output": out})

        if i % 25 == 0 or i == len(samples):
            elapsed = time.time() - t0
            print(f"[{i}/{len(samples)}] ({elapsed:.0f}s) | JSON: {stats['valid_json']}/{i} | Schema: {stats['exact_schema']}/{i} | Reg: {stats['regulator_match']}/{i} | Act: {stats['legal_act_match']}/{i}")

    if log_failures and failures:
        fail_path = pathlib.Path.home() / "benchmark_failures.jsonl"
        fail_path.write_text("\n".join(json.dumps(f, ensure_ascii=False) for f in failures))
        print(f"Saved {len(failures)} failure cases -> {fail_path}")

    n = len(samples)
    print(f"\nFINAL SCORES — {label}:")
    for k, v in stats.items():
        print(f"  - {k:16s}: {v}/{n} ({v/n*100:.1f}%)")

evaluate("BASE MODEL (Qwen2.5-3B-Instruct-4bit)")
evaluate("FINE-TUNED EU FINREG 3B", adapter_path=str(pathlib.Path.home() / "eu-finreg-qwen3b-adapters"), log_failures=True)
