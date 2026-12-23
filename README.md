# reg-gate

[![Hugging Face Reg](https://img.shields.io/badge/%F0%9F%A4%97%20HF-reg--gate--qwen2.5--3b--mlx-yellow)](https://huggingface.co/Dvjosef/reg-gate-qwen2.5-3b-mlx)
[![Hugging Face DE](https://img.shields.io/badge/%F0%9F%A4%97%20HF-reg--gate--de--qwen2.5--3b--mlx-yellow)](https://huggingface.co/Dvjosef/reg-gate-de-qwen2.5-3b-mlx)

Zero-egress regulatory and data-pipeline triage CLI running locally on Apple Silicon (`Apple M4`, 16 GB, `mlx-lm`) using two single-purpose 4-bit QLoRA adapters wrapped in a deterministic policy gate.

## The Problem

Unstructured EU regulatory filings and production pipeline logs often cannot leave local infrastructure due to governance rules. Out of the box, an untuned `Qwen2.5-3B-Instruct-4bit` model fails `93.3%` of regulatory prompts (`6.7%` valid JSON, `0.0%` regulator/act match), fabricates directive numbers, and invents row counts. `reg-gate` separates probabilistic extraction (`mlx-lm` QLoRA) from deterministic code enforcement (`harness.py`) so malformed or unverified outputs never pass silently downstream.

## Architecture

```text
1. Input Document (.txt, .md, .pdf)
        │
        ▼
2. Single-Purpose 3B Adapter (Qwen2.5-3B-Instruct-4bit)
   ├── --mode reg  (adapters/, Rank 8, 16 layers, ~27 MB)
   └── --mode de   (adapters_de/, Rank 16, 24 layers, ~76 MB)
        │
        ▼
3. Sequential Policy Gate (harness.py, G1–G6)
        │
        ▼
4. Verdict Branch
   ├── ALLOW  (G6_PASS)   → automated downstream routing
   ├── HALT   (G1/G4/G5)  → escalate to human review
   └── DENY   (G2/G3)     → quarantine / hard reject
```

## Benchmarks

| Suite | Mode | N | Split | Exact Match | Caught (`HALT`) | False `ALLOW` | Metric Fabrication |
| :--- | :--- | ---: | :--- | :--- | :---: | :---: | :---: |
| **Regulatory** (initial feasibility run vs. `6.7%` base JSON) | `reg` | 150 | unseen | `83.3%` JSON at 800 tok (`~99.3%` uncapped); `79.3%` reg (`119/150`); `64.0%` act (`96/150`) | `DENY`/`HALT` gated | — | — |
| **DE Validation** | `de` | 53 | held-out | `100.0%` (`53/53`) | `0/53` | `0/53` | — |
| **DE Out-of-Scope Issues** (`dbt-core`, `spark`, `meltano`) | `de` | 60 | `dbt-core` seen; `spark`, `meltano` unseen | `100.0%` native `HALT` (`60/60`) | `60/60` | `0/60` | `0.0%` |
| **DE Raw Multi-Line Logs** — `dbt-core` | `de` | 10 | seen | `100.0%` (`10/10`) | `0/10` | `0/10` | `0.0%` |
| **DE Raw Multi-Line Logs** — `airflow` | `de` | 10 | unseen | `100.0%` (`10/10`) | `0/10` | `0/10` | `0.0%` |
| **DE Raw Multi-Line Logs** — `fivetran` | `de` | 10 | unseen | `80.0%` (`8/10`) | `2/10` | `0/10` | `0.0%` |
| **DE Unseen-Tool Positives** — `spark` | `de` | 25 | unseen | `64.0%` (`16/25`) | `9/25` | `0/25` | `0.0%` |
| **DE Unseen-Tool Positives** — `meltano` | `de` | 25 | unseen | `64.0%` (`16/25`) | `9/25` | `0/25` | `0.0%` |

## Quickstart, Commands & Limits

```bash
pip install -r requirements.txt

# Run 17 deterministic boundary contract tests
make test

# Reproduce the 140-case DE evaluation suite -> evals/REPORT.md
make eval

# Batch triage (.txt, .md, .pdf -> JSONL)
python triage.py --mode reg --input-dir ./sample_docs --output triage_results.jsonl
python triage.py --mode de  --input-dir ./your_pipeline_logs --output de_results.jsonl
```

**Limits**

- **First-pass routing only:** Not intended for autonomous legal sign-off or unreviewed production mutations.
- **Template-backed positives:** Unseen-tool DE positive logs are generated from parameterized templates rather than proprietary production dumps.
- **Drift handling:** Novel log schemas and unverified citations are intentionally routed to `HALT` for human review rather than guessed.