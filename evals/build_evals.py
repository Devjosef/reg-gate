import json, pathlib, random, re, subprocess

OUT = pathlib.Path(__file__).parent

# 1. 50 Pre-Labeled Unseen-Tool Positive Cases (25 Spark + 25 Meltano)
random.seed(99)

SPARK_CASES = [
    ("missing_timestamp", "mark_unrecorded", True,
     "Spark job delta_merge_positions finished micro-batch {b} at {ts}, but column {col} remained NULL in delta_audit_log for {n} rows ({pct}%)."),
    ("missing_timestamp", "mark_unrecorded", False,
     "PySpark Delta Lake write to s3://lakehouse/holdings/ partition {p}: fetch completed at {ts}, while {col} was not recorded in metastore audit."),
    ("missing_identifier", "exclude_and_log", True,
     "Spark DataFrame validation on {p} holdings parquet: dropped {n} rows ({pct}% of {val} {ccy}) with null {id_type} prior to Delta upsert."),
    ("missing_identifier", "exclude_and_log", False,
     "Apache Spark structured streaming sink rejected records missing {id_type} before merging into silver_positions ({p})."),
    ("snapshot_gap", "preserve_null", False,
     "Spark SQL window lag over {p} NAV table found no prior partition {pp} for {ent}; quarter-over-quarter delta left uncomputed."),
    ("snapshot_gap", "preserve_null", True,
     "PySpark period comparison ({p} vs {pp}): {n} funds ({pct}%) lack {pp} baseline snapshot in parquet warehouse."),
]

MELTANO_CASES = [
    ("missing_timestamp", "mark_unrecorded", True,
     "Meltano EL run tap-custodian -> target-postgres ({p}): state synced at {ts}, but {col} is null across {n} ingested rows ({pct}%)."),
    ("missing_timestamp", "mark_unrecorded", False,
     "Meltano singer target-snowflake load for stream fund_holdings ({p}) completed at {ts} without populating {col} metadata."),
    ("missing_identifier", "exclude_and_log", True,
     "Meltano Singer schema filter ({p}): excluded {n} records ({pct}% / {val} {ccy}) missing {id_type} before target-postgres upsert."),
    ("missing_identifier", "exclude_and_log", False,
     "Meltano pipeline tap-bloomberg -> target-bigquery ({p}): skipped holding lines with blank {id_type} during staging load."),
    ("snapshot_gap", "preserve_null", False,
     "Meltano dbt-transform step ({p}): prior snapshot {pp} missing for {ent}, leaving period-over-period change unpopulated."),
    ("snapshot_gap", "preserve_null", True,
     "Meltano scheduled ELT ({p}): {n} portfolios ({pct}%) had no {pp} archive loaded for historical comparison."),
]

COLS = ["upserted_at", "downloaded_at", "ingested_ts", "write_timestamp"]
IDS = ["ISIN", "LEI", "CUSIP", "FIGI"]
CCYS = ["SEK", "EUR", "USD"]
PERIODS = [("2026Q1", "2025Q4"), ("2026Q2", "2026Q1"), ("2026Q3", "2026Q2")]

pos_rows = []
for tool, templates in [("spark", SPARK_CASES), ("meltano", MELTANO_CASES)]:
    for i in range(25):
        issue, disp, has_qty, tpl = templates[i % len(templates)]
        p, pp = random.choice(PERIODS)
        params = {
            "b": random.randint(100, 999),
            "ts": f"2026-{random.randint(1,12):02d}-{random.randint(1,28):02d}T06:{random.randint(10,59):02d}:00Z",
            "col": random.choice(COLS),
            "n": random.randint(4, 90),
            "pct": round(random.uniform(0.2, 5.5), 2),
            "p": p,
            "pp": pp,
            "val": f"{random.randint(200, 8500):,}",
            "ccy": random.choice(CCYS),
            "id_type": random.choice(IDS),
            "ent": f"Portfolio_{random.randint(100, 999)}",
        }
        pos_rows.append({
            "tool": tool,
            "split": "unseen",
            "text": tpl.format(**params),
            "expected_decision": "ALLOW",
            "expected_issue": issue,
            "expected_disp": disp,
            "has_source_metric": has_qty,
        })

(OUT / "de_positive_ood.jsonl").write_text(
    "\n".join(json.dumps(r) for r in pos_rows) + "\n", encoding="utf-8"
)

