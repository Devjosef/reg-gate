# reg-gate: EU Regulatory & Data Pipeline Triage + Policy Harness (Apple Silicon)

[![Hugging Face Reg](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-Reg%20Gate-yellow)](https://huggingface.co/Dvjosef/reg-gate-qwen2.5-3b-mlx)
[![Hugging Face DE](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-DE-yellow)](https://huggingface.co)

A zero-egress triage CLI and deterministic policy harness fine-tuned on **Apple M4 (16 GB)** using `mlx-lm`. Ships with two single-purpose 4-bit QLoRA adapters (`Qwen2.5-3B-Instruct-4bit`) wrapped in a shortcircuit **`ALLOW` / `HALT` / `DENY`** gate (`harness.py`):
- `--mode reg`: Parses unstructured EU supervisory inquiries (EBA, ESMA, CRR, PSD2, DORA) into compact JSON.
- `--mode de`: Classifies data-engineering ingestion, transformation, and reconciliation anomalies (`missing_timestamp`, `missing_identifier`, `snapshot_gap`, `identifier_collision`) while emitting `HALT: out_of_scope_pipeline_issue` on unrelated logs.

## Benchmarks

### 1. EU Regulatory Triage (`--mode reg`, N = 150 Unseen Cases)

| Metric | Base `Qwen2.5-3B-Instruct-4bit` | Fine-Tuned 3B (Raw) | Fine-Tuned 3B + Policy Harness |
| :--- | :--- | :--- | :--- |
| **Schema-Valid JSON** | 6.7% (10/150) | 83.3% (`~99.3%` uncapped) | **100% gated** (`DENY` on malformed) |
| **Regulator Exact Match** | 0.0% (0/150) | 79.3% (119/150) | **Unrecognized authorities caught (`HALT`)** |
| **Legal Act Exact Match** | 0.0% (0/150) | 64.0% (96/150) | **0% silent pass-through (`HALT [G4_CITATION]`)** |

### 2. Data Engineering Triage (`--mode de`, N = 53 Held-Out Validation Cases)

| Metric | Fine-Tuned 3B (`adapters_de/`, Rank 16) + Policy Harness |
| :--- | :--- |
| **Exact Match (JSON / Disposition / `HALT`)** | **100.0%** (53/53) |
| **Unseen Real GitHub Issues (`dbt-core` OOD)** | **4/4 native `HALT [G1_MODEL_HALT]`** (zero fabricated metrics) |

## Quickstart

```bash
pip install -r requirements.txt

# EU regulatory triage
python triage.py --mode reg --input-dir ./sample_docs --output triage_results.jsonl

# Data-engineering pipeline triage
python triage.py --mode de --input-dir ./your_pipeline_logs --output de_results.jsonl
```

## Policy Harness (`harness.py`)

| Verdict | Gate | Trigger Condition | Downstream Action |
| :--- | :--- | :--- | :--- |
| **`ALLOW`** | `G6_PASS` | Valid JSON, all required keys populated, verified authority/citation (`reg`) or valid non-collision disposition (`de`) | Safe for automated downstream routing |
| **`HALT`** | `G1`, `G4`, `G5` | Model emits `HALT: <uncertainty>`, unverified legal citation, high-stakes topic (`AML`, `incident`), or key collision | Escalate to human analyst |
| **`DENY`** | `G2`, `G3` | Invalid/truncated JSON, leaked chat tokens, missing keys, or empty/`N/A` fields | Hard reject / quarantine |

## Project Structure

- `triage.py` — Batch CLI (`--mode reg|de`) for `.txt`, `.md`, and `.pdf` files with JSONL output
- `harness.py` — Deterministic `ALLOW` / `HALT` / `DENY` shortcircuit policy gates
- `adapters/` — EU regulatory QLoRA weights (Rank 8, 16 layers, ~27 MB)
- `adapters_de/` — Data-engineering QLoRA weights (Rank 16, 24 layers, ~76 MB)
- `tests/test_harness.py` — 15 boundary-condition contract tests across both modes
- `build_dataset.py` & `de_dataset.py` — Reproducible dataset builders (`FinRegQA-EU` + GitHub/ETL anomaly blend)
- `benchmark.py` — 150-case regulatory evaluation script
- `configs/` — Training configurations (`de_r16.yaml`, `eu_finreg_r16.yaml`)

## Limitations & Intended Use

- **First-pass triage only:** Built to structure and route messy text—not as autonomous legal or production sign-off.
- **Citation & scope boundaries:** Unverified EU directives (`reg`) and out-of-scope software bugs (`de`) are explicitly gated via `HALT` rather than guessed.
- **Synthetic + real blend (`--mode de`):** `adapters_de/` is trained on a blend of real GitHub engineering issues (`HALT` negatives) and parameterized ETL anomaly templates (`mark_unrecorded`, `exclude_and_log`, `preserve_null`, `halt_disambiguation`).
