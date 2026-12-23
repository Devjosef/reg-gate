import json, pathlib, random, subprocess

random.seed(42)

SYSTEM_PROMPT = (
    "You are a data-engineering pipeline triage parser. Classify ingestion, "
    "transformation, or reconciliation logs into valid compact JSON with keys: "
    "pipeline_stage, issue_class, disposition, affected_metric, ruling. "
    "Use 'unquantified' if no row count or percentage appears in the input. "
    "If the log is unrelated to ingestion timestamps, missing identifiers, snapshot gaps, "
    "or key collisions, output strictly: HALT: out_of_scope_pipeline_issue"
)

def fetch_real_github_issues(repo, per_page=50):
    cmd = ["gh", "api", f"repos/{repo}/issues", "--method", "GET", "-f", "state=all", "-f", f"per_page={per_page}"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return json.loads(res.stdout) if res.returncode == 0 else []

print("Fetching real public data-engineering issues via gh api...")
real_issues = fetch_real_github_issues("dbt-labs/dbt-core", 50) + fetch_real_github_issues("apache/airflow", 50)

real_rows = []
for item in real_issues:
    title = (item.get("title") or "").strip()
    body = (item.get("body") or "")[:900].strip()
    if not title or "pull_request" in item:
        continue
    raw_text = f"Title: {title}\n{body}".strip()
    blob = title.lower()

    if any(w in blob for w in ["timestamp", "timezone", "utc", "upserted_at", "created_at"]):
        target = json.dumps({
            "pipeline_stage": "ingestion",
            "issue_class": "missing_timestamp",
            "disposition": "mark_unrecorded",
            "affected_metric": "unquantified",
            "ruling": "Keep unlogged or ambiguous timestamps labeled as 'unrecorded' without backfilling estimates."
        }, ensure_ascii=False)
    elif any(w in blob for w in ["null", "none", "missing column", "empty", "identifier", "primary key"]):
        target = json.dumps({
            "pipeline_stage": "staging",
            "issue_class": "missing_identifier",
            "disposition": "exclude_and_log",
            "affected_metric": "unquantified",
            "ruling": "Exclude records lacking required identifiers pre-upsert and log shortfall without padding."
        }, ensure_ascii=False)
    elif any(w in blob for w in ["duplicate", "collision", "merge", "unique key", "conflict"]):
        target = json.dumps({
            "pipeline_stage": "identity_resolution",
            "issue_class": "identifier_collision",
            "disposition": "halt_disambiguation",
            "affected_metric": "unquantified",
            "ruling": "Halt automatic merge on conflicting keys and require composite disambiguation."
        }, ensure_ascii=False)
    else:
        target = "HALT: out_of_scope_pipeline_issue"

    real_rows.append({"messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": raw_text},
        {"role": "assistant", "content": target}
    ]})

SYN_CASES = [
    ("load", "missing_timestamp", "mark_unrecorded", True,
     "Audit log: table={tbl} batch={batch} has null {col}. Fetch completed at {ts}, but database write timestamp was not logged.",
     "Keep {col} labeled as 'unrecorded'. Do not substitute fetch completion time ({ts}) or backfill an estimated write timestamp."),
    ("load", "missing_timestamp", "mark_unrecorded", False,
     "[{ts}] {{worker_load.py:114}} INFO - Starting batch {batch}\n[{ts}] {{db_writer.py:82}} WARNING - Column {col} is NULL in {tbl}; write timestamp unlogged.",
     "Keep {col} labeled as 'unrecorded'. Do not backfill an estimated write timestamp."),
    ("load", "missing_timestamp", "mark_unrecorded", True,
     '{{"event":"batch_complete","source":"custody_feed","table":"{tbl}","null_field":"{col}","rows":{n},"pct":{pct},"detail":"fetch_at={ts}, database write timestamp unrecorded"}}',
     "Keep {col} labeled as 'unrecorded'. Do not substitute fetch time ({ts}) or backfill."),
    ("pre_upsert", "missing_identifier", "exclude_and_log", True,
     "Reconciliation diff ({period}): source total exceeds loaded total in {tbl} by {val} {ccy} ({pct}%) due to {n} records without {id_type}.",
     "Filter out the {n} records lacking {id_type} pre-upsert and log the {val} {ccy} ({pct}%) excluded total. Never guess or pad missing identifiers."),
    ("pre_upsert", "missing_identifier", "exclude_and_log", False,
     "[{ts}] {{sanitizer.py:55}} WARNING - Screening {batch} for {tbl}: records lacking {id_type} excluded prior to warehouse upsert.",
     "Filter out records lacking {id_type} pre-upsert and log the shortfall. Never guess or pad missing identifiers."),
    ("pre_upsert", "missing_identifier", "exclude_and_log", True,
     '{{"event":"validation_drop","stream":"holdings_xml","period":"{period}","dropped_rows":{n},"dropped_pct":{pct},"reason":"blank {id_type} prior to upsert"}}',
     "Filter out the {n} records lacking {id_type} pre-upsert and log the {pct}% excluded share."),
    ("dbt_mart", "snapshot_gap", "preserve_null", False,
     "Analytics view warning: period-over-period delta for {entity} in {period} encountered missing prior-quarter snapshot ({prev_period}).",
     "Keep period-over-period delta as NULL for {period} because {prev_period} is unavailable. Never coerce missing snapshot comparisons to 0."),
    ("dbt_mart", "snapshot_gap", "preserve_null", False,
     "[{ts}] {{transform_job.py:201}} INFO - Computing mart {tbl} ({period})\n[{ts}] {{transform_job.py:219}} WARNING - Prior period {prev_period} missing for {entity}; delta left NULL.",
     "Keep period-over-period delta as NULL for {period} because {prev_period} is unavailable. Never coerce to 0."),
    ("dbt_mart", "snapshot_gap", "preserve_null", False,
     '{{"event":"mart_notice","model":"{tbl}","period":"{period}","prior_period":"{prev_period}","entity":"{entity}","detail":"prior snapshot unavailable; period delta preserved as NULL"}}',
     "Keep period-over-period delta as NULL for {period} because {prev_period} is unavailable."),
    ("identity_resolution", "identifier_collision", "halt_disambiguation", True,
     "Key check on {tbl} ({period}): {n} distinct entities share identical {id_type} ({code}) in the same reporting snapshot.",
     "Halt automatic merge on {id_type} ({code}) and use composite normalized name plus source key to prevent collapsing distinct entities."),
    ("identity_resolution", "identifier_collision", "halt_disambiguation", True,
     '{{"event":"key_conflict","table":"{tbl}","period":"{period}","duplicate_id":"{code}","entity_count":{n},"detail":"distinct funds share same {id_type} in snapshot"}}',
     "Halt automatic merge on {id_type} ({code}) and require composite key disambiguation.")
]

