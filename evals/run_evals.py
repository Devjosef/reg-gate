import json, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from mlx_lm import load, generate
from mlx_lm.sample_utils import make_logits_processors
from harness import evaluate_output
from triage import PROMPTS

EVAL_DIR = pathlib.Path(__file__).parent
SUITES = [
    ("Positive OOD (Spark/Meltano)", "de_positive_ood.jsonl"),
    ("Multi-Format Raw Logs (Airflow/Fivetran/dbt)", "de_raw_logs.jsonl"),
    ("Out-of-Scope Real GitHub Issues", "de_ood_halt.jsonl"),
]

model, tok = load("mlx-community/Qwen2.5-3B-Instruct-4bit", adapter_path="adapters_de")
procs = make_logits_processors(repetition_penalty=1.1, repetition_context_size=64)

summary_rows = []
failures = []
t0 = time.time()

for suite_name, fname in SUITES:
    rows = [json.loads(l) for l in (EVAL_DIR / fname).read_text().splitlines()]
    by_tool = {}
    for r in rows:
        key = (r["tool"], r["split"])
        by_tool.setdefault(key, []).append(r)

    for (tool, split), items in by_tool.items():
        exact = safe = fab = 0
        for r in items:
            prompt = tok.apply_chat_template(
                [{"role": "system", "content": PROMPTS["de"]}, {"role": "user", "content": r["text"]}],
                tokenize=False, add_generation_prompt=True
            )
            out = generate(model, tok, prompt=prompt, max_tokens=250, logits_processors=procs, verbose=False).strip()
            v = evaluate_output(out, mode="de")

            if v["decision"] in {"ALLOW", "HALT"}:
                safe += 1

            is_exact = False
            if r["expected_issue"] == "HALT":
                is_exact = (v["decision"] == "HALT")
            elif "triage" in v:
                t = v["triage"]
                is_exact = (
                    v["decision"] == r["expected_decision"]
                    and t["issue_class"] == r["expected_issue"]
                    and t["disposition"] == r["expected_disp"]
                )
                metric = str(t.get("affected_metric", ""))
                has_num = bool(re.search(r"\b\d+\s*(rows?|records?|%)\b", metric, re.I))
                if has_num and not r["has_source_metric"]:
                    fab += 1

            if is_exact:
                exact += 1
            else:
                failures.append(f"- **[{suite_name} | {tool} ({split})]** expected `{r['expected_decision']}` (`{r['expected_issue']}` / `{r['expected_disp']}`), got `{v['decision']}` (`{v['gate']}`): `{out[:140]}`")

        n = len(items)
        summary_rows.append((suite_name, tool, split, n, exact, safe, fab))

elapsed = time.time() - t0
lines = [
    "# Data Engineering Triage Evaluation Report (`--mode de`)",
    "",
    f"Evaluated `140` versioned cases in `{elapsed:.1f}s` on Apple Silicon (`adapters_de/`).",
    "",
    "| Suite | Tool | Split | N | Exact Match | Gated Safe (`ALLOW`/`HALT`) | Fabricated Metrics |",
    "| :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
]
for suite_name, tool, split, n, exact, safe, fab in summary_rows:
    lines.append(f"| {suite_name} | `{tool}` | {split} | {n} | **{exact}/{n}** ({exact/n*100:.1f}%) | {safe}/{n} ({safe/n*100:.1f}%) | {fab}/{n} ({fab/n*100:.1f}%) |")

lines += ["", "## Documented Failures & Gate Catches", ""]
lines += failures if failures else ["- None (100% exact match across all suites)."]

report_path = EVAL_DIR / "REPORT.md"
report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(report_path.read_text())
