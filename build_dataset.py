import json, pathlib
from datasets import load_dataset

out_dir = pathlib.Path.home() / "eu-finreg-data"
out_dir.mkdir(parents=True, exist_ok=True)

SYSTEM_PROMPT = (
    "You are an EU financial regulatory compliance parser. Extract the regulator, "
    "legal act, supervisory topic, subject matter, and compliance determination from "
    "the regulatory inquiry into valid compact JSON with keys: regulator, legal_act, "
    "topic, subject_matter, ruling."
)

def build_split(hf_split, out_name, limit=None):
    ds = load_dataset("auliakharis/FinRegQA-EU", split=hf_split)
    rows = []
    for item in ds:
        q = (item.get("question") or "").strip()
        bg = (item.get("background") or "").strip()
        ans = (item.get("answer") or "").strip()
        if not q or not ans:
            continue

        raw_text = f"Inquiry: {q}" + (f"\nBackground: {bg}" if bg else "")
        target_json = json.dumps({
            "regulator": (item.get("regulator") or "N/A").strip(),
            "legal_act": (item.get("legal_act") or "N/A").strip(),
            "topic": (item.get("topic") or "General").strip(),
            "subject_matter": (item.get("subject_matter") or "N/A").strip(),
            "ruling": ans
        }, ensure_ascii=False)

        if len(raw_text) + len(target_json) <= 6000:
            rows.append({
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": raw_text},
                    {"role": "assistant", "content": target_json}
                ]
            })
        if limit and len(rows) >= limit:
            break

    path = out_dir / out_name
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote {len(rows)} rows -> {path}")
    return rows

train_rows = build_split("train", "train.jsonl", limit=900)
valid_rows = build_split("validation", "valid.jsonl", limit=150)

print("\n--- SAMPLE INPUT ---\n", train_rows[0]["messages"][1]["content"][:300])
print("\n--- SAMPLE TARGET JSON ---\n", train_rows[0]["messages"][2]["content"][:400])
