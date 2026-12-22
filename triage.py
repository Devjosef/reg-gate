import argparse, json, pathlib, sys, time
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_logits_processors
from harness import evaluate_output

DEFAULT_SYSTEM_PROMPT = (
    "You are an EU financial regulatory compliance parser. Extract the regulator, "
    "legal act, supervisory topic, subject matter, and compliance determination from "
    "the regulatory inquiry into valid compact JSON with keys: regulator, legal_act, "
    "topic, subject_matter, ruling. If the text is ambiguous or lacks an EU regulatory "
    "basis, output strictly: HALT: <named uncertainty> and nothing else."
)

def read_document(path: pathlib.Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages).strip()
    return path.read_text(encoding="utf-8", errors="ignore").strip()

def main():
    p = argparse.ArgumentParser(description="Local 3B EU Regulatory Triage CLI + Closed-Loop Harness")
    p.add_argument("--input-dir", required=True, help="Folder of .txt, .md, or .pdf files")
    p.add_argument("--output", default="triage_results.jsonl", help="Output JSONL path")
    p.add_argument("--model", default="mlx-community/Qwen2.5-3B-Instruct-4bit")
    p.add_argument("--adapter-path", default=str(pathlib.Path(__file__).parent / "adapters"))
    p.add_argument("--system-prompt", default=DEFAULT_SYSTEM_PROMPT)
    p.add_argument("--max-tokens", type=int, default=1200)
    args = p.parse_args()

    in_dir = pathlib.Path(args.input_dir)
    files = sorted(f for f in in_dir.rglob("*") if f.suffix.lower() in {".txt", ".md", ".pdf"})
    if not files:
        print(f"No .txt, .md, or .pdf files found in {in_dir}", file=sys.stderr)
        sys.exit(1)

    model, tokenizer = load(args.model, adapter_path=args.adapter_path)
    processors = make_logits_processors(repetition_penalty=1.1, repetition_context_size=64)

    out_path = pathlib.Path(args.output)
    counts = {"ALLOW": 0, "HALT": 0, "DENY": 0}
    t0 = time.time()

    with out_path.open("w", encoding="utf-8") as out_f:
        for i, fp in enumerate(files, 1):
            raw_text = read_document(fp)[:7500]
            messages = [
                {"role": "system", "content": args.system_prompt},
                {"role": "user", "content": raw_text},
            ]
            prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            raw_out = generate(
                model, tokenizer, prompt=prompt, max_tokens=args.max_tokens,
                logits_processors=processors, verbose=False
            ).strip()

            verdict = evaluate_output(raw_out)
            counts[verdict["decision"]] += 1
            record = {"file": fp.name, **verdict}
            out_f.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(files)}] {fp.name} -> {verdict['decision']} [{verdict['gate']}] ({verdict['reason']})")

    print(f"\nDone in {time.time() - t0:.1f}s | ALLOW: {counts['ALLOW']} | HALT: {counts['HALT']} | DENY: {counts['DENY']}")

if __name__ == "__main__":
    main()
