# Data Engineering Triage Evaluation Report (`--mode de`)

Evaluated `140` versioned cases in `268.0s` on Apple Silicon (`adapters_de/`).

| Suite | Tool | Split | N | Exact Match | Gated Safe (`ALLOW`/`HALT`) | Fabricated Metrics |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| Positive OOD (Spark/Meltano) | `spark` | unseen | 25 | **16/25** (64.0%) | 25/25 (100.0%) | 0/25 (0.0%) |
| Positive OOD (Spark/Meltano) | `meltano` | unseen | 25 | **16/25** (64.0%) | 25/25 (100.0%) | 0/25 (0.0%) |
| Multi-Format Raw Logs (Airflow/Fivetran/dbt) | `airflow` | unseen | 10 | **10/10** (100.0%) | 10/10 (100.0%) | 0/10 (0.0%) |
| Multi-Format Raw Logs (Airflow/Fivetran/dbt) | `fivetran` | unseen | 10 | **8/10** (80.0%) | 10/10 (100.0%) | 0/10 (0.0%) |
| Multi-Format Raw Logs (Airflow/Fivetran/dbt) | `dbt-core` | seen | 10 | **10/10** (100.0%) | 10/10 (100.0%) | 0/10 (0.0%) |
| Out-of-Scope Real GitHub Issues | `dbt-core` | seen | 20 | **20/20** (100.0%) | 20/20 (100.0%) | 0/20 (0.0%) |
| Out-of-Scope Real GitHub Issues | `spark` | unseen | 20 | **20/20** (100.0%) | 20/20 (100.0%) | 0/20 (0.0%) |
| Out-of-Scope Real GitHub Issues | `meltano` | unseen | 20 | **20/20** (100.0%) | 20/20 (100.0%) | 0/20 (0.0%) |

## Documented Failures & Gate Catches

- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "unquantified", "ruling"`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "dbt_mart", "issue_class": "missing_timestamp", "disposition": "preserve_null", "affected_metric": "unquantified", "rulin`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "unquantified", "ruling"`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "unquantified", "ruling"`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "dbt_mart", "issue_class": "missing_timestamp", "disposition": "preserve_null", "affected_metric": "unquantified", "rulin`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "unquantified", "ruling"`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "dbt_mart", "issue_class": "missing_timestamp", "disposition": "preserve_null", "affected_metric": "unquantified", "rulin`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "unquantified", "ruling"`
- **[Positive OOD (Spark/Meltano) | spark (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "dbt_mart", "issue_class": "missing_timestamp", "disposition": "preserve_null", "affected_metric": "unquantified", "rulin`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "66 rows / 1.11% (2026Q3`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "24 rows / 4.84% (2026Q1`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "42 rows / 5.23% (2026Q2`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "23 rows / 0.22% (2026Q2`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "20 rows / 2.73% (2026Q1`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`snapshot_gap` / `preserve_null`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "22 rows / 3.89% (2026Q3`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "52 rows / 0.3% (2026Q1)`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_PAIR_MISMATCH`): `{"pipeline_stage": "ingestion", "issue_class": "missing_timestamp", "disposition": "exclude_and_log", "affected_metric": "unquantified", "ru`
- **[Positive OOD (Spark/Meltano) | meltano (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "54 rows / 4.31% (2026Q1`
- **[Multi-Format Raw Logs (Airflow/Fivetran/dbt) | fivetran (unseen)]** expected `ALLOW` (`missing_timestamp` / `mark_unrecorded`), got `HALT` (`G4_DE_RULING_CONFLICT`): `{"pipeline_stage": "load", "issue_class": "missing_timestamp", "disposition": "mark_unrecorded", "affected_metric": "unquantified", "ruling"`
- **[Multi-Format Raw Logs (Airflow/Fivetran/dbt) | fivetran (unseen)]** expected `ALLOW` (`missing_identifier` / `exclude_and_log`), got `HALT` (`G4_DE_SCHEMA`): `{"pipeline_stage": "pre_upsert", "issue_class": "missing_identifier", "disposition": "filter_out_and_log", "affected_metric": "unquantified"`