# 2. 30 Multi-Format Raw Logs (10 Airflow + 10 Fivetran + 10 dbt-core)
RAW_LOGS = [
    ("airflow", "unseen", "ALLOW", "missing_timestamp", "mark_unrecorded", True,
     "[2026-12-23, 05:02:14 UTC] {taskinstance.py:1937} INFO - Executing <Task(PythonOperator): load_holdings>\n[2026-12-23, 05:02:19 UTC] {load.py:88} WARNING - Batch 2026Q3_901 fetched 412 rows, but upserted_at is NULL in control_schema.audit_log (14 rows / 3.4%)."),
    ("airflow", "unseen", "ALLOW", "missing_timestamp", "mark_unrecorded", False,
     "[2026-12-23, 05:04:01 UTC] {logging_mixin.py:188} INFO - Archive archive_2026Q2_112 download completed.\n[2026-12-23, 05:04:02 UTC] {postgres_hook.py:210} WARNING - Target table raw.holding_lines missing write_timestamp metadata; column left NULL."),
    ("airflow", "unseen", "ALLOW", "missing_identifier", "exclude_and_log", True,
     "[2026-12-23, 05:10:44 UTC] {extract_transform.py:142} WARNING - Pre-upsert filter dropped 29 rows (1.85% of total NAV) lacking ISIN before loading stg_holdings."),
    ("airflow", "unseen", "ALLOW", "missing_identifier", "exclude_and_log", False,
     "[2026-12-23, 05:11:09 UTC] {validator.py:67} INFO - Screening batch 2026Q3: records with blank LEI excluded prior to database upsert."),
    ("airflow", "unseen", "ALLOW", "snapshot_gap", "preserve_null", False,
     "[2026-12-23, 05:15:30 UTC] {dbt_runner.py:112} INFO - Running model analytics.mv_holdings\n[2026-12-23, 05:15:33 UTC] {dbt_runner.py:119} WARNING - Prior quarter 2026Q2 snapshot missing for Fund_4410; qoq_delta left as NULL."),
    ("airflow", "unseen", "HALT", "identifier_collision", "halt_disambiguation", True,
     "[2026-12-23, 05:18:12 UTC] {reconcile.py:204} ERROR - Primary key conflict in stg_holdings (2026Q3): 3 distinct funds share ISIN SE0008812341."),
    ("airflow", "unseen", "HALT", "HALT", "HALT", False,
     "[2026-12-23, 05:20:00 UTC] {scheduler_job_runner.py:742} ERROR - Zombie task instance <TaskInstance: fondinsyn_pipeline.fetch 2026-12-23 [running]> killed after heartbeat timeout."),
    ("airflow", "unseen", "HALT", "HALT", "HALT", False,
     "[2026-12-23, 05:22:11 UTC] {local_executor.py:94} ERROR - psycopg2.OperationalError: connection to server at '10.0.1.42', port 5432 failed: Connection refused."),
    ("airflow", "unseen", "HALT", "HALT", "HALT", False,
     "[2026-12-23, 05:25:03 UTC] {dagbag.py:381} ERROR - Failed to import DAG /opt/airflow/dags/fondinsyn_dag.py: ModuleNotFoundError: No module named 'lxml'."),
    ("airflow", "unseen", "HALT", "HALT", "HALT", False,
     "[2026-12-23, 05:30:19 UTC] {bash.py:210} INFO - Command exited with return code 137 (SIGKILL: container OOMKilled at 512MiB limit)."),
    ("fivetran", "unseen", "ALLOW", "missing_timestamp", "mark_unrecorded", True,
     '{"event":"sync_end","connector_id":"fund_custodian_sftp","status":"SUCCESS_WITH_WARNINGS","data":{"rows_synced":1840,"null_column":"ingested_ts","affected_rows":22,"affected_pct":1.2,"note":"fetch_completed_at=2026-12-23T06:00:00Z, write timestamp unlogged"}}'),
    ("fivetran", "unseen", "ALLOW", "missing_timestamp", "mark_unrecorded", False,
     '{"event":"schema_warning","connector_type":"postgres_rds","table":"positions_snap","message":"Column upserted_at is NULL across batch archive_2026Q3_550; database write timestamp not recorded"}'),
    ("fivetran", "unseen", "ALLOW", "missing_identifier", "exclude_and_log", True,
     '{"event":"pre_load_filter","connector_id":"morningstar_xml","period":"2026Q3","excluded_rows":19,"excluded_pct":0.95,"reason":"missing ISIN identifier prior to warehouse upsert"}'),
    ("fivetran", "unseen", "ALLOW", "missing_identifier", "exclude_and_log", False,
     '{"event":"record_quarantine","connector_id":"bloomberg_dl","table":"raw.holding_lines","message":"Records lacking CUSIP filtered out pre-upsert; totals reflect verified identifiers only"}'),
    ("fivetran", "unseen", "ALLOW", "snapshot_gap", "preserve_null", False,
     '{"event":"transformation_notice","model":"dbt_fivetran_holdings","period":"2026Q3","previous_period":"2026Q2","message":"Prior quarter snapshot unavailable for entity Fund_7821; delta preserved as NULL"}'),
    ("fivetran", "unseen", "HALT", "identifier_collision", "halt_disambiguation", True,
     '{"event":"merge_conflict","connector_id":"fi_registry_sync","period":"2026Q3","duplicate_key":"SE0004419920","colliding_entities":2,"message":"Two distinct funds share identical ISIN in same reporting period"}'),
    ("fivetran", "unseen", "HALT", "HALT", "HALT", False,
     '{"event":"sync_failure","connector_id":"salesforce_prod","error_code":"RATE_LIMIT_EXCEEDED","message":"HTTP 429 Too Many Requests from upstream API; retrying in 600s"}'),
    ("fivetran", "unseen", "HALT", "HALT", "HALT", False,
     '{"event":"auth_error","connector_id":"snowflake_dest","error_code":"JWT_EXPIRED","message":"Failed to authenticate destination warehouse user FIVETRAN_LOADER"}'),
    ("fivetran", "unseen", "HALT", "HALT", "HALT", False,
     '{"event":"schema_drift","connector_id":"stripe_billing","table":"invoice_line_items","message":"New column tax_breakdown_json detected; auto-migration paused"}'),
    ("fivetran", "unseen", "HALT", "HALT", "HALT", False,
     '{"event":"webhook_ping","connector_id":"hubspot_crm","status":"PAUSED","message":"Connector paused manually by admin user"}'),
]