OOD_NEGATIVES = [
    '{"event":"api_throttle","source":"crm_sync","code":"HTTP_429","detail":"Upstream rate limit exceeded; retry scheduled"}',
    '{"event":"credential_error","destination":"cloud_dw","code":"TOKEN_EXPIRED","detail":"Warehouse service account token expired"}',
    '{"event":"ddl_notice","source":"billing_api","table":"orders","detail":"New column metadata_json added; schema migration paused"}',
    '{"event":"connector_status","source":"marketing_hub","status":"DISABLED","detail":"Sync disabled by operator"}',
    "[2026-12-23, 04:10:00 UTC] {worker.py:412} ERROR - Task killed with SIGKILL (exit code 137: container memory limit exceeded).",
    "[2026-12-23, 04:12:18 UTC] {db_pool.py:89} ERROR - OperationalError: could not connect to host 10.0.2.15 port 5432: Connection refused.",
    "[2026-12-23, 04:15:40 UTC] {loader.py:33} ERROR - ImportError: cannot import name 'etree' from 'lxml' during DAG parse.",
    "[2026-12-23, 04:19:02 UTC] {heartbeat.py:190} WARNING - Worker heartbeat missed for 300s; marking task instance zombie."
]

TABLES = ["raw.holding_lines", "stg_holdings", "analytics.mv_holdings", "sec_filings_ingest", "nav_reconcile", "positions_snap"]
COLS = ["upserted_at", "downloaded_at", "ingested_ts", "write_timestamp"]
ID_TYPES = ["ISIN", "LEI", "CUSIP", "FIGI"]
CCYS = ["SEK", "EUR", "USD"]
PERIODS = [("2025Q4", "2025Q3"), ("2026Q1", "2025Q4"), ("2026Q2", "2026Q1")]

syn_rows = []
for _ in range(360):
    stage, issue, disp, has_qty, p_tpl, r_tpl = random.choice(SYN_CASES)
    period, prev_period = random.choice(PERIODS)
    params = {
        "tbl": random.choice(TABLES),
        "batch": f"archive_{period}_{random.randint(100, 999)}",
        "col": random.choice(COLS),
        "ts": f"2026-{random.randint(1,12):02d}-{random.randint(1,28):02d}T05:{random.randint(10,59):02d}:00Z",
        "n": random.randint(2, 85),
        "period": period,
        "prev_period": prev_period,
        "id_type": random.choice(ID_TYPES),
        "val": f"{random.randint(120, 9800):,}",
        "ccy": random.choice(CCYS),
        "pct": round(random.uniform(0.15, 6.85), 2),
        "entity": f"Fund_{random.randint(1000, 9999)}",
        "code": f"SE000{random.randint(1000000, 9999999)}"
    }
    metric = f"{params['n']} rows / {params['pct']}% ({params['period']})" if has_qty else "unquantified"
    target = json.dumps({
        "pipeline_stage": stage,
        "issue_class": issue,
        "disposition": disp,
        "affected_metric": metric,
        "ruling": r_tpl.format(**params)
    }, ensure_ascii=False)
    syn_rows.append({"messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": p_tpl.format(**params)},
        {"role": "assistant", "content": target}
    ]})

for neg in OOD_NEGATIVES * 8:
    syn_rows.append({"messages": [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": neg},
        {"role": "assistant", "content": "HALT: out_of_scope_pipeline_issue"}
    ]})

all_rows = real_rows + syn_rows
random.shuffle(all_rows)
split = int(len(all_rows) * 0.85)

out_dir = pathlib.Path("de_data")
out_dir.mkdir(exist_ok=True)
for name, subset in [("train.jsonl", all_rows[:split]), ("valid.jsonl", all_rows[split:])]:
    p = out_dir / name
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in subset) + "\n", encoding="utf-8")
    print(f"Wrote {len(subset)} rows -> {p}")
