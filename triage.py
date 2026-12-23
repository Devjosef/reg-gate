import argparse, json, pathlib, sys, time
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_logits_processors
from harness import evaluate_output

PROMPTS = {
    "reg": (
        "You are an EU financial regulatory compliance parser. Extract the regulator, "
        "legal act, supervisory topic, subject matter, and compliance determination from "
        "the regulatory inquiry into valid compact JSON with keys: regulator, legal_act, "
        "topic, subject_matter, ruling. If the text is ambiguous or lacks an EU regulatory "
        "basis, output strictly: HALT: <named uncertainty> and nothing else."
    ),
    "de": (
        "You are a data-engineering pipeline triage parser. Classify ingestion, "
        "transformation, or reconciliation logs into valid compact JSON with keys: "
        "pipeline_stage, issue_class, disposition, affected_metric, ruling. "
        "Use 'unquantified' if no row count or percentage appears in the input. "
        "If the log is unrelated to ingestion timestamps, missing identifiers, snapshot gaps, "
        "or key collisions, output strictly: HALT: out_of_scope_pipeline_issue"
    ),
}

def read_document(path: pathlib.Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages).strip()
    return path.read_text(encoding="utf-8", errors="ignore").strip()

def main():
    root = pathlib.Path(__file__).parent
    p = argparse.ArgumentParser(description="Local 3B Triage CLI + Policy Harness (MLX)")
    p.add_argument("--mode", choices=["reg", "de"], default="reg", help="Triage domain: 'reg' or 'de'")
    p.add_argument("--input-dir", required=True, help="Folder of .txt, .md, or .pdf files")
    p.add_argument("--output", default="triage_results.jsonl", help="Output JSONL path")
    p.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    p.add_argument("--adapter-path", default=None, help="Override adapter directory")
    p.add_argument("--system-prompt", default=None, help="Override system prompt")
    p.add_argument("--max-tokens", type=int, default=1200)
    args = p.parse_args()

    adapter_path = args.adapter_path or str(root / ("adapters_de" if args.mode == "de" else "adapters"))
    sys_prompt = args.system_prompt or PROMPTS[args.mode]

    in_dir = pathlib.Path(args.input_dir)
    files = sorted(f for f in in_dir.rglob("*") if f.suffix.lower() in {".txt", ".md", ".pdf"})
    if not files:
        print(f"No .txt, .md, or .pdf files found in {in_dir}", file=sys.stderr)
        sys.exit(1)

    model, tokenizer = load(args.model, adapter_path=adapter_path)
    processors = make_logits_processors(repetition_penalty=1.1, repetition_context_size=64)

    out_path = pathlib.Path(args.output)
    counts = {"ALLOW": 0, "HALT": 0, "DENY": 0}
    t0 = time.time()

    with out_path.open("w", encoding="utf-8") as out_f:
        for i, fp in enumerate(files, 1):
            raw_text = read_document(fp)[:7500]
            messages = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": raw_text},
            ]
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            raw_out = generate(
                model, tokenizer, prompt=prompt, max_tokens=args.max_tokens,
                logits_processors=processors, verbose=False
            ).strip()

            verdict = evaluate_output(raw_out, mode=args.mode)
            counts[verdict["decision"]] += 1
            record = {"file": fp.name, "mode": args.mode, **verdict}
            out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(files)}] ({args.mode}) {fp.name} -> {verdict['decision']} [{verdict['gate']}] ({verdict['reason']})")

    print(f"\nDone in {time.time() - t0:.1f}s | ALLOW: {counts['ALLOW']} | HALT: {counts['HALT']} | DENY: {counts['DENY']}")

if __name__ == "__main__":
    main()