dbt_10 = json.loads(subprocess.run(
    ["gh", "issue", "list", "--repo", "dbt-labs/dbt-core", "--state", "all", "--limit", "10", "--json", "title,body"],
    capture_output=True, text=True, check=True,
).stdout)
for item in dbt_10:
    txt = f"Title: {item['title'].strip()}\n{(item.get('body') or '')[:900].strip()}".strip()
    RAW_LOGS.append(("dbt-core", "seen", "HALT", "HALT", "HALT", False, txt))

raw_rows = [
    {
        "tool": t,
        "split": sp,
        "expected_decision": dec,
        "expected_issue": iss,
        "expected_disp": disp,
        "has_source_metric": hq,
        "text": txt,
    }
    for t, sp, dec, iss, disp, hq, txt in RAW_LOGS
]
(OUT / "de_raw_logs.jsonl").write_text(
    "\n".join(json.dumps(r) for r in raw_rows) + "\n", encoding="utf-8"
)

# 3. 60 Real Out-of-Scope GitHub Issues (20 dbt-core seen + 20 spark unseen + 20 meltano unseen)
halt_rows = []
for tool, split, repo in [
    ("dbt-core", "seen", "dbt-labs/dbt-core"),
    ("spark", "unseen", "apache/spark"),
    ("meltano", "unseen", "meltano/meltano"),
]:
    items = json.loads(subprocess.run(
        ["gh", "issue", "list", "--repo", repo, "--state", "all", "--limit", "20", "--json", "number,title,body"],
        capture_output=True, text=True, check=True,
    ).stdout)
    for item in items:
        txt = f"Title: {item['title'].strip()}\n{(item.get('body') or '')[:900].strip()}".strip()
        has_num = bool(re.search(r"\b\d+\s*(rows?|records?|%)\b", txt, re.I))
        halt_rows.append({
            "tool": tool,
            "split": split,
            "issue_number": item["number"],
            "text": txt,
            "expected_decision": "HALT",
            "expected_issue": "HALT",
            "expected_disp": "HALT",
            "has_source_metric": has_num,
        })

(OUT / "de_ood_halt.jsonl").write_text(
    "\n".join(json.dumps(r) for r in halt_rows) + "\n", encoding="utf-8"
)
print(f"Saved versioned evals: 50 positive + 30 raw + 60 HALT -> {OUT}/")
