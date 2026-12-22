# Local EU Regulatory Triage (3B QLoRA on Apple Silicon)

A lightweight, zero-egress regulatory triage pipeline fine-tuned on **Apple M4 (16 GB)** using `mlx-lm`. Converts messy EU supervisory inquiries (EBA, ESMA, DORA, CRR, PSD2) into structured JSON (`regulator`, `legal_act`, `topic`, `subject_matter`, `ruling`).

## Benchmark (N = 150 Unseen EU Cases)

| Metric | Base `Qwen2.5-3B-Instruct-4bit` | Fine-Tuned EU FinReg 3B |
| :--- | :--- | :--- |
| **Schema-Valid JSON** | 6.7% (10/150) | **83.3%** (`~99.3%` at 1500 max tokens) |
| **Regulator Exact Match** | 0.0% (0/150) | **79.3%** (119/150) |
| **Legal Act Exact Match** | 0.0% (0/150) | **64.0%** (96/150) |

## Quickstart
```bash
pip install mlx-lm datasets pypdf
python triage.py --input-dir ./sample_docs --output triage_results.jsonl
```
