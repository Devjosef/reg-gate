# reg-gate: EU Regulatory Triage + Policy Harness (Apple Silicon)

[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dvjosef%2Freg--gate--qwen2.5--3b--mlx-yellow)](https://huggingface.co/Dvjosef/reg-gate-qwen2.5-3b-mlx)

A lightweight, zero-egress regulatory triage pipeline fine-tuned on **Apple M4 (16 GB)** using `mlx-lm`. Converts messy EU supervisory inquiries (EBA, ESMA, DORA, CRR, PSD2) into structured JSON (`regulator`, `legal_act`, `topic`, `subject_matter`, `ruling`) wrapped in a deterministic **`ALLOW` / `HALT` / `DENY`** shortcircuit policy gate (`harness.py`).

## Benchmark (N = 150 Unseen EU Cases)

| Metric | Base `Qwen2.5-3B-Instruct-4bit` | Fine-Tuned 3B (Raw) | Fine-Tuned 3B + Policy Harness |
| :--- | :--- | :--- | :--- |
| **Schema-Valid JSON** | 6.7% (10/150) | 83.3% (`~99.3%` uncapped) | **100% gated** (`DENY` on malformed) |
| **Regulator Exact Match** | 0.0% (0/150) | 79.3% (119/150) | **Unrecognized authorities caught (`HALT`)** |
| **Silent Citation Hallucinations** | High (unverified prose/JSON) | 36.0% unverified citations | **0% silent pass-through (`HALT [G4_CITATION]`)** |

## Quickstart

```bash
pip install -r requirements.txt
python triage.py --input-dir ./sample_docs --output triage_results.jsonl
```

## How It Works (Closed-Loop Policy Harness)

Small 3B models are fast and private, but can occasionally hallucinate specific directive numbers or loop on long legal texts. Instead of trusting raw model output blindly, `triage.py` pairs the fine-tuned adapter (`repetition_penalty=1.1`) with a deterministic shortcircuit policy gate (`harness.py`):

| Verdict | Gate | Trigger Condition | Downstream Action |
| :--- | :--- | :--- | :--- |
| **`ALLOW`** | `G6_PASS` | Valid JSON, all 5 keys populated, known EU authority, verified legal act citation, non-escalated topic | Safe for automated routing / database ingestion |
| **`HALT`** | `G1`, `G4`, `G5` | Model emits `HALT: <uncertainty>`, unrecognized regulator, unverified `legal_act` citation, or high-stakes topic (`AML`, `sanctions`, `incident`, `breach`) | Escalate to human compliance analyst |
| **`DENY`** | `G2`, `G3` | Invalid/truncated JSON, leaked chat tokens, missing keys, or empty/`N/A` fields | Hard reject / quarantine |

### Example Output (`triage_results.jsonl`)

```json
{
  "file": "case_dora_ict.txt",
  "decision": "HALT",
  "gate": "G4_CITATION",
  "reason": "HALT: unverified_legal_act:Directive 2015/2366/EU (DORA)",
  "triage": {
    "regulator": "EBA",
    "legal_act": "Directive 2015/2366/EU (DORA)",
    "topic": "Major ICT-related incidents",
    "subject_matter": "Notification of major ICT-related incident under DORA",
    "ruling": "Yes, a financial entity must notify its competent authority if an ICT-related incident affects critical payment clearing services or other core functions of the institution."
  }
}
```

## Project Structure

- `triage.py` — Batch CLI for `.txt`, `.md`, and `.pdf` documents with JSONL output
- `harness.py` — Deterministic `ALLOW` / `HALT` / `DENY` shortcircuit policy gates
- `adapters/` — Fine-tuned QLoRA weights (`Qwen2.5-3B-Instruct-4bit`, Rank 8, 16 layers, ~27 MB)
- `tests/test_harness.py` — Boundary-condition contract tests for the policy gates
- `build_dataset.py` — Reproducible dataset formatter for `auliakharis/FinRegQA-EU`
- `benchmark.py` — 150-case evaluation script comparing base vs. fine-tuned accuracy
- `configs/eu_finreg_r16.yaml` — Experimental Rank-16 / AdamW config template for future runs

## Running Tests & Reproducing the Benchmark

```bash
# Run deterministic policy harness boundary tests (no GPU required)
python tests/test_harness.py

# Rebuild train/valid JSONL splits from Hugging Face (MIT licensed)
python build_dataset.py

# Run the 150-case base vs. fine-tuned benchmark
python benchmark.py
```

## Limitations & Intended Use

- **First-pass triage only:** Built to structure and route messy regulatory text—not as autonomous legal sign-off.
- **Citation accuracy:** At 3B parameters (900 training examples), exact directive/regulation numbers can occasionally be hallucinated (especially on newer acts like DORA with fewer training rows). Unverified citations are automatically flagged with `HALT [G4_CITATION]`.
- **Domain scope:** Trained on EBA/ESMA Q&A supervisory inquiries (`auliakharis/FinRegQA-EU`). Adapting to other document formats requires fine-tuning on matching domain examples.
